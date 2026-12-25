"""validation/bench_fr_0159.py -- order 0159's reads: 0155's stage (`bench_tier_0155 --arm stage`: the served preset,
live Wikidata, the card's lock, PAUSE-CARD between turns), each turn also recording what the time check read.

The acceptance's tense line ("a question of the present read as the past: 0") reads the tense the time check took,
which no record kept: here `question_forms.time_check` is wrapped, and each turn's calls are kept on its row as
`time_read` ([{kind, tense, why}], in order; empty where the turn never reached the check). Nothing in `cubbyllm`
changes.

The fresh set is pinned by its hash (`SET_SHA_PINNED`, after the freeze and Cowork's salt) and read once. `--dev`
reads a spent set (the 20 spent French rows, the regression's three): its hash is recorded, not checked.

    python validation/bench_fr_0159.py --set <set> --out validation/logs/fr0159_<what>_<date>.jsonl [--dev]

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
from bench_tier_0155 import ARMS, FLAGS  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "984197f92bfd6c61ae77665242c379d506643d69e3aa98961f37cc93039247f9"   # built at 6c8ccafb, Cowork's salt cw0159-97795eee849c4cd2
READ: list = []


def record_time_reads() -> None:
    """Wrap the time check and the board's turn: each turn's checks kept on its record as `time_read`."""
    from cubby_serve import post
    from cubbyllm.reasoning import question_forms as Q
    if getattr(Q.time_check, "_recorded", False):
        return
    check, turn = Q.time_check, post._board_turn

    def recorded(kind, tense, year, when, value, now):
        why = check(kind, tense, year, when, value, now)
        READ.append({"kind": kind, "tense": tense, "why": why})
        return why

    def board_turn(*a, **k):
        READ.clear()
        rec = turn(*a, **k)
        rec["time_read"] = list(READ)
        return rec
    recorded._recorded = True
    Q.time_check, post._board_turn = recorded, board_turn
    if "time_read" not in B.KEEP:
        B.KEEP = tuple(B.KEEP) + ("time_read",)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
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
    os.environ.update(ARMS["stage"])
    record_time_reads()
    B.run(a.set, a.out, "served")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
