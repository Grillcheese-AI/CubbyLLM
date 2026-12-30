"""validation/bench_0171.py -- order 0171's reads: talk says nothing broken (``CB_TALK_WHOLE``, rules a and b) and
the same question in the same state gets the same reply (``CB_TALK_SEED``, rule c), as `bench_0170` reads an arm
(Cowork, 16:16: served, stage and plain, the flags on and off, ``CB_FACT_ROUTE`` off as users have it).

Every arm but ``plain`` carries 0166's ``CB_REPLY_LANG``, then this order's two flags unless ``--flag-off``:

- ``--arm served``: 0162's served arm. ``--arm stage_agree``: 0170's latest stage arm (with 0167's
  ``CB_WIKI_LOOSE_DATES``). ``--arm plain``: the served preset with this order's flags and no other ``CB_`` flag.
- ``--like <read>``: an earlier read's own flags and this order's two, the set's hash checked against that read's:
  the regression's "the latest read of each set".
- ``--flag-off``: the same without this order's flags. ``CB_FACT_ROUTE`` is never set.
- ``--fresh``: each row in a fresh conversation, the history and the mood a new session starts with
  (`cubby_serve.api_sessions`): the determinism line, read by (i) (Cowork, 16:16).
- ``--order SALT``: the same rows in another order (sorted by sha256 of the salt and the row's id), written beside
  the set as ``set.order_<SALT>.jsonl``. The checks, in order (``check_copy``): the set's hash is the pinned one; the
  copy, read back, holds the set's lines (the same rows, only reordered); only then is the copy's hash registered.

Each row keeps the loop's ``lang``, ``entities``, ``worlds_agree``, ``loose_date``, the record's ``route``, and
``talk_dropped``: every draft the guard dropped in the turn, with its reason, which `score_0171` reads.

    python validation/bench_0171.py (--arm served|stage_agree|plain | --like <read.jsonl>) --set <set.jsonl>
        --out <read.jsonl> [--dev] [--flag-off] [--fresh] [--order SALT]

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
import bench_0166 as L  # noqa: E402
import bench_0170 as Q  # noqa: E402
import bench_fr_0159 as R  # noqa: E402
import bench_loop_wrongs_0150 as B  # noqa: E402
from event_set_0162 import KEPT  # noqa: E402

__wiring__ = "STANDALONE"

SET_SHA_PINNED = "d537ac5c28ec4046ada4ab31f4da5e1b64103d0a7d38628cb29eab6f7cbc07fb"   # the acceptance set (salt 5465211bc3b9399c)
FLAGS = ("CB_TALK_WHOLE", "CB_TALK_SEED")
USERS_OFF = ("CB_FACT_ROUTE",)
KEEP_MORE = (*Q.KEEP_MORE, "talk_dropped")


def arm_env(arm: str, out: str, flag_off: bool = False) -> dict:
    """0170's arm without its flag, then this order's two unless `flag_off`; `CB_FACT_ROUTE` off."""
    env = Q.arm_env(arm, out, flag_off=True)
    for k in (*FLAGS, *USERS_OFF):
        os.environ.pop(k, None)
        env.pop(k, None)
    more = {} if flag_off else {k: "1" for k in FLAGS}
    os.environ.update(more)
    return {**env, **more}


def like_env(read: str, out: str, flag_off: bool = False) -> dict:
    """`read`'s own flags (0170's `like_env`, its flag left out), `CB_FACT_ROUTE` off, this order's two unless off."""
    flags = Q.like_env(read, out, flag_off=True)
    for k in (*FLAGS, *USERS_OFF):
        os.environ.pop(k, None)
        flags.pop(k, None)
    more = {} if flag_off else {k: "1" for k in FLAGS}
    os.environ.update(more)
    return {**flags, **more}


def pinned(path: str, dev: bool, like: str | None) -> str:
    got = hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
    want = L.meta_of(like).get("set_sha256") if like else SET_SHA_PINNED
    if dev and not like:
        return got
    if not want:
        raise SystemExit("the set's hash is not pinned yet: build the set with the salt, pin it, commit, then read")
    if got != want:
        raise SystemExit(f"the set's hash {got} is not the one pinned ({want})")
    return got


def _lines(path: str) -> list:
    return [x for x in pathlib.Path(path).read_bytes().decode("utf-8").split("\n") if x.strip()]


def reorder(path: str, salt: str) -> str:
    """The set's lines in the salted order, written beside it (``set.order_<salt>.jsonl``)."""
    key = lambda x: hashlib.sha256(f"{salt}|{json.loads(x)['id']}".encode("utf-8")).hexdigest()
    out = pathlib.Path(path).with_name(f"set.order_{salt}.jsonl")
    out.write_bytes(("\n".join(sorted(_lines(path), key=key)) + "\n").encode("utf-8"))
    return str(out)


def check_copy(set_path: str, copy: str, pinned_sha: str | None) -> str:
    """The order of checks (Cowork, 17:22): the set's hash is the pinned one; then the copy, read back from disk,
    holds the set's lines, the same rows only reordered; only then is the copy's hash returned (to register)."""
    if pinned_sha and hashlib.sha256(pathlib.Path(set_path).read_bytes()).hexdigest() != pinned_sha:
        raise SystemExit("the set's hash is not the pinned one")
    a, b = _lines(set_path), _lines(copy)
    if sorted(a) != sorted(b) or len(set(a)) != len(a):
        raise SystemExit("the reordered copy does not hold the set's lines")
    return hashlib.sha256(pathlib.Path(copy).read_bytes()).hexdigest()


class Fresh:
    """Before each row: the chat's conversation and mood as a new session starts them (`api_sessions`)."""

    def __init__(self, then=None):
        self.then = then

    def __call__(self, r, brain):
        from cubby_serve import api_sessions as A
        chat = brain.chat
        for k, v in A.fresh().items():
            setattr(chat, k, v)
        if hasattr(chat, "chem"):
            for k, v in A.new_mood(chat).items():
                setattr(chat, k, v)
            chat.state = chat._hormones()
        return self.then(r, brain) if self.then is not None else None


def keep_drops() -> None:
    """Each turn's record gains ``talk_dropped``: the drafts the guard dropped in it (none when it drew none)."""
    from cubby_serve import post
    turn = post._board_turn

    def wrapped(args, brain, text, opts):
        chat = getattr(brain, "chat", None)
        if chat is not None:
            chat.talk_dropped = []
        rec = turn(args, brain, text, opts)
        if chat is not None and isinstance(rec, dict):
            rec["talk_dropped"] = list(getattr(chat, "talk_dropped", None) or [])
        return rec
    post._board_turn = wrapped


def holder(a) -> str:
    how = f"like {pathlib.Path(a.like).stem}" if a.like else a.arm
    where = "/".join(pathlib.Path(a.set).parts[-3:-1])
    extra = (" fresh" if a.fresh else "") + (f" order {a.order}" if a.order else "")
    return f"code-a: 0171 ({how}, {where}, flags {'off' if a.flag_off else 'on'}{extra})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    how = ap.add_mutually_exclusive_group(required=True)
    how.add_argument("--arm", choices=Q.ARMS)
    how.add_argument("--like", help="an earlier read (.jsonl): its flags, its set's hash")
    ap.add_argument("--set", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dev", action="store_true", help="a counts or spent set: its hash recorded, not checked")
    ap.add_argument("--flag-off", action="store_true", help="the read without this order's flags")
    ap.add_argument("--fresh", action="store_true", help="each row in a fresh conversation (the determinism line)")
    ap.add_argument("--order", help="a salt: the rows in another order")
    a = ap.parse_args(argv)
    B.SET_SHA = pinned(a.set, a.dev, a.like)
    B.KEEP = tuple(dict.fromkeys((*B.KEEP, *KEEP_MORE)))
    env = like_env(a.like, a.out, a.flag_off) if a.like else arm_env(a.arm, a.out, a.flag_off)
    row = (L.meta_of(a.like).get("row") if a.like else None) or "served"
    R.record_time_reads()
    keep_drops()
    path = reorder(a.set, a.order) if a.order else a.set
    pinned_sha = B.SET_SHA
    if a.order:                                          # the set's hash, then the copy's lines, then its own hash
        B.SET_SHA = check_copy(a.set, path, pinned_sha)
    blocks = any(r.get("block") for r in B.check_set(path))
    first = P.FirstAsk() if blocks else None
    before = Fresh(first) if a.fresh else first
    meta = {"flags_0171": list(FLAGS), "flag_on": not a.flag_off, "like": a.like and pathlib.Path(a.like).name,
            "arm": a.arm, "env": env, "fresh": a.fresh, "order_salt": a.order,
            "set_sha256_pinned": pinned_sha, "read_sha256": hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()}
    if blocks:
        meta["first_ask"] = {"undo": "reset_0162.Mark", "kept": KEPT}
    B.run(path, a.out, row, before_row=before, meta_extra=meta, holder=holder(a))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
