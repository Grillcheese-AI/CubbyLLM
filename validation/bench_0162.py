"""validation/bench_0162.py -- order 0162's reads: 0160's two arms with ``CB_FIRST_ASK=1`` (the split keeps to the
placed relation; the possessive leaves the seed), on a fresh chat store, as `bench_0160` reads them.

- **served:** ``CB_EVENT_WORDINGS=1`` and ``CB_FIRST_ASK=1``;
- **stage:** the three stage flags, ``CB_EVENT_WORDINGS=1`` and ``CB_FIRST_ASK=1``;
- ``--flag-off``: the arm without ``CB_FIRST_ASK`` (the regression's "with the new flag off").

The acceptance set's hash is pinned after it is built with Cowork's salt (`SET_SHA_PINNED`); ``--dev`` reads a
spent set (the counts, the regression), its hash recorded, not checked.

    python validation/bench_0162.py --arm served|stage --set <set.jsonl> --out <read.jsonl> [--dev] [--flag-off]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0160 as E  # noqa: E402
import bench_fr_0159 as R  # noqa: E402
import bench_loop_wrongs_0150 as B  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = ""                     # 0162's set, built once at the freeze with Cowork's salt
FLAG = "CB_FIRST_ASK"
ARMS = {arm: {**env, FLAG: "1"} for arm, env in E.ARMS.items()}


def arm_env(arm: str, flag_off: bool = False) -> dict:
    """The arm's flags (every other stage flag, 0160's and this one unset)."""
    for k in (*E.FLAGS, E.FLAG, FLAG):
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
