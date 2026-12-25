"""validation/bench_tier_0155.py -- order 0155's reads: one arm of a set on the served preset, exactly as 0152's
(`bench_tier_0152`: 0150's served read, live Wikidata, the card's lock, PAUSE-CARD between turns), with the stage's
flags and the fresh set pinned.

    --arm tier    CB_STATEMENT_TIME=1 alone (0152's stage)
    --arm place   CB_PLACE_SUBJECT=1 and CB_PLACE_RELATION=1, no tier (0158's stage: the regression's "off", so the
                  line reads what 0155 adds -- the tier, 2c, 2d, 2e -- and not the placement 0153 and 0158 passed)
    --arm stage   CB_STATEMENT_TIME=1, CB_PLACE_SUBJECT=1 and CB_PLACE_RELATION=1 (0155's stage)

The fresh set is pinned by its hash (`SET_SHA_PINNED`, after the freeze and Cowork's salt) and read once an arm,
the same day. `--dev` reads a spent set (the development reads on 0150's, 0152's and 0153's sets): its hash is
recorded, not checked.

    python validation/bench_tier_0155.py --arm stage --set <set> --out validation/logs/tier0155_<what>_<date>.jsonl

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

FLAGS = ("CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION")
ARMS = {"tier": {"CB_STATEMENT_TIME": "1"}, "place": {f: "1" for f in FLAGS[1:]}, "stage": {f: "1" for f in FLAGS}}
SET_SHA_PINNED = "9c71e151974f5af486b3401deab7a49cc716619cc8bbb6ff7e4594483578321f"  # built 2026-12-25 with cw0155-5da1b83f32bb4ae6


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
    for k in FLAGS:
        os.environ.pop(k, None)
    os.environ.update(ARMS[a.arm])
    B.run(a.set, a.out, "served")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
