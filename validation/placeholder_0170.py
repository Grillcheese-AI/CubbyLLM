"""validation/placeholder_0170.py -- found on the way in order 0170's counts (Cowork, 13:52): a reply that says a
template placeholder ("[date],") to the person. From the logs only (no read, no card): every read since 0158, each
row whose shown words (the reply, else the answer) hold a bracketed placeholder (``PLACEHOLDER``), by arm (plain
included), by 0170's flag, by route, by wording and by language; and the words said.

    python validation/placeholder_0170.py <reads' folders...> --out <json> [--since 2026-12-25] [--benches <dir>]

Wired: STANDALONE (validation; reads logs only).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import re
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]
import count_0170 as X  # noqa: E402

__wiring__ = "STANDALONE"

PLACEHOLDER = re.compile(r"\[(?:[A-Za-zÀ-ÿ_]+(?: [A-Za-zÀ-ÿ_]+){0,3})\]")   # "[date]", "[your name]"; not "[1]"
FLAG = "CB_FACT_ROUTE"


def count(folders: list, benches: str, since: str) -> dict:
    idx, rows, reads = X.C.set_rows(benches), [], collections.Counter()
    for p in X.all_reads(folders, since):
        meta, b = X.meta_of(p), os.path.basename(p)
        flags = {k: v for k, v in (meta.get("flags") or {}).items() if k.startswith("CB_")}
        arm, flag = X.arm_of(flags), ("on" if flags.get(FLAG) == "1" else "off")
        reads[f"{arm} | {FLAG} {flag}"] += 1
        for line in open(p, encoding="utf-8"):
            d = json.loads(line)
            rec, text, rid = d.get("rec") or {}, d.get("text") or "", d.get("id") or ""
            shown = rec.get("reply") or rec.get("answer") or ""
            if not PLACEHOLDER.search(str(shown)):
                continue
            q = idx.get((rid, text))
            rows.append({"read": b, "arm": arm, "flag": flag, "id": rid, "text": text, "shown": shown,
                         "route": "talk" if rec.get("kind") == "chat" else "ask", "certified": bool(rec.get("verified")),
                         "wording": X.wording_of(q, rid), "lang": X.lang_of(q, text)})
    tally = lambda *ks: dict(collections.Counter(" | ".join(str(r[k]) for k in ks) for r in rows).most_common())
    return {"reads": sum(reads.values()), "reads by arm": dict(reads), "rows": len(rows),
            "by arm and flag": tally("arm", "flag"), "by route": tally("route"), "by language": tally("lang"),
            "by wording": tally("wording", "lang", "route"), "said": tally("shown"), "by read": tally("read"),
            "certified": sum(r["certified"] for r in rows), "the rows": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("reads", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--since", default="2026-12-25")
    ap.add_argument("--benches", default=None, help="default: $CUBBY_DATASETS/benches")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from cubbyllm.local_paths import value
    out = count(a.reads, a.benches or os.path.join(value("CUBBY_DATASETS"), "benches"), a.since)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("the rows", "by read")}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
