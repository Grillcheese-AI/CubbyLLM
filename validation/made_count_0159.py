"""Order 0159: how many one-item pairs the store gives for "De quoi est fait X ?" (Cowork 09:12: "Tell me before the
freeze how many one-item pairs the store gives"; under 20, the class takes what there is).

The pool is the builder's (`fr_birth_set_0159.made_pool`: the store's reverse lookup on P186 for its 32 materials).
An item is a pair when, as the builder draws: it has a French (or mul) label; that label names it alone in the
store; its P186 has one best statement, an item with names. Each item is fetched once and not kept (the builder's
client caches every item it reads). Spent pairs are counted too (none of the eight sets asked P186). Ruling 9
(10:22): the pairs whose label begins with a capital letter and has at most four words, the class's draw from then
on (`fr_birth_set_0159.present_label`), are counted apart.

    python validation/made_count_0159.py --out validation/logs/made_count_0159_<date>.json [--limit N] [--spent ...]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                                         "builders")]
import fr_birth_set_0159 as F  # noqa: E402
import loop_wrongs_0150 as L  # noqa: E402
from tier_set_0155 import spent_pairs  # noqa: E402

__wiring__ = "STANDALONE"


def label_of(e: dict) -> str | None:
    for want in ("fr", "mul"):
        for la, rank, t in e.get("names", []):
            if la == want and rank == 0:
                return t
    return None


def one_best(e: dict) -> str | None:
    best = [s for s in e.get("statements", []) if s["pid"] == 186 and s.get("rank") != 0 and s.get("best")]
    v = (best[0].get("value") or {}).get("entity") if len(best) == 1 else None
    return v


def count(st, pool: list, spent: set, every: int = 20000) -> dict:
    c, by_best, t0 = collections.Counter(), collections.Counter(), time.time()
    for i, (qid, _none) in enumerate(pool, 1):
        e = st.ask({"op": "get", "id": qid}) or {}
        lab = label_of(e)
        nbest = sum(s["pid"] == 186 and s.get("rank") != 0 and bool(s.get("best")) for s in e.get("statements", []))
        by_best[min(nbest, 3)] += 1
        if not lab:
            c["no French label"] += 1
            continue
        alone = st.items(lab) == {qid}
        v = one_best(e)
        c["label names it alone"] += alone
        c["one best value"] += bool(v)
        if alone and v:
            c["pairs"] += 1
            c["pairs spent"] += (qid, "P186") in spent
            c["pairs, ruling 9's label"] += F.present_label(lab)
        if i % every == 0:
            print(i, "of", len(pool), dict(c), f"{time.time() - t0:.0f}s", flush=True)
    return {"pool": len(pool), **dict(c), "best statements (3 = 3+)": dict(sorted(by_best.items())),
            "seconds": round(time.time() - t0)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="count the first N of the pool only (a timing)")
    ap.add_argument("--spent", nargs="*", default=[])
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    st = L.Store()
    pool = F.made_pool(st)
    out = {"materials": len(F.MATERIALS), **count(st, pool[:a.limit] if a.limit else pool, spent_pairs(a.spent))}
    if a.limit:
        out["limit"] = a.limit
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
