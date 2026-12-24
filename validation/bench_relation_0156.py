"""validation/bench_relation_0156.py -- order 0156's reads: one arm of a set on the served preset, exactly as 0154's
(`bench_relation_0154`: 0150's served read, live Wikidata, the card's lock), with 0156's set pinned.

    --arm base   CB_PLACE_SUBJECT=1 alone
    --arm new    CB_PLACE_SUBJECT=1 and CB_PLACE_RELATION=1

The fresh set (360) is pinned by its hash (`SET_SHA_PINNED`, after the freeze and Cowork's salt) and read once an
arm, the same day. `--dev` reads a spent set (the development reads and the regression reads at the frozen commit:
0150's, 0153's and 0154's sets): its hash is recorded, not checked.

    python validation/bench_relation_0156.py --arm new --set <set> --out validation/logs/acc0156_new_<date>.jsonl
    python validation/relation_0156_score.py <set.jsonl> <the read> [--against <the base arm's read>]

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
from bench_relation_0154 import ARMS  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "1d7fe990778904b7961c2189d533a8d42844b5c84f35e7a6c5a457a56bb3e2e0"  # built 2026-12-24 with cw0156-cf556d551b9973bb


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--arm", required=True, choices=sorted(ARMS))
    ap.add_argument("--dev", action="store_true", help="a spent set: its hash recorded, not checked")
    a = ap.parse_args(argv)
    got = hashlib.sha256(pathlib.Path(a.set).read_bytes()).hexdigest()
    if a.dev:
        B.SET_SHA = got
    elif not SET_SHA_PINNED:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    elif got != SET_SHA_PINNED:
        raise SystemExit(f"the set's hash {got} is not the pinned one")
    else:
        B.SET_SHA = SET_SHA_PINNED
    for k in ("CB_PLACE_SUBJECT", "CB_PLACE_RELATION"):
        os.environ.pop(k, None)
    os.environ.update(ARMS[a.arm])
    B.run(a.set, a.out, "served")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
