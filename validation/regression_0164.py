"""validation/regression_0164.py -- order 0164's regression line, row by row: a read of an earlier set with
``CB_WIKI_DATES`` off or on beside that set's latest read before this order, both scored by the set's own scorer
(0162's sets by `score_0162.py`, 0163's by `score_0163.py`).

The line (0164's Acceptance): with the flag off, **no row changes**; with it on, **no right answer lost and no new
wrong**, every change listed by cause. A row's change is its scorer's outcome moving, or a new wrong. **A wrong** is
0164's own (its second kill line): a certified value that is not the store's value, i.e. 0162's ``certified_wrong``,
or a certified row with a value its scorer reads as "wrong" against the store. Not 0163's kill on a row built as
"disagree", which is 0163's rule for its premise (corrected after the flag-on reads of 0163's set, Cowork 14:59: the
first comparer counted that kill as a wrong, and listed 3 right answers as new wrong). Its cause:
- **the rule:** the row's subject has a triple of a time relation the rule left out (the read's own log of them,
  ``<read>.wiki_rejected.jsonl``, subjects compared as words: "JackieStewart" is "Jackie Stewart");
- **not the rule:** anything else (the live source answering otherwise, the network, a walk taking another hop),
  with the reasons on both sides.
A right answer lost is listed as lost whatever its cause: the line counts it.

    python validation/regression_0164.py <before.score.json> <before.jsonl> <after.score.json> <after.jsonl>
        --set <set.jsonl> [--rejected <after>.wiki_rejected.jsonl] --out <regression.json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re

__wiring__ = "STANDALONE"


def records(path: str) -> dict:
    return {d["id"]: d["rec"] for d in map(json.loads, open(path, encoding="utf-8"))}


def words(name) -> str:
    return re.sub(r"[^0-9a-z]", "", str(name or "").lower())


def is_wrong(row: dict) -> bool:
    """0164's wrong: a certified value off the store's (0162's flag, or certified with a value at "wrong")."""
    return bool(row.get("certified_wrong")) or (bool(row.get("certified")) and "wrong" in (row.get("at") or []))


def compare(before: dict, after: dict, rec_before: dict, rec_after: dict, subj: dict, rejected: set) -> dict:
    """`before` / `after`: {id: a scored row}; `rec_*`: {id: the read's record}; `subj`: {id: the row's subject};
    `rejected`: the subjects (as `words`) whose time-relation triples were left out."""
    changes, lost, new_wrong = [], [], []
    moves = collections.Counter()
    for i in sorted(set(before) | set(after)):
        sb, sa = before.get(i) or {}, after.get(i) or {}
        b, a = sb.get("outcome"), sa.get("outcome")
        wrong = is_wrong(sa) and not is_wrong(sb)
        if b == a and not wrong:
            continue
        cause = "the rule" if words(subj.get(i)) in rejected else "not the rule"
        row = {"id": i, "subj": subj.get(i), "before": b, "after": a, "cause": cause,
               "reason_before": (rec_before.get(i) or {}).get("reason"), "reason_after": (rec_after.get(i) or {}).get("reason")}
        changes.append(row)
        moves[(b, a, cause)] += 1
        if b == "right":
            lost.append(i)
        if wrong:
            new_wrong.append(i)
    return {"rows": len(set(before) | set(after)), "changed": len(changes), "right lost": lost, "new wrong": new_wrong,
            "unchanged": not changes, "held": not lost and not new_wrong,
            "moves": [{"before": b, "after": a, "cause": c, "rows": n} for (b, a, c), n in moves.most_common()],
            "changes": changes}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("before_score")
    ap.add_argument("before_read")
    ap.add_argument("after_score")
    ap.add_argument("after_read")
    ap.add_argument("--set", required=True)
    ap.add_argument("--rejected", default=None, help="the after read's log of the triples left out (flag on)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    load = lambda p: json.load(open(p, encoding="utf-8"))["rows"]   # noqa: E731
    subj = {q["id"]: q.get("subj") for q in map(json.loads, open(a.set, encoding="utf-8"))}
    rejected = {words(r["subject"]) for r in map(json.loads, open(a.rejected, encoding="utf-8"))} if a.rejected else set()
    out = compare(load(a.before_score), load(a.after_score), records(a.before_read), records(a.after_read), subj, rejected)
    out["before"], out["after"] = pathlib.Path(a.before_read).name, pathlib.Path(a.after_read).name
    out["rejected_subjects"] = len(rejected)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("rows", "changed", "right lost", "new wrong", "unchanged", "held", "moves")},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
