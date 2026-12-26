"""validation/regression_0165.py -- order 0165's regression, row by row (Cowork, 2026-12-26 16:18): a set's read at
0165's freeze beside that set's latest read, both scored by the set's own scorer (0162's dev set by `score_0162.py`,
0163's by `score_0163.py`, 0164's by `score_0164.py`). The line: no right answer lost, no new wrong, every change
listed by cause.

A row **changes** when its scorer's outcome moves, or its record's reason does. **A wrong** is a certified value that
is not the store's: the scorer's ``kill`` (0163, 0164) or ``certified_wrong`` (0162), or a certified row whose values
the scorer reads as "wrong". Its **cause**:
- **item 2:** the old reason named a slot (``unknown slot $N1``, ``copied instead of a slot``) and the new one is
  item 2's word for it (`slot_refusal.WORDS`), the row refused both times;
- **other:** anything else (the live source, the network, a walk taking another hop, agent-c's code since the latest
  read), with the reasons and the outcomes on both sides.
A right answer lost is listed as lost whatever its cause: the line counts it.

    python validation/regression_0165.py <before.jsonl> <before.score.json> <after.jsonl> <after.score.json>
        --out <regression.json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]
from score_0165 import slot_in  # noqa: E402

__wiring__ = "STANDALONE"


def records(path: str) -> dict:
    return {d["id"]: d["rec"] for d in map(json.loads, open(path, encoding="utf-8"))}


def wrong(s: dict) -> bool:
    return bool(s.get("kill") or s.get("certified_wrong")
                or (s.get("certified", s.get("answered")) and "wrong" in (s.get("at") or [])))


def right(s: dict) -> bool:
    return s.get("outcome") == "right"


def cause(b_rec: dict, a_rec: dict, b: dict, a: dict) -> str:
    from cubbyllm.reasoning.slot_refusal import WORDS
    refused = b_rec.get("answer") is None and a_rec.get("answer") is None
    if refused and slot_in(b_rec.get("reason")) and a_rec.get("reason") in WORDS:
        return "item 2"
    return "other"


def compare(b_recs: dict, b_score: dict, a_recs: dict, a_score: dict) -> dict:
    out = {"rows": 0, "changed": [], "right_lost": [], "new_wrong": [], "by_cause": collections.Counter(),
           "missing_after": sorted(set(b_score["rows"]) - set(a_score["rows"]))}
    for rid, b in b_score["rows"].items():
        a = a_score["rows"].get(rid)
        if a is None:
            continue
        out["rows"] += 1
        br, ar = b_recs.get(rid) or {}, a_recs.get(rid) or {}
        if b.get("outcome") == a.get("outcome") and br.get("reason") == ar.get("reason"):
            continue
        c = cause(br, ar, b, a)
        row = {"id": rid, "cause": c, "before": {"outcome": b.get("outcome"), "reason": br.get("reason")},
               "after": {"outcome": a.get("outcome"), "reason": ar.get("reason")}}
        out["changed"].append(row)
        out["by_cause"][c] += 1
        if right(b) and not right(a):
            out["right_lost"].append(row)
        if wrong(a) and not wrong(b):
            out["new_wrong"].append(row)
    out["by_cause"] = dict(out["by_cause"])
    out["line"] = {"no right answer lost": not out["right_lost"], "no new wrong": not out["new_wrong"],
                   "every row read": not out["missing_after"]}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("before")
    ap.add_argument("before_score")
    ap.add_argument("after")
    ap.add_argument("after_score")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    load = lambda p: json.load(open(p, encoding="utf-8"))   # noqa: E731
    got = compare(records(a.before), load(a.before_score), records(a.after), load(a.after_score))
    got["before"], got["after"] = pathlib.Path(a.before).name, pathlib.Path(a.after).name
    pathlib.Path(a.out).write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: got[k] for k in ("rows", "by_cause", "line")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
