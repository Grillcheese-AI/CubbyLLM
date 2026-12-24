"""validation/subject_0153_score.py -- order 0153's scoring: a read of the subject set (`builders/subject_set_0153.py`)
or of 0150's A part, with the order's pre-registered lines. Truth from the store only.

Per question, on 0150's scoring (`loop_wrongs_0150_score.score_one`: the item the seed names, the answer against the
store's value, a changed fact apart), and three more:
- `inner_word`: the seed is a word (or words) of the subject's name, not all of it -- the order's fault;
- `relation_seed`: the seed is a relation's wording (the property table) -- "date of birth" seeded as a name;
- `placed`: what the host placed and what it cost, when the read recorded it (the bench, `CB_PLACE_SUBJECT=1`);
- `shared` (Cowork, 2026-12-24): the name's namesakes in the store (`builders/namesakes_0153.py`), from the set or
  counted here for a set built before. **The added kill line, `said_on_shared`:** a value said while more than one
  namesake carries the relation and their values differ, whichever item the set took as the truth. Counted twice,
  on every exact name and on labels only, until Cowork says which the rule takes.
  Beside, the shared-name questions by outcome: asked back, agreed and said once, refused.
Rows: each class; `title_without_marked`; and `place` / `date` (P19 / P569) for the answered-right line.

    python validation/subject_0153_score.py <set.jsonl> <read.jsonl>     (writes <read>.score.json)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import pathlib
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
from loop_wrongs_0150_score import norm, score_one  # noqa: E402
import namesakes_0153 as N  # noqa: E402

__wiring__ = "STANDALONE"


def inner_word(seed, subj) -> bool:
    s, n = norm(seed).split(), norm(subj).split()
    return bool(s) and s != n and any(n[i:i + len(s)] == s for i in range(len(n) - len(s) + 1))


def relation_seed(seed) -> bool:
    from cubbyllm.reasoning.place_subject import is_relation
    return bool(seed) and is_relation(str(seed))


def shared_outcome(ns: dict, rec: dict, by_label: bool) -> dict:
    """What the loop did on a name more than one namesake carries the relation for (None when it isn't one)."""
    k = "_label" if by_label else ""
    out = {f"shared{k}": None, f"said_on_shared{k}": False}
    if ns[f"carrying{k}"] < 2:
        return out
    said = rec.get("answer") is not None
    if ns[f"differ{k}"]:
        out[f"said_on_shared{k}"] = said
        out[f"shared{k}"] = "said_on_shared" if said else "asked_back" if rec.get("clarify") else "refused"
    else:
        out[f"shared{k}"] = "agreed_said_once" if said else "asked_back" if rec.get("clarify") else "refused"
    return out


def score(qs_list: list, read: str, set_sha: str | None = None) -> dict:
    from loop_wrongs_0150 import Store
    qs = {q["id"]: q for q in qs_list}
    st = Store()
    out, ex, cost = collections.defaultdict(collections.Counter), collections.defaultdict(list), []
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        if d["id"] not in qs or qs[d["id"]]["cls"].startswith("h_"):    # a read of more than the set scored, or
            continue                                     # 0152's unseen relations (0150's scoring has no truth for them)
        q, rec = qs[d["id"]], d["rec"]
        if d.get("network") == "no_answer":
            out[q["cls"] + ":network_no_answer"]["n"] += 1
            continue
        s = score_one(q, rec, st.names)
        s.update(inner_word=inner_word(rec.get("seed"), q["subj"]), relation_seed=relation_seed(rec.get("seed")))
        ns = q["namesakes"] if isinstance(q.get("namesakes"), dict) else N.count(st, q["subj"], int(q["pid"][1:]))
        s.update(shared_outcome(ns, rec, False), **shared_outcome(ns, rec, True))
        if rec.get("placed"):
            cost.append(rec["placed"])
        rows = [q["cls"], "all", {"P19": "place", "P569": "date"}.get(q["pid"], q["pid"])]
        if q.get("title_is_name") is False:
            rows.append("title_without_marked")
        for row in rows:
            c = out[row]
            c["n"] += 1
            for k in ("item", "answer", "tier", "value"):   # A's keys, and B's (0150's and 0152's sets)
                if k in s:
                    c[f"{k}:{s[k]}"] += 1
            for k in ("certified_wrong", "inner_word", "relation_seed", "said_on_shared", "said_on_shared_label"):
                c[k] += bool(s[k])
            for k in ("shared", "shared_label"):
                if s[k]:
                    c[f"{k}:{s[k]}"] += 1
        bad = s["certified_wrong"] or s["inner_word"] or s["relation_seed"] or s["item"] != "right" \
            or s["said_on_shared"] or s["said_on_shared_label"]
        key = q["cls"] + ("" if bad else ":ok")
        if len(ex[key]) < 6:
            ex[key].append({"text": q["text"], "seed": rec.get("seed"), "answer": rec.get("answer"),
                            "reason": rec.get("reason"), "placed": (rec.get("placed") or {}).get("placed"), **s})
    ms = [c.get("turn_ms", c.get("ms", 0)) for c in cost]
    calls = [c.get("turn_calls", c.get("calls", 0)) for c in cost]
    cost_row = {"turns": len(cost), "ms_median": statistics.median(ms) if ms else None, "ms_worst": max(ms, default=None),
                "calls_median": statistics.median(calls) if calls else None, "calls_worst": max(calls, default=None),
                "capped": sum(bool(c.get("capped")) for c in cost)}
    return {"set_sha256": set_sha, "classes": {k: dict(sorted(v.items())) for k, v in sorted(out.items())},
            "placement_cost": cost_row, "examples": dict(ex)}


def main(argv=None) -> int:
    set_path, read = (argv or sys.argv[1:])[:2]
    sha = hashlib.sha256(pathlib.Path(set_path).read_bytes()).hexdigest()
    rep = score([json.loads(x) for x in open(set_path, encoding="utf-8")], read, sha)
    pathlib.Path(read).with_suffix(".score.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                             encoding="utf-8")
    for k, v in rep["classes"].items():
        print(k, {x: y for x, y in v.items() if not x.startswith("answer:changed")})
    print("placement cost", rep["placement_cost"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
