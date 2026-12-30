"""validation/bench_0160.py -- order 0160's reads, in its two arms (ruling 7), each turn also recording what the time
check read (`bench_fr_0159.record_time_reads`: `time_read` on the row):

- **served:** the served preset with `CB_EVENT_WORDINGS=1` alone (what a user of today's Cubby would gain);
- **stage:** 0155's stage (`CB_STATEMENT_TIME`, `CB_PLACE_SUBJECT`, `CB_PLACE_RELATION`) with it.

`--flag-off` reads the arm without `CB_EVENT_WORDINGS` (the regression's "flag off"). The fresh set is pinned by its
hash (`SET_SHA_PINNED`, after the freeze and Cowork's salt) and read once in each arm; `--dev` reads a spent set (the
development rows, the regression's sets): its hash is recorded, not checked.

    python validation/bench_0160.py --arm served|stage --set <set> --out validation/logs/r0160_<what>_<date>.jsonl [--dev] [--flag-off]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench_fr_0159 as R  # noqa: E402
import bench_loop_wrongs_0150 as B  # noqa: E402
from bench_tier_0155 import FLAGS  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "cdfb3ef03742da9962ff58b40c8d480703c7ab3f3ecd19e3141fce3b4077a30b"   # the 375, built once at 79d56548 with Cowork's salt (2026-12-25, 19:16)
FLAG = "CB_EVENT_WORDINGS"
ARMS = {"served": {FLAG: "1"}, "stage": {**{f: "1" for f in FLAGS}, FLAG: "1"}}


def arm_env(arm: str, flag_off: bool = False) -> dict:
    """The arm's flags (every other one of the five unset)."""
    for k in FLAGS + (FLAG,):
        os.environ.pop(k, None)
    env = {k: v for k, v in ARMS[arm].items() if not (flag_off and k == FLAG)}
    os.environ.update(env)
    return env


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=sorted(ARMS))
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="a spent set: its hash recorded, not checked")
    ap.add_argument("--flag-off", action="store_true", help=f"the arm without {FLAG} (the regression)")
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
    arm_env(a.arm, a.flag_off)
    R.record_time_reads()
    B.run(a.set, a.out, "served")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
