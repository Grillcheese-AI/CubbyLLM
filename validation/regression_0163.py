"""validation/regression_0163.py -- order 0163's regression line, row by row: a read of one of 0162's sets with
``CB_WORLDS_AGREE=1`` beside that set's latest read before this order, both scored by 0162's scorer
(`score_0162.py`, its ``.score0162.json``).

The line (0163's Acceptance): with the flag on, **no right answer lost and no new wrong**, and every change listed by
cause. A row's change is its 0162 outcome moving; its cause:
- **the check:** the row with the flag on was refused for a reason of the check (``worlds_disagree``,
  ``subject_in_doubt``), with the check's note (what it saw, what it showed);
- **not the check:** anything else (the live source answering otherwise, the network, a walk taking another hop),
  with the reasons on both sides.
A right answer lost to the check is listed as lost all the same: the line counts it. A new wrong is a row
0162's scorer marks ``certified_wrong`` with the flag on and not before.

    python validation/regression_0163.py <before.score0162.json> <before.jsonl> <after.score0162.json> <after.jsonl>
        --out <regression.json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib

__wiring__ = "STANDALONE"

CHECK = ("worlds_disagree", "subject_in_doubt")


def records(path: str) -> dict:
    return {d["id"]: d["rec"] for d in map(json.loads, open(path, encoding="utf-8"))}


def compare(before: dict, after: dict, rec_before: dict, rec_after: dict) -> dict:
    """`before` / `after`: {id: 0162's scored row}; `rec_*`: {id: the read's record}."""
    changes, lost, new_wrong = [], [], []
    moves = collections.Counter()
    for i in sorted(set(before) | set(after)):
        sb, sa = before.get(i) or {}, after.get(i) or {}
        b, a = sb.get("outcome"), sa.get("outcome")
        wrong = bool(sa.get("certified_wrong")) and not sb.get("certified_wrong")   # 0162's kill flag
        if b == a and not wrong:
            continue
        ra = rec_after.get(i) or {}
        cause = "the check" if ra.get("reason") in CHECK else "not the check"
        row = {"id": i, "before": b, "after": a, "cause": cause, "reason_before": (rec_before.get(i) or {}).get("reason"),
               "reason_after": ra.get("reason"), "check": ra.get("worlds_agree")}
        changes.append(row)
        moves[(b, a, cause)] += 1
        if b == "right":
            lost.append(i)
        if wrong:
            new_wrong.append(i)
    return {"rows": len(set(before) | set(after)), "changed": len(changes), "right lost": lost, "new wrong": new_wrong,
            "held": not lost and not new_wrong,
            "moves": [{"before": b, "after": a, "cause": c, "rows": n} for (b, a, c), n in moves.most_common()],
            "changes": changes}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("before_score")
    ap.add_argument("before_read")
    ap.add_argument("after_score")
    ap.add_argument("after_read")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    load = lambda p: json.load(open(p, encoding="utf-8"))["rows"]   # noqa: E731
    out = compare(load(a.before_score), load(a.after_score), records(a.before_read), records(a.after_read))
    out["before"], out["after"] = pathlib.Path(a.before_read).name, pathlib.Path(a.after_read).name
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("rows", "changed", "right lost", "new wrong", "held", "moves")},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
