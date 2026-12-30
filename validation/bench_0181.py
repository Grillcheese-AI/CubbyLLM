"""validation/bench_0181.py -- order 0181's reads: the seven everyday date wordings (``CB_DATE_ASK_WORDINGS``).

0169's bench (`bench_0169.py`, its logic written out here, so neither changes the other) with 0169's three arms,
as its read metas list them, and this order's flag where 0169's stood. 0169's own ``CB_DATE_PRECISION`` is in no arm
(Cowork, 2026-12-30 15:32, Q2). Each row keeps the restatement too:

- ``--arm served``: 0162's served arm with 0166's ``CB_REPLY_LANG``.
- ``--arm stage_agree``: 0162's stage arm with 0163's, 0164's and 0167's flags. The gate is read here.
- ``--arm plain``: the served preset with this order's flag and no other ``CB_`` flag.
- ``--like <read>``: an earlier read's own flags (0167's eight regression reads), less ``CB_DATE_PRECISION``, with the
  set's hash checked against that read's.
- ``--flag-off``: the same read without this order's flag (today's answers on the same rows).

Cowork's two sealed sets (the order, 2026-12-30 16:04) are read by their hashes: the count set (`COUNT_SHA`) and the
held set (`SET_SHA_PINNED`). Any other set needs ``--dev``: a spent set, its hash recorded, not checked.

    python validation/bench_0181.py (--arm served|stage_agree|plain | --like <read.jsonl>) --set <set.jsonl>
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

COUNT_SHA = "e1264662ba6cdbdbda7b41a073741fb69ec7fc9a416a38240837ff794f0b23a1"        # count_0181.jsonl, 120 rows
SET_SHA_PINNED = "37fe48be3195a9d0d4481bfdb8fa9526124da701b338e8375459ed3a80a7078c"   # held_0181.jsonl, 120 rows
FLAG = "CB_DATE_ASK_WORDINGS"
PRECISION = "CB_DATE_PRECISION"                          # 0169's: in no arm of this order
LOOSE = "CB_WIKI_LOOSE_DATES"
ARMS = ("served", "stage_agree", "plain")
KEEP_MORE = ("lang", "entities", "worlds_agree", "loose_date", "restated")


def arm_env(arm: str, out: str, flag_off: bool = False) -> dict:
    """0169's arm (0166's, with 0167's flag in `stage_agree`) without 0169's flag; then this order's flag unless
    `flag_off`."""
    for k in (FLAG, LOOSE, PRECISION):
        os.environ.pop(k, None)
    if arm == "plain":
        for k in [k for k in os.environ if k.startswith("CB_")]:
            os.environ.pop(k)
        env = {} if flag_off else {FLAG: "1"}
        os.environ.update(env)
        return env
    env = L.arm_env(arm, out, flag_off=False)
    more = {LOOSE: "1"} if arm == "stage_agree" else {}
    if not flag_off:
        more[FLAG] = "1"
    os.environ.update(more)
    return {**env, **more}


def like_env(read: str, out: str, flag_off: bool = False) -> dict:
    """`read`'s own flags and no other ``CB_`` variable, less 0169's flag; a flag that names the read's log names
    `out`'s; then this order's flag unless `flag_off`."""
    flags = dict(L.meta_of(read).get("flags") or {})
    for k in [k for k in os.environ if k.startswith("CB_")]:
        os.environ.pop(k)
    for k, suffix in L.FILE_FLAGS.items():
        if k in flags:
            flags[k] = str(pathlib.Path(out).with_suffix(suffix))
    for k in (FLAG, PRECISION):
        flags.pop(k, None)
    if not flag_off:
        flags[FLAG] = "1"
    os.environ.update(flags)
    return flags


def pinned(path: str, dev: bool, like: str | None) -> str:
    raw = pathlib.Path(path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    want = (L.meta_of(like).get("set_sha256"),) if like else (COUNT_SHA, SET_SHA_PINNED)
    if dev and not like:
        return got
    lf = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()   # 0169's rule: a set its builder hashed with "\n"
    if not {got, lf} & {w for w in want if w}:                      # and Windows wrote "\r\n" is the same rows
        raise SystemExit(f"the set's hash {got} is not one pinned ({', '.join(w for w in want if w)})")
    return got


def holder(a) -> str:
    """The card lock's label: this order, the arm or the read it repeats, the set, the flag."""
    how = f"like {pathlib.Path(a.like).stem}" if a.like else a.arm
    where = "/".join(pathlib.Path(a.set).parts[-3:-1])
    return f"code-c: 0181 ({how}, {where}, {FLAG} {'off' if a.flag_off else 'on'})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    how = ap.add_mutually_exclusive_group(required=True)
    how.add_argument("--arm", choices=ARMS)
    how.add_argument("--like", help="an earlier read (.jsonl): its flags, its set's hash")
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="a count set or a spent set: its hash recorded, not checked")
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
