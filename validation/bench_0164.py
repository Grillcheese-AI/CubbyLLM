"""validation/bench_0164.py -- order 0164's reads: 0162's two arms with ``CB_WIKI_DATES``, as `bench_0162` reads them
(a row whose ``block`` is "first" is asked on the boot store, `bench_0162.FirstAsk`).

- **served:** 0162's served arm and the flag; **stage:** 0162's stage arm and the flag (Cowork, 10:45: the arms as in
  0163; 0163's ``CB_WORLDS_AGREE`` stays off, unless ``--worlds-agree`` asks for it: a read of 0163's set, as its
  latest read was, each row keeping the check's note, ``worlds_agree``, as `bench_0163` keeps it: 0163's scorer reads
  it. Added after the first flag-off read of 0163's set, at 12:50, kept no note: 39 rows scored apart from the
  same replies);
- the flag names the read's rejected log, ``<read>.wiki_rejected.jsonl`` (the wiki world's triples it did not load);
- ``--flag-off``: the arm without ``CB_WIKI_DATES`` (the regression's "with the new flag off").

The acceptance set's hash is pinned after it is built with Cowork's salt (`SET_SHA_PINNED`); ``--dev`` reads a spent or
counts set, its hash recorded, not checked.

    python validation/bench_0164.py --arm served|stage --set <set.jsonl> --out <read.jsonl> [--dev] [--flag-off]
        [--worlds-agree]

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

SET_SHA_PINNED = "8a40259df5d4853b5d34b1eaffda7597ac889148a0303134e8574ac222e2599b"   # 0164 acceptance, Cowork's salt, 11:21
FLAG, AGREE = "CB_WIKI_DATES", "CB_WORLDS_AGREE"


def arm_env(arm: str, out: str, flag_off: bool = False, agree: bool = False) -> dict:
    """0162's arm (every other stage flag unset), then this order's flag (its value the rejected log) unless
    `flag_off`, and 0163's flag when `agree`."""
    for k in (FLAG, AGREE):
        os.environ.pop(k, None)
    env = P.arm_env(arm)
    extra = {}
    if not flag_off:
        extra[FLAG] = str(pathlib.Path(out).with_suffix(".wiki_rejected.jsonl"))
    if agree:
        extra[AGREE] = "1"
    os.environ.update(extra)
    return {**env, **extra}


def pinned(path: str, dev: bool) -> str:
    got = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
    if dev:
        return got
    if not SET_SHA_PINNED:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    if got != SET_SHA_PINNED:
        raise SystemExit(f"the set's hash {got} is not the pinned one")
    return got


def holder(a) -> str:
    """The card lock's label: this order, the arm, the set and the flag (Cowork, 13:03: the lock and the card notes
    agree; before, every read's lock said 0150's label)."""
    where = "/".join(pathlib.Path(a.set).parts[-3:-1])
    return f"code-c: 0164 ({a.arm}, {where}, {FLAG} {'off' if a.flag_off else 'on'}{', agree' if a.worlds_agree else ''})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=sorted(P.ARMS))
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="a spent, counts or regression set: its hash recorded, not checked")
    ap.add_argument("--flag-off", action="store_true", help=f"the arm without {FLAG} (the regression)")
    ap.add_argument("--worlds-agree", action="store_true", help=f"with {AGREE} (0163's set, as its latest read)")
    a = ap.parse_args(argv)
    B.SET_SHA = pinned(a.set, a.dev)
    if a.worlds_agree:                               # the check's note, as bench_0163 keeps it (0163's scorer reads it)
        B.KEEP = tuple(dict.fromkeys((*B.KEEP, "worlds_agree")))
    arm_env(a.arm, a.out, a.flag_off, a.worlds_agree)
    R.record_time_reads()
    blocks = any(r.get("block") for r in B.check_set(a.set))
    meta = {"flag": FLAG, "flag_on": not a.flag_off, "worlds_agree": a.worlds_agree}
    B.run(a.set, a.out, "served", before_row=P.FirstAsk() if blocks else None,
          meta_extra={"first_ask": {"undo": "reset_0162.Mark", "kept": KEPT}, **meta} if blocks else meta,
          holder=holder(a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
