"""validation/builders/claim_relations_0017.py -- the relations that take one value at a time, for 0017's "no".

Reads, from the hot Wikidata store (0055's, the 2025-12-29 dump the facts come from), every property whose value the
store can say (``wd_store_values.SAYABLE``) and that carries a single-value constraint (P2302 = Q19474404) or a
single-best-value constraint (Q52060874: one preferred value, as place of birth and date of birth have). It writes
``cubbyllm/reasoning/claim_relations.json``: {"fetched", "source", "dump", "count", "single_value": {pid: label}}.
Wikidata is CC0. A constraint with a separator (P4155: one value per start time, as heads of state have) is still
one value at a time, so it stays in. The store, not the live query service: the constraints are the dump's own, the
same day as the facts they judge (and the service was rate-limited to 1 request a minute on 2026-12-23).

    python validation/builders/claim_relations_0017.py [--out PATH]
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
__wiring__ = "STANDALONE"

OUT = ROOT / "cubbyllm" / "reasoning" / "claim_relations.json"
CONSTRAINTS = {"Q19474404": "single-value", "Q52060874": "single-best-value"}


def single_valued(ask, top: int = 14_000) -> tuple[dict, dict]:
    """({pid: English label}, {pid: the constraint's kind}) for the sayable properties with either constraint."""
    from cubbyllm.worlds import wd_store_values as vals
    labels = {}
    for lo in range(1, top + 1, 1000):
        got = ask({"op": "brief", "ids": [f"P{i}" for i in range(lo, lo + 1000)], "lang": "en"}) or {}
        labels.update({p: b["label"] for p, b in got.items()
                       if p.startswith("P") and b.get("label") and b.get("datatype") in vals.SAYABLE})
    out, kind = {}, {}
    for p in sorted(labels, key=lambda p: int(p[1:])):
        e = ask({"op": "get", "id": p}) or {}
        ks = [CONSTRAINTS[q] for s in e.get("statements", []) if s.get("pid") == 2302
              for q in [(s.get("value") or {}).get("entity")] if q in CONSTRAINTS]
        if ks:
            out[p], kind[p] = labels[p], sorted(set(ks))
    return out, kind


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import value
    from cubby_serve.board.store_client import StoreClient
    store = value("CUBBY_WD_STORE")
    with open(os.path.join(store, "manifest.json"), encoding="utf-8") as f:
        dump = json.load(f).get("dump_date")
    got, kind = single_valued(StoreClient(value("CUBBY_WDSTORE_EXE"), store).ask)
    doc = {"fetched": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "source": "the hot Wikidata store (order 0055), P2302 = Q19474404 or Q52060874 (Wikidata, CC0)",
           "dump": dump, "count": len(got), "single_value": got, "constraint": kind}
    pathlib.Path(a.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(got)} sayable properties with a single-value or single-best-value constraint (dump {dump}) -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
