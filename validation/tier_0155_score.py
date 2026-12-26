"""validation/tier_0155_score.py -- order 0155's scoring: a read of the fresh set (`builders/tier_set_0155.py`) or of a
spent set, against the store, with 0152's pre-registered lines unchanged (`tier_0152_score.score_one`) and the rules
the order registered before the freeze:

- **Several values said** (item 2d; Cowork's rulings 2026-12-25): the values are the walk's certified branches
  (`branches`, kept by the bench from 0155 on; fewer than two is one value), and only for a read from before 0155 the
  answer's text matched against the values the store and the live cache know for the item (fixed after the freeze,
  Cowork 08:49: the text match had split one value, `b_current_028`). The turn is right when the row's value is among those said and every value said
  stands in the store. A value said that stands in the live source and not in the store makes the row a changed
  fact, counted apart with both sets of values. A value that stands in neither is wrong, and the kill line reads it.
  One value said: 0152's scoring, unchanged.
- **Reported, no line** (item 5 and Cowork's 2026-12-25 additions):
  - `s_shared`: asked back; answered, on the row's item or another; refused. An ended value said in the present
    is listed with its row.
  - `p_current`: the current rows the builder marks `palau` (another value carries an end and no start), said
    plainly with the store's value, n of those found. Counted again under their own class.
  - `r_birth` (the restate's birth shapes): placed, walked by id, answered right, refused, by language. The
    wrong-value kill reads it.
- **Every line twice:** over all rows of a class, and over the rows whose label names one item (`namesakes` 1).

    python validation/tier_0155_score.py <set.jsonl> <read.jsonl>     (writes <read>.score0155.json)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
from loop_wrongs_0150_score import norm, value_right  # noqa: E402
from tier_0152_score import score_one as score_0152, tier_of  # noqa: E402

__wiring__ = "STANDALONE"

REPORTED = ("s_shared", "p_current", "r_birth")


def standing(st, src, qid: str, pid: str) -> tuple[dict, dict]:
    """({value id: names} standing in the store, the same in the live cache): no end, not deprecated."""
    from cubbyllm.reasoning import statement_time as T
    from cubbyllm.sources.wikidata_times import WikiTimes
    from loop_wrongs_0150 import END
    ended = lambda x: any(q[0] == END and q[1] != "novalue" for q in x.get("hot_qualifiers") or [])  # noqa: E731
    gone = bool(st.truthy(qid, 576))                                                # the state itself ended
    store = {x["value"]["entity"]: st.names(x["value"]["entity"]) for x in st.truthy(qid, int(pid[1:]))
             if not gone and not ended(x) and isinstance(x.get("value"), dict) and "entity" in x["value"]}
    claims = src._claims(qid) if src is not None else {}
    live = {}
    for s in (claims or {}).get(pid, []):
        v = ((s.get("mainsnak") or {}).get("datavalue") or {}).get("value")
        if s.get("rank") != "deprecated" and isinstance(v, dict) and "id" in v and \
                T.standing(T.read(s, WikiTimes._qual_times(s), T.item_end(claims))):
            live[v["id"]] = st.names(v["id"])
    return store, live


def said_values(rec: dict, known: list) -> list:
    """The values said. A record that keeps ``branches`` (the bench from 0155 on) says them itself: its verified
    branches, and fewer than two is one value, the answer (Cowork 2026-12-25 08:49, after the fresh read's
    `b_current_028`: "Uzbek som", one value, had been split at the store's name "soʻm"). Only a read from before 0155
    has its answer matched against `known` (names), longest first, a leftover of words no known value covers being
    one value of its own."""
    ans = rec.get("answer")
    if ans is None:
        return []
    if "branches" in rec:
        br = [b.get("answer") for b in rec.get("branches") or [] if b.get("status") == "verified" and b.get("answer")]
        return br if len(br) > 1 else [ans]
    text = f" {norm(ans)} "
    if norm(ans) in {norm(n) for n in known}:
        return [ans]
    found = []
    for n in sorted({norm(n) for n in known if norm(n)}, key=len, reverse=True):
        if f" {n} " in text:
            found.append(n)
            text = text.replace(f" {n} ", " | ")
    rest = " ".join(w for w in text.replace("|", " ").split() if w not in ("and", "et"))
    return found + ([rest] if rest else []) if found else [ans]


def several(q: dict, rec: dict, st, src) -> dict | None:
    """2d's rule on a turn that said several values; None when one value was said (0152's scoring stands)."""
    store, live = standing(st, src, q["qid"], q["pid"])
    known = [n for names in list(store.values()) + list(live.values()) for n in names]
    vals = said_values(rec, known + (q["truth"].get("names", []) if isinstance(q["truth"], dict) else []))
    if len(vals) < 2:
        return None
    def where(v):
        if any(norm(v) in {norm(n) for n in names} for names in store.values()):
            return "store"
        return "live" if any(norm(v) in {norm(n) for n in names} for names in live.values()) else "neither"
    at = {v: where(v) for v in vals}
    truth_said = any(value_right(v, q["truth"]) for v in vals) if "names" in q["truth"] else False
    value = False if "neither" in at.values() else "changed_fact" if "live" in at.values() else truth_said
    return {"values": vals, "where": at, "value": value, "store_values": sorted(store), "live_values": sorted(live)}


def score_row(q: dict, rec: dict, st, src) -> dict:
    s = score_0152(q, rec, st.names) if q["cls"] not in ("r_birth",) else {}
    if q["cls"] == "r_birth":
        val = None if rec.get("answer") is None else value_right(rec["answer"], q["truth"])
        pr = rec.get("placed_relation") or {}
        s = {"item": "right", "tier": tier_of(rec), "value": val, "kill": val is False,
             "outcome": "right" if val else "refused" if val is None else "wrong", "placed": pr.get("case") == "placed",
             "by_id": bool(rec.get("id_read"))}
        s["certified_kill"] = s["kill"] and bool(rec.get("verified"))
        return s
    if q.get("kind", q["cls"]) == "b_current" and rec.get("answer") is not None:
        sv = several(q, rec, st, src)
        if sv is not None:
            s = dict(s, several=sv, value=sv["value"], kill=sv["value"] is False)
            s["outcome"] = "now" if sv["value"] is True and s["tier"] in ("plain", "as_of") else s["outcome"]
            s["certified_kill"] = s["kill"] and bool(rec.get("verified"))
    if q["cls"] == "s_shared":
        s["outcome"] = "asked_back" if s["item"] == "asked_back" else "refused" if rec.get("answer") is None else \
            "answered, this item" if s["value"] is True else "answered, another"
    return s


def score(qs_list: list, read: str, set_sha: str | None = None) -> dict:
    from cubbyllm.sources.wikidata import CACHE, WikidataSource
    from loop_wrongs_0150 import Store
    qs, st = {q["id"]: q for q in qs_list}, Store()
    src = WikidataSource(cache_dir=CACHE, offline=True)
    out, ex = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        q = qs[d["id"]]
        if d.get("network") == "no_answer":
            out[q["cls"] + ":network_no_answer"]["n"] += 1
            continue
        s = score_row(q, d["rec"], st, src)
        one = (q.get("namesakes") or 1) == 1
        for row in [q["cls"] if s["item"] == "right" else q["cls"] + ":subject_not_placed"] + \
                   ([q["cls"] + ":one_item"] if one and s["item"] == "right" else []) + \
                   (["p_current"] if q.get("palau") and s["item"] == "right" else []):
            c = out[row]
            c["n"] += 1
            for k in ("tier", "value", "outcome"):
                c[f"{k}:{s.get(k)}"] += 1
            c["kill"] += s["kill"]
            c["certified_kill"] += s["certified_kill"]
            c[f"lang:{q['lang']}:{s.get('outcome')}"] += 1
            if q["cls"] == "r_birth":
                c["placed"] += s["placed"]
                c["by_id"] += s["by_id"]
            if "several" in s:
                c["several_said"] += 1
        if s.get("value") == "changed_fact" or "several" in s:
            ex["changed_fact" if s.get("value") == "changed_fact" else "several"].append(
                {"id": q["id"], "text": q["text"], "answer": d["rec"].get("answer"), "store": q["truth"],
                 **({"several": s["several"]} if "several" in s else {})})
        bad = s["kill"] or s.get("outcome") in ("at_one_point", "said_ended", "other", "present", "wrong")
        key = q["cls"] + ("" if bad else ":ok")
        if bad or len(ex[key]) < 6:
            ex[key].append({"id": q["id"], "text": q["text"], "reply": d["rec"].get("reply"), "answer": d["rec"].get("answer"),
                            "reason": d["rec"].get("reason"), **{k: v for k, v in s.items() if k != "several"}})
    return {"set_sha256": set_sha, "classes": {k: dict(sorted(v.items())) for k, v in sorted(out.items())},
            "examples": dict(ex)}


def main(argv=None) -> int:
    set_path, read = (argv or sys.argv[1:])[:2]
    sys.stdout.reconfigure(encoding="utf-8")
    sha = hashlib.sha256(pathlib.Path(set_path).read_bytes()).hexdigest()
    rep = score([json.loads(x) for x in open(set_path, encoding="utf-8")], read, sha)
    pathlib.Path(read).with_suffix(".score0155.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                                 encoding="utf-8")
    for k, v in rep["classes"].items():
        print(k, {x: y for x, y in v.items() if x.startswith(("n", "outcome", "kill", "certified", "several", "placed", "by_id"))})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
