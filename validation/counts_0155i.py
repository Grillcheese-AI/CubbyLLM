"""validation/counts_0155i.py -- order 0155, Cowork's ruling 4 (2026-12-25 05:12): an end read at its own precision,
ended when it is not after today. Before the development reads: which rows of the three development sets (0150's,
0152's and 0153's) could move because of it. For each row's item and property, every statement in the live cache is
read as the live source reads it (`statement_time.read`, with the item's end), and ended by the old rule (the day
before today; a year or month in the current year not yet) and by the new one. A row whose statements all read the
same both ways can't move by this rule.

    python validation/counts_0155i.py --out validation/logs/counts_0155i_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

__wiring__ = "STANDALONE"

SETS = {"0150": "$CUBBY_DATASETS/benches/loop_wrongs_0150/set.jsonl", "0152": "$CUBBY_DATASETS/benches/tier_0152/set.jsonl",
        "0153": "$CUBBY_DATASETS/benches/subject_0153/set.jsonl"}


def old_ended(when: dict, today: str) -> bool:
    """`statement_time.ended` before ruling 4 (`b85229d5`), on the end as the live source wrote it."""
    end = str((when or {}).get("end") or "")
    if not end:
        return False
    if end == "?" or end.startswith("-"):
        return True
    y, md = end[:4], end[5:10].replace("-00", "")
    return y < today[:4] or (y == today[:4] and bool(md) and len(md) == 5 and md < today[5:10])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from cubbyllm.local_paths import expand
    from cubbyllm.reasoning import statement_time as T
    from cubbyllm.sources.wikidata import CACHE, WikidataSource
    from cubbyllm.sources.wikidata_times import WikiTimes
    src, today, rep = WikidataSource(cache_dir=CACHE, offline=True), T.today(), {}
    for name, path in SETS.items():
        rows = [json.loads(line) for line in open(expand(path), encoding="utf-8")]
        moved, read, items = [], 0, set()
        for r in rows:
            qid, pid = r.get("qid"), r.get("pid")
            if not qid or not pid:
                continue
            claims = src._claims(qid)
            if not claims:
                continue
            read += 1
            items.add(qid)
            raw_end = None
            for p in T.ITEM_ENDS:                       # the item's end as written, for the old rule
                for s in claims.get(p, []):
                    t = str((((s.get("mainsnak") or {}).get("datavalue") or {}).get("value") or {}).get("time") or "")
                    raw_end = raw_end or (t and (("-" if t.startswith("-") else "") + t[1:11]))
            for s in claims.get(pid, []):
                if s.get("rank") == "deprecated":
                    continue
                when = WikiTimes._qual_times(s)
                old = T.read(s, when, None)
                if "end" not in when and raw_end and old.get("end") is None:
                    old = dict(old, end=raw_end)
                new = T.read(s, when, T.item_end(claims))
                if old_ended(old, today) != T.ended(new):
                    moved.append({"id": r.get("id"), "qid": qid, "pid": pid, "old": old.get("end"), "new": new.get("end"),
                                  "ended now": T.ended(new)})
        rep[name] = {"rows": len(rows), "rows read in the live cache": read, "items": len(items), "moved": moved}
        print(f"{name}: {len(rows)} rows, {read} in the live cache; statements that read otherwise: {len(moved)}", moved[:5])
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
