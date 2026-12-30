"""validation/regression_0171.py -- order 0171's regression, row by row: each read made with ``CB_TALK_WHOLE`` and
``CB_TALK_SEED`` and an earlier read's flags (``bench_0171 --like``) against that read, as `regression_0170` compares
them (`regression_0166.bench`: the record, then the words the board shows).

The line (0171's Acceptance): **no right answer lost, no new wrong certified**, counted whatever the cause. Each
change gets 0170's cause, except a talk turn's, which is named by this order's two rules:
- **the guard:** the new turn dropped a draft (its record's ``talk_dropped``);
- **the seed:** a talk turn before and now whose words differ, no draft dropped (``CB_TALK_SEED`` changes every talk
  draw, as the order says).

    python validation/regression_0171.py --pair <new read> <old read> --set <set.jsonl> [...] --out <json>

Wired: STANDALONE (validation; reads logs only).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import regression_0166 as G  # noqa: E402
import regression_0170 as V  # noqa: E402

__wiring__ = "STANDALONE"

TALK = "talk drew another draft"


def relabel(res: dict, new: str) -> dict:
    recs = {r["id"]: r.get("rec") or {} for r in G._rows(new)}
    for m in list(res["moved rows"]) + list(res.get("other words") or []):
        if m.get("cause") == TALK:
            m["cause"] = "the guard" if recs.get(m["id"], {}).get("talk_dropped") else "the seed"
    res["moved by cause"] = dict(collections.Counter(m["cause"] for m in res["moved rows"]))
    res["other words by cause"] = dict(collections.Counter(o["cause"] for o in res.get("other words") or []))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, action="append", required=True, metavar=("NEW", "OLD"))
    ap.add_argument("--set", action="append", default=[], help="each pair's set, in order")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    out = {}
    for i, (new, old) in enumerate(a.pair):
        s = a.set[i] if i < len(a.set) else None
        out[f"{pathlib.Path(new).name} vs {pathlib.Path(old).name}"] = relabel(V.annotate(G.bench(new, old, s), new, s), new)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out.items():
        print(k, {x: v.get(x) for x in ("rows", "the same", "moved", "words only", "moved by cause",
                                         "other words by cause", "right lost", "new wrong")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
