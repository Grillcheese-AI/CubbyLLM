"""validation/bench_0169.py -- order 0169's reads: a date said at the precision the store holds (``CB_DATE_PRECISION``).

Every arm but ``plain`` carries 0166's ``CB_REPLY_LANG`` (Cowork, 07:16, A: the French form comes from the record's language), then
this order's flag unless ``--flag-off``:

- ``--arm served``: 0162's served arm.
- ``--arm plain`` (Cowork, 07:52, b): the served preset with this order's flag and no other ``CB_`` flag (not
  0166's): what changes for users if only this flag is turned on. Reported, no floor; both kills hold on it.
- ``--arm stage_agree``: 0162's stage arm with 0163's ``CB_WORLDS_AGREE``, 0164's ``CB_WIKI_DATES`` (the read's
  rejected log) and 0167's ``CB_WIKI_LOOSE_DATES``.
- ``--like <read>``: an earlier read's own flags (every ``CB_`` variable its meta records, and no other), and this
  order's flag, with the set's hash checked against that read's: the regression's "the latest read of each set".
- ``--flag-off``: the same without this order's flag (today's answers on the same rows; off, bit for bit).

Each row keeps the loop's ``lang``, ``entities``, 0163's ``worlds_agree`` note (with this order's "said at the store's
precision" when it acts) and 0167's ``loose_date``, which `score_0169` and the Report read.

The acceptance set's hash is pinned at the freeze (`SET_SHA_PINNED`). ``--dev`` reads a counts or spent set: its hash
is recorded, not checked.

    python validation/bench_0169.py (--arm served|stage_agree|plain | --like <read.jsonl>) --set <set.jsonl>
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

SET_SHA_PINNED = "355161118d61bb14cd83a94c6b8db57885d9593fd5b56c9f49d6b011d3961d94"   # 0169's acceptance: 110 rows,
# drawn with Cowork's salt 09194d95f24b5c25 (09:17) by precision_set_0169 draw --per 10 --size millennium=5
FLAG = "CB_DATE_PRECISION"
LOOSE = "CB_WIKI_LOOSE_DATES"
ARMS = ("served", "stage_agree", "plain")
KEEP_MORE = ("lang", "entities", "worlds_agree", "loose_date")


def arm_env(arm: str, out: str, flag_off: bool = False) -> dict:
    """0166's arm with its own flag on (every arm, Cowork 07:16 A); `stage_agree` with 0167's flag too; then this
    order's flag unless `flag_off`."""
    for k in (FLAG, LOOSE):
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
    """`read`'s own flags and no other ``CB_`` variable; a flag that names the read's log names `out`'s; then this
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
    raw = pathlib.Path(path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    want = L.meta_of(like).get("set_sha256") if like else SET_SHA_PINNED
    if dev and not like:
        return got
    if not want:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    lf = hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()   # the builder hashed its rows with "\n" while
    if want not in (got, lf):                                       # Windows wrote them "\r\n" (fixed since): same rows
        raise SystemExit(f"the set's hash {got} is not the one pinned ({want})")
    return got                                           # the file's own bytes: what 0150's check_set hashes again


def holder(a) -> str:
    """The card lock's label: this order, the arm or the read it repeats, the set, the flag."""
    how = f"like {pathlib.Path(a.like).stem}" if a.like else a.arm
    where = "/".join(pathlib.Path(a.set).parts[-3:-1])
    return f"code-a: 0169 ({how}, {where}, {FLAG} {'off' if a.flag_off else 'on'})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    how = ap.add_mutually_exclusive_group(required=True)
    how.add_argument("--arm", choices=ARMS)
    how.add_argument("--like", help="an earlier read (.jsonl): its flags, its set's hash")
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="a counts or spent set: its hash recorded, not checked")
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
