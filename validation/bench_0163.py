"""validation/bench_0163.py -- order 0163's reads: 0162's two arms with ``CB_WORLDS_AGREE=1``, as `bench_0162` reads
them (a row whose ``block`` is "first" is asked on the boot store, `bench_0162.FirstAsk`).

- **served:** 0162's served arm and ``CB_WORLDS_AGREE=1``; **stage:** 0162's stage arm and the flag;
- ``--flag-off``: the arm without ``CB_WORLDS_AGREE`` (the regression's "with the new flag off");
- every row keeps, beside 0162's fields, the check's note (``worlds_agree``: the property, the items, the outcome,
  the kinds, the doubts, what was shown), which the person never sees (`speech.audience.PROVENANCE_FIELDS`).

The acceptance set's hash is pinned after it is built with Cowork's salt (`SET_SHA_PINNED`); ``--dev`` reads a
spent or counts set, its hash recorded, not checked; ``--regression`` reads 0162's set, checked against 0162's pin.

    python validation/bench_0163.py --arm served|stage --set <set.jsonl> --out <read.jsonl>
        [--dev | --regression] [--flag-off]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0162 as P  # noqa: E402
import bench_fr_0159 as R  # noqa: E402
import bench_loop_wrongs_0150 as B  # noqa: E402
from event_set_0162 import KEPT  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "1cdacfc33f795dc09e2761397683d68f1c12c7a4165ae558be197522ad88cffa"   # 0163's set, built once at the freeze (989fcf9f) with Cowork's salt
FLAG = "CB_WORLDS_AGREE"
ARMS = {arm: {**env, FLAG: "1"} for arm, env in P.ARMS.items()}


def arm_env(arm: str, flag_off: bool = False) -> dict:
    """0162's arm (every other stage flag unset), then this order's flag unless `flag_off`."""
    os.environ.pop(FLAG, None)
    env = P.arm_env(arm)
    if not flag_off:
        os.environ[FLAG] = "1"
        env = {**env, FLAG: "1"}
    return env


def pinned(path: str, dev: bool, regression: bool) -> str:
    got = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
    want = P.SET_SHA_PINNED if regression else SET_SHA_PINNED
    if dev:
        return got
    if not want:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    if got != want:
        raise SystemExit(f"the set's hash {got} is not the pinned one")
    return want


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=sorted(ARMS))
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="a spent or counts set: its hash recorded, not checked")
    ap.add_argument("--regression", action="store_true", help="0162's set: its hash checked against 0162's pin")
    ap.add_argument("--flag-off", action="store_true", help=f"the arm without {FLAG} (the regression)")
    a = ap.parse_args(argv)
    B.SET_SHA = pinned(a.set, a.dev, a.regression)
    B.KEEP = tuple(dict.fromkeys((*B.KEEP, "worlds_agree")))
    arm_env(a.arm, a.flag_off)
    R.record_time_reads()
    blocks = any(r.get("block") for r in B.check_set(a.set))
    B.run(a.set, a.out, "served", before_row=P.FirstAsk() if blocks else None,
          meta_extra={"first_ask": {"undo": "reset_0162.Mark", "kept": KEPT}, "flag": FLAG,
                      "flag_on": not a.flag_off} if blocks else {"flag": FLAG, "flag_on": not a.flag_off})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
