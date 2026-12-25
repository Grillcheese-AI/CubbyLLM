"""validation/counts_0155h.py -- order 0155 item 2d on the live source (Code C, 2026-12-25): the property's constraint
as the live source holds it, and what 2d's verdict (`several_values.verdict`) gives on the states `counts_0155e`
counted on the store, read on the live cache.

The store's capital (P36) carries the single-value constraint; the live source's carries the single-best-value one,
with its own exceptions and separators. So each state's verdict is read twice: as built (single best value as
today: `SINGLE_BEST_AS_TODAY`) and with single best value read as single value after the rank (its exceptions and
its separators applying).

Run at `a460521a`, before Cowork's ruling (2026-12-25 05:12) to read the two alike: the flag it toggles has left
`several_values` since, so at a later commit both columns read single best value as single value.

    python validation/counts_0155h.py --out validation/logs/counts_0155h_<date>.json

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

PIDS = {"P36": "capital", "P38": "currency", "P37": "official language"}
COUNTED = ROOT / "validation" / "logs" / "counts_0155e_2026-12-24.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_STATEMENT_TIME"] = "1"
    from cubbyllm.reasoning import several_values as S
    from cubbyllm.reasoning import statement_time as T
    from cubbyllm.sources.wikidata import CACHE, WikidataSource
    from loop_wrongs_0150 import Store
    src, st = WikidataSource(cache_dir=CACHE, offline=True), Store()
    counted = json.loads(COUNTED.read_text(encoding="utf-8"))["rows"]
    rep = {"constraints": {}, "states": {}}
    for pid, name in PIDS.items():
        c = S.constraint(src, pid)
        rep["constraints"][name] = c
        print(name, c and c["kind"], c and len(c["exceptions"]), c and c["separators"])
        rows = []
        for store_verdict, items in counted.get(name, {}).items():
            for it in items:
                qid = it["item"]
                claims = src._claims(qid)
                if not claims:
                    rows.append({"item": qid, "label": it["label"], "store": store_verdict, "live": "not cached"})
                    continue
                sts = [x for x in claims.get(pid, []) if x.get("rank") != "deprecated"]
                now = S.standing_best(sts, T.item_end(claims))
                vals = list(dict.fromkeys(((x.get("mainsnak") or {}).get("datavalue") or {}).get("value", {}).get("id")
                                          for x in now))
                built = S.verdict(c, qid, sts, T.item_end(claims)) if len(vals) > 1 else "one value after the rank"
                S.SINGLE_BEST_AS_TODAY = False
                read = S.verdict(c, qid, sts, T.item_end(claims)) if len(vals) > 1 else built
                S.SINGLE_BEST_AS_TODAY = True
                rows.append({"item": qid, "label": it["label"], "store": store_verdict, "values now": len(vals),
                             "names": [st.label(v, "en") or v for v in vals], "built": built,
                             "single best read as single": read})
        rep["states"][name] = rows
        tally = {}
        for r in rows:
            k = f"built {r.get('built', r.get('live'))}; read as single {r.get('single best read as single', '-')}"
            tally[k] = tally.get(k, 0) + 1
        rep.setdefault("tally", {})[name] = tally
        print("  ", tally)
        for r in rows if pid == "P36" else []:
            print(f"  {r['label']}: store {r['store']}; live {r.get('values now', r.get('live'))} now;"
                  f" built {r.get('built')}; read as single {r.get('single best read as single')}; {r.get('names')}")
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
