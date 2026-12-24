"""validation/bench_relation_0154.py -- order 0154's reads: one arm of a set on the served preset. The read itself is
0150's (`bench_loop_wrongs_0150.run`, row `served`: the stack's `cubby` preset as mounted, live Wikidata, the store's
folder on disk for placement, the card's lock, the network rules, the source's API errors counted); only the set's
hash and the flags differ.

    --arm base   CB_PLACE_SUBJECT=1 alone (0153's placement, accepted)
    --arm new    CB_PLACE_SUBJECT=1 and CB_PLACE_RELATION=1 (this order)

The acceptance set is pinned by its hash (`SET_SHA_PINNED`, after the freeze and Cowork's salt) and read once an arm,
the same day. `--dev` reads a spent set (0150's, 0152's, 0153's) for the development counts: its hash is recorded,
not checked against a registration.

    python validation/bench_relation_0154.py --arm new --dev --set <spent set> --out validation/logs/dev0154_<what>_<date>.jsonl
    python validation/relation_0154_score.py <set.jsonl> <the read>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_loop_wrongs_0150 as B  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "3bd7ce7bc1ca4e0de73fedc66f59b92ca2e610fad8feca258a2ca2b2c82bd801"  # built 2026-12-24 with cw0154-603c18f162654c92
ARMS = {"base": {"CB_PLACE_SUBJECT": "1"}, "new": {"CB_PLACE_SUBJECT": "1", "CB_PLACE_RELATION": "1"}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--arm", required=True, choices=sorted(ARMS))
    ap.add_argument("--dev", action="store_true", help="a spent set: its hash recorded, not checked")
    a = ap.parse_args(argv)
    if a.dev:
        B.SET_SHA = hashlib.sha256(pathlib.Path(a.set).read_bytes()).hexdigest()
    elif not SET_SHA_PINNED:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    else:
        B.SET_SHA = SET_SHA_PINNED
    for k in ("CB_PLACE_SUBJECT", "CB_PLACE_RELATION"):
        os.environ.pop(k, None)
    os.environ.update(ARMS[a.arm])
    B.run(a.set, a.out, "served")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
