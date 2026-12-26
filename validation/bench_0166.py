"""validation/bench_0166.py -- order 0166's reads, with ``CB_REPLY_LANG`` (the reply speaks the question's language).

Two ways to set a read's flags:
- ``--arm served|stage|stage_agree``: 0162's arm, as `bench_0162` reads it, then this order's flag (the counts and
  the acceptance). ``stage_agree`` is the stage arm with 0163's ``CB_WORLDS_AGREE`` and 0164's ``CB_WIKI_DATES``
  (the flags of the latest stage read of 0163's set, `reg0164_on_w0163stage`): a disagreement needs the check;
- ``--like <read.jsonl>``: an earlier read's own flags, every ``CB_`` variable its meta records and no other, then
  this order's flag (the regression row by row against that read). Its set's hash is checked against that read's
  (``--dev``: a set of rows that read read, by id and text: a dev read on some of them).
  The flags that name a file (0164's ``CB_WIKI_DATES``, the rejected log) name this read's own.

``--flag-off``: the same read without ``CB_REPLY_LANG``. Each row keeps, beside the runner's fields, the record's
``lang``, ``dont_know`` (no door counts a refusal spoken), ``entities`` (the names the reader took out) and 0163's
``worlds_agree`` note (a disagreement's kind).

The acceptance set's hash is pinned after it is built with Cowork's salt (`SET_SHA_PINNED`); ``--dev`` reads a spent or
counts set, its hash recorded, not checked.

    python validation/bench_0166.py (--arm served|stage|stage_agree | --like <read.jsonl>) --set <set.jsonl> --out <read.jsonl>
        [--dev] [--flag-off]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0162 as P  # noqa: E402
import bench_fr_0159 as R  # noqa: E402
import bench_loop_wrongs_0150 as B  # noqa: E402
from event_set_0162 import KEPT  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "29d740b27d23c0e71318a9772c7eba2515eea06291ad20c014b13cea64d8d0ba"   # 0166's acceptance set
CLAIMS_SHA_PINNED = "b12e580f9e671dfe813d0e50d3cc5169af0896f8a03ac71c5f68a84fb7386685"  # its claims (claims_0017
# reads them; the chain checks this hash before). Both built by lang_set_0166 with Cowork's salt cw0166-ac91fc057bf62441
# (16:53, after the freeze at 08e7d189); lang_set_0166_acceptance_2026-12-26.log.
FLAG = "CB_REPLY_LANG"
KEEP_MORE = ("lang", "dont_know", "entities", "worlds_agree")
FILE_FLAGS = {"CB_WIKI_DATES": ".wiki_rejected.jsonl"}  # a flag whose value is the read's own log: this read's
AGREE = {"CB_WORLDS_AGREE": "1", "CB_WIKI_DATES": None}   # stage_agree: the stage arm and these (None: the read's log)
ARMS = (*sorted(P.ARMS), "stage_agree")


def meta_of(read: str) -> dict:
    return json.loads(pathlib.Path(read).with_suffix(".meta.json").read_text(encoding="utf-8"))


def like_env(read: str, out: str, flag_off: bool = False) -> dict:
    """`read`'s own flags (every ``CB_`` variable its meta records, and no other), this order's flag unless
    `flag_off`; a flag that names the read's log names `out`'s."""
    flags = dict(meta_of(read).get("flags") or {})
    for k in [k for k in os.environ if k.startswith("CB_")]:
        os.environ.pop(k)
    for k, suffix in FILE_FLAGS.items():
        if k in flags:
            flags[k] = str(pathlib.Path(out).with_suffix(suffix))
    flags.pop(FLAG, None)
    if not flag_off:
        flags[FLAG] = "1"
    os.environ.update(flags)
    return flags


def arm_env(arm: str, out: str, flag_off: bool = False) -> dict:
    """0162's arm (every other stage flag unset; `stage_agree`: the stage arm and `AGREE`), then this order's flag
    unless `flag_off`."""
    for k in (FLAG, *AGREE):
        os.environ.pop(k, None)
    env = P.arm_env("stage" if arm == "stage_agree" else arm)
    if arm == "stage_agree":
        more = {k: v or str(pathlib.Path(out).with_suffix(FILE_FLAGS[k])) for k, v in AGREE.items()}
        os.environ.update(more)
        env = {**env, **more}
    if not flag_off:
        os.environ[FLAG] = "1"
        env = {**env, FLAG: "1"}
    return env


def read_rows(path: str) -> set:
    """(id, text) of every row a read (or a set) holds."""
    import json
    return {(r.get("id"), r.get("text")) for r in map(json.loads, open(path, encoding="utf-8")) if r}


def pinned(path: str, dev: bool, like: str | None) -> str:
    """The set's hash, checked: against the pin, or `like`'s set. ``--dev`` with ``--like`` (a dev read on rows an
    earlier read read, Cowork 17:24): every row of the set, by id and text, is one that read read."""
    got = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
    want = meta_of(like).get("set_sha256") if like else SET_SHA_PINNED
    if dev and not like:
        return got
    if dev and like and got != want:
        rows = read_rows(path)
        if not rows or not rows <= read_rows(like):
            raise SystemExit(f"--dev --like: the set holds rows {like} did not read")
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
    return f"code-c: 0166 ({how}, {where}, {FLAG} {'off' if a.flag_off else 'on'})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    how = ap.add_mutually_exclusive_group(required=True)
    how.add_argument("--arm", choices=ARMS)
    how.add_argument("--like", help="an earlier read (.jsonl): its flags, its set's hash")
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="a spent or counts set: its hash recorded, not checked")
    ap.add_argument("--flag-off", action="store_true", help=f"the read without {FLAG}")
    a = ap.parse_args(argv)
    B.SET_SHA = pinned(a.set, a.dev, a.like)
    B.KEEP = tuple(dict.fromkeys((*B.KEEP, *KEEP_MORE)))
    env = like_env(a.like, a.out, a.flag_off) if a.like else arm_env(a.arm, a.out, a.flag_off)
    row = (meta_of(a.like).get("row") if a.like else None) or "served"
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
