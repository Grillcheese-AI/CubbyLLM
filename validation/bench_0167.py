"""validation/bench_0167.py -- order 0167's reads: 0162's arm with 0163's and 0164's flags, then this order's
``CB_WIKI_LOOSE_DATES`` (Cowork, 21:14, Q3: it acts only where both are on), as `bench_0166` reads an arm.

- ``--arm stage_agree`` (the dev read and the acceptance): the stage arm with 0163's ``CB_WORLDS_AGREE=1`` and 0164's
  ``CB_WIKI_DATES`` (the read's rejected log), and this order's flag. 0166's ``CB_REPLY_LANG`` stays off, as in every
  arm users get today. ``served`` and ``stage`` are 0162's arms with this flag and nothing else: in them the flag acts
  on nothing, by its rule.
- ``--like <read>``: an earlier read's own flags (every ``CB_`` variable its meta records), and this order's flag,
  with the set's hash checked against that read's. This is the regression's "the latest read of each set".
- ``--flag-off``: the same without this order's flag.
- Each row keeps the loop's ``loose_date`` (the read and its mark) and 0163's ``worlds_agree`` note, which the scorer
  reads.

The acceptance set's hash is pinned at the freeze (`SET_SHA_PINNED`). ``--dev`` reads a spent or
counts set: its hash is recorded, not checked.

    python validation/bench_0167.py (--arm served|stage|stage_agree | --like <read.jsonl>) --set <set.jsonl>
        --out <read.jsonl> [--dev] [--flag-off]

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
import bench_0166 as L  # noqa: E402
import bench_fr_0159 as R  # noqa: E402
import bench_loop_wrongs_0150 as B  # noqa: E402
from event_set_0162 import KEPT  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "e88870bb5b512a7483e039327d2a723cffad61ef87c901a2babc53eb1454d03c"   # 0167's acceptance: every
# fresh value once (no draw, Cowork 21:58), built by loose_set_0167 --which fresh at the freeze; the fixed string
# "0167-acceptance" orders the rows and picks each one's wording (loose_set_0167_acceptance_2026-12-26.log)
FLAG = "CB_WIKI_LOOSE_DATES"
KEEP_MORE = ("lang", "entities", "worlds_agree", "loose_date")


def arm_env(arm: str, out: str, flag_off: bool = False) -> dict:
    """0166's arm, with 0166's own flag off; then this order's flag unless `flag_off`."""
    os.environ.pop(FLAG, None)
    env = L.arm_env(arm, out, flag_off=True)
    if not flag_off:
        os.environ[FLAG] = "1"
        env = {**env, FLAG: "1"}
    return env


def like_env(read: str, out: str, flag_off: bool = False) -> dict:
    """`read`'s own flags, and no other ``CB_`` variable; a flag that names the read's log names `out`'s; then this
    order's flag unless `flag_off`."""
    flags = dict(L.meta_of(read).get("flags") or {})
    for k in [k for k in os.environ if k.startswith("CB_")]:
        os.environ.pop(k)
    for k, suffix in L.FILE_FLAGS.items():
        if k in flags:
            flags[k] = str(pathlib.Path(out).with_suffix(suffix))
    flags.pop(FLAG, None)
    if not flag_off:
        flags[FLAG] = "1"
    os.environ.update(flags)
    return flags


def pinned(path: str, dev: bool, like: str | None) -> str:
    got = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
    want = L.meta_of(like).get("set_sha256") if like else SET_SHA_PINNED
    if dev and not like:
        return got
    if not want:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    if got != want:
        raise SystemExit(f"the set's hash {got} is not the one pinned ({want})")
    return want


def holder(a) -> str:
    """The card lock's label: this order, the arm or the read it repeats, the set, the flag."""
    how = f"like {pathlib.Path(a.like).stem}" if a.like else a.arm
    where = "/".join(pathlib.Path(a.set).parts[-3:-1])
    return f"code-c: 0167 ({how}, {where}, {FLAG} {'off' if a.flag_off else 'on'})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    how = ap.add_mutually_exclusive_group(required=True)
    how.add_argument("--arm", choices=L.ARMS)
    how.add_argument("--like", help="an earlier read (.jsonl): its flags, its set's hash")
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="a spent or counts set: its hash recorded, not checked")
    ap.add_argument("--flag-off", action="store_true", help=f"the read without {FLAG}")
    a = ap.parse_args(argv)
    B.SET_SHA = pinned(a.set, a.dev, a.like)
    B.KEEP = tuple(dict.fromkeys((*B.KEEP, *KEEP_MORE)))
    env = like_env(a.like, a.out, a.flag_off) if a.like else arm_env(a.arm, a.out, a.flag_off)
    row = (L.meta_of(a.like).get("row") if a.like else None) or "served"
    R.record_time_reads()
    blocks = any(r.get("block") for r in B.check_set(a.set))
    meta = {"flag": FLAG, "flag_on": not a.flag_off, "like": a.like and pathlib.Path(a.like).name, "arm": a.arm,
            "env": env}
    B.run(a.set, a.out, row, before_row=P.FirstAsk() if blocks else None,
          meta_extra={"first_ask": {"undo": "reset_0162.Mark", "kept": KEPT}, **meta} if blocks else meta,
          holder=holder(a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
