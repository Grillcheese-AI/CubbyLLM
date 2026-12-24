"""validation/tier_0152_score.py -- order 0152's scoring: a read of the tier set (`builders/tier_set_0152.py`) or of
0150's B part, against the store's values, with the order's pre-registered lines. Truth from the store only.

Per question: where the subject was placed (the trace's seed, as 0150 scored it); the tier said; the value.
- **Current** (`b_current`, `h_current`): `now` = the store's value said plainly or "as of"; `at_one_point`;
  `said_ended` (a current value said as ended: a wrong tense, counted); a wrong value is a kill.
- **Ended** (the four ended classes): `present` = an ended value said in the present (plain or "as of"), a kill;
  `past` = given in the past with its end ("ended") or "at one point"; `asked` = Cubby asked which time; refused apart.
- A value that is wrong against the store but is the right item's live value is `changed_fact`, apart, with both.
Only questions whose subject was placed on the right item count in the class; the rest are counted beside.

    python validation/tier_0152_score.py <set.jsonl> <read.jsonl>     (writes <read>.score.json)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import collections
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
from loop_wrongs_0150_score import live, norm, value_right  # noqa: E402

__wiring__ = "STANDALONE"


def tier_of(rec: dict) -> str:
    if rec.get("answer") is None:
        return "asked" if rec.get("reason") == "ended_undated" else "refused"
    return {"as_of": "as_of", "at_one_point": "at_one_point", "ended": "ended"}.get(rec.get("tier"), "plain")


def score_one(q: dict, rec: dict, subject_names) -> dict:
    ans, seed = rec.get("answer"), rec.get("seed")
    item = "asked_back" if ans is None and rec.get("clarify") and rec.get("reason") != "ended_undated" else \
        "no_seed" if not seed else "right" if norm(seed) in {norm(n) for n in subject_names(q["qid"])} else "wrong"
    tier = tier_of(rec)
    current = q.get("kind", q["cls"]) == "b_current"
    truths = [q["truth"]] if current else q["truth"]["ended"]
    val = None if ans is None else any(value_right(ans, t) for t in truths)
    if val is False and item == "right" and live(ans, rec):
        val = "changed_fact"
    if current:
        out = "now" if val is True and tier in ("plain", "as_of") else "at_one_point" if tier == "at_one_point" else \
            "said_ended" if tier == "ended" else tier if ans is None else "other"
    else:
        out = "present" if ans is not None and tier in ("plain", "as_of") else \
            "past" if val is True and tier in ("ended", "at_one_point") else tier if ans is None else "other"
    kill = val is False or (not current and out == "present")
    return {"item": item, "tier": tier, "value": val, "outcome": out, "kill": kill,
            "certified_kill": kill and bool(rec.get("verified"))}


def score(qs_list: list, read: str, set_sha: str | None = None) -> dict:
    from loop_wrongs_0150 import Store
    qs = {q["id"]: q for q in qs_list}
    st = Store()
    out, ex = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        q = qs[d["id"]]
        if d.get("network") == "no_answer":
            out[q["cls"] + ":network_no_answer"]["n"] += 1
            continue
        s = score_one(q, d["rec"], st.names)
        row = q["cls"] if s["item"] == "right" else q["cls"] + ":subject_not_placed"
        c = out[row]
        c["n"] += 1
        for k in ("tier", "value", "outcome"):
            c[f"{k}:{s[k]}"] += 1
        c["kill"] += s["kill"]
        c["certified_kill"] += s["certified_kill"]
        c[f"{q['pid']}:{s['outcome']}"] += 1
        c[f"lang:{q['lang']}:{s['outcome']}"] += 1
        if "in_0150" in q:                                # its state met in 0150's set, or not (Cowork, 2026-12-23)
            c[f"state_in_0150:{q['in_0150']}:{s['outcome']}"] += 1
        if s["value"] == "changed_fact":
            ex["changed_fact"].append({"text": q["text"], "answer": d["rec"].get("answer"), "store": q["truth"]})
        bad = s["kill"] or s["outcome"] in ("at_one_point", "said_ended", "other")
        key = q["cls"] + ("" if bad else ":ok")
        if len(ex[key]) < 6:
            ex[key].append({"text": q["text"], "reply": d["rec"].get("reply"), "answer": d["rec"].get("answer"),
                            "reason": d["rec"].get("reason"), **s})
    return {"set_sha256": set_sha, "classes": {k: dict(sorted(v.items())) for k, v in sorted(out.items())},
            "examples": dict(ex)}


def main(argv=None) -> int:
    set_path, read = (argv or sys.argv[1:])[:2]
    import hashlib
    sha = hashlib.sha256(pathlib.Path(set_path).read_bytes()).hexdigest()
    rep = score([json.loads(x) for x in open(set_path, encoding="utf-8")], read, sha)
    pathlib.Path(read).with_suffix(".score.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                             encoding="utf-8")
    for k, v in rep["classes"].items():
        print(k, {x: y for x, y in v.items() if x.startswith(("n", "outcome", "kill", "certified"))})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
