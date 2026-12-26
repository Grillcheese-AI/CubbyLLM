"""validation/bench_0162.py -- order 0162's reads: 0160's two arms with ``CB_FIRST_ASK=1`` (the split keeps to the
placed relation; the possessive leaves the seed), on a fresh chat store, as `bench_0160` reads them.

- **served:** ``CB_EVENT_WORDINGS=1`` and ``CB_FIRST_ASK=1``;
- **stage:** the three stage flags, ``CB_EVENT_WORDINGS=1`` and ``CB_FIRST_ASK=1``;
- ``--flag-off``: the arm without ``CB_FIRST_ASK`` (the regression's "with the new flag off");
- **first ask** (item 6, Cowork 21:46, 22:03, 22:37): a row whose ``block`` is "first" is asked on the boot store.
  The brain is marked before the read's first row (`reset_0162.Mark`); ``Mark.undo()`` runs before every first-ask
  row and before the first row after a first-ask block. Every row records, under ``before``, the labels the store
  held for its property ahead of its turn (``held``: none on a first ask; some on a later ask), and the undo's cost.
  Rows without a ``block`` read as before. The read's meta says what the undo leaves as it is (`KEPT`).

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
from event_set_0162 import KEPT  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "425bddaef90a5d19572f1d7766e1c4a617e0781806b36734c4431b3cbd3b9a12"   # 0162's set, built once at the freeze with Cowork's salt
FLAG = "CB_FIRST_ASK"
ARMS = {arm: {**env, FLAG: "1"} for arm, env in E.ARMS.items()}


def arm_env(arm: str, flag_off: bool = False) -> dict:
    """The arm's flags (every other stage flag, 0160's and this one unset)."""
    for k in (*E.FLAGS, E.FLAG, FLAG):
        os.environ.pop(k, None)
    env = {k: v for k, v in ARMS[arm].items() if not (flag_off and k == FLAG)}
    os.environ.update(env)
    return env


class FirstAsk:
    """`bench_loop_wrongs_0150.run`'s `before_row`: the mark at the first row, the undo around a first-ask block, and
    each row's held labels for its property (read with a table of its own, so the brain's is not loaded early)."""

    def __init__(self) -> None:
        self.mark, self.prev, self.table = None, False, None

    def held(self, brain, pid) -> list:
        known = getattr(getattr(brain, "ask_loop", None), "known", None)
        rels = getattr(known, "_rels", None) or ()
        return sorted(x for x in rels if pid and self.one(x, self.table) == pid)

    def __call__(self, r: dict, brain) -> dict:
        got, first = {}, r.get("block") == "first"
        if self.mark is None:
            import json as J
            import reset_0162 as Z
            from cubbyllm.reasoning import place_relation as PR
            from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE
            self.one = PR.one
            self.table = PR.load(J.loads(PROPERTY_TABLE.read_text(encoding="utf-8")))   # handed in: not kept
            self.mark = Z.Mark(brain)
            got["mark_s"] = self.mark.seconds
        elif first or self.prev:
            got["undo_s"] = self.mark.undo()["seconds"]
        self.prev = first
        got["held"] = self.held(brain, r.get("pid"))
        return got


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
    blocks = any(r.get("block") for r in B.check_set(a.set))
    B.run(a.set, a.out, "served", before_row=FirstAsk() if blocks else None,
          meta_extra={"first_ask": {"undo": "reset_0162.Mark", "kept": KEPT}} if blocks else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
