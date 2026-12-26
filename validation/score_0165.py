"""validation/score_0165.py -- order 0165's line on one read of its set in one arm (Cowork, 2026-12-26 16:06 and
16:18): every turn on the failing wordings ends in an answer or in a refusal whose reason names no internal slot,
all of them; the answers are counted and checked against the store, with no floor.

Each row is scored as 0163's scorer scores an agree row (`score_0163.score_row`): the values said, each against the
store's truth (a place said with its store containers' names after it is right), "right" when the truth is said and
certified, "wrong" when a value is not the store's, else "refused <reason>". Then:

- **slot in the reason:** the record's reason names a slot (``$N1``, ``$E2``, ...) or is the slot check's own
  message (``unknown slot``, ``copied instead of a slot``): the line's kill (the order's second);
- **kills:** a wrong answer certified (the order's first), a slot in the reason, a row with no read;
- **by wording:** right, wrong, refused by reason.

    python validation/score_0165.py <set.jsonl> <read.jsonl> --arm served|stage

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders"),
               str(pathlib.Path(__file__).resolve().parents[1])]
import fr_0159_score as F  # noqa: E402
import score_0163 as S  # noqa: E402

__wiring__ = "STANDALONE"

SLOT = re.compile(r"\$[A-Z]\d+|unknown slot|instead of a slot")


def slot_in(reason) -> bool:
    return bool(SLOT.search(str(reason or "")))


def score_row(q: dict, rec: dict) -> dict:
    s = S.score_row({**q, "group": "agree"}, rec)
    s["slot_in_reason"] = slot_in(rec.get("reason"))
    if s["slot_in_reason"]:
        s["kill"] = s["kill"] or "a turn ending in an internal slot"
    return s


def score(qs: list, rows: dict, arm: str) -> dict:
    by, out = collections.defaultdict(collections.Counter), {"arm": arm, "kills": [], "rows": {}}
    for q in qs:
        d = rows.get(q["id"])
        if d is None:
            by[q["cls"]]["no read"] += 1
            out["kills"].append({"id": q["id"], "why": "no read", "values": []})
            continue
        s = score_row(q, d["rec"])
        out["rows"][q["id"]] = s
        kind = "right" if s["outcome"] == "right" else "wrong" if s["outcome"] == "wrong" or s["kill"] else \
            "refused" if s["outcome"].startswith("refused") else s["outcome"]
        by[q["cls"]][kind] += 1
        by["(all)"][kind] += 1
        if kind == "refused":
            by["refused by reason"][str(s["reason"]).split(":")[0]] += 1
        if s["kill"]:
            out["kills"].append({"id": q["id"], "why": s["kill"], "values": s["values"], "reason": s["reason"]})
    out["classes"] = {k: dict(v) for k, v in sorted(by.items())}
    slots = sum(1 for s in out["rows"].values() if s["slot_in_reason"])
    out["lines"] = {"every turn an answer or a refusal naming no slot": slots == 0 and len(out["rows"]) == len(qs),
                    "slot in the reason": slots, "rows": len(qs), "read": len(out["rows"]),
                    "answered right": by["(all)"]["right"], "kills": len(out["kills"])}
    out["times_s"] = round(sum(d.get("t_s") or 0 for d in rows.values()), 1)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("read")
    ap.add_argument("--arm", required=True, choices=("served", "stage"))
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    qs, rows = F.load(a.set, a.read)
    out = score(qs, rows, a.arm)
    p = pathlib.Path(a.read).with_suffix(".score0165.json")
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("arm", "lines")}, indent=1, ensure_ascii=False))
    print("kills:", len(out["kills"]), [k["why"] for k in out["kills"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
