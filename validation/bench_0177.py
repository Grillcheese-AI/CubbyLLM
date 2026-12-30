"""validation/bench_0177.py -- order 0177's reads: `bench_0173`'s pinned read (0173's two flags on, ``--like`` an
earlier read's own flags or an arm, on the snapshot ``--pin``) with this order's flag on top, ``CB_TALK_NO_ECHO=1``
(Cowork, 2026-12-28 13:05: it needs ``CB_TALK_ROUTE=1``, which needs ``CB_FACT_ROUTE=1``). ``--fix-off``: the same
read without the three, the like-for-like control at the same commit on the same snapshot.

Each turn's record gains ``talk_echo``: the drafts the guard dropped as the turn said back, the redraws and their
time (`cubbyllm.speech.talk_echo`; none on a turn that drew no drafts).

    <brain python> validation/bench_0177.py [--fix-off] --pin cache_pins/<manifest> --like <read.jsonl> --set <set> \
        --out <jsonl> --set-sha <sha256>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0171 as S  # noqa: E402
import bench_0173 as T  # noqa: E402

__wiring__ = "STANDALONE"

FLAG = "CB_TALK_NO_ECHO"


def keep_echo() -> None:
    """Each turn's record gains ``talk_echo`` (None when the turn drew no drafts: the notes are cleared before it)."""
    from cubby_serve import post
    turn = post._board_turn

    def wrapped(args, brain, text, opts):
        chat = getattr(brain, "chat", None)
        if chat is not None:
            chat.talk_echo = None
        rec = turn(args, brain, text, opts)
        if chat is not None and isinstance(rec, dict):
            rec["talk_echo"] = getattr(chat, "talk_echo", None)
        return rec
    post._board_turn = wrapped


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    on = "--fix-off" not in argv
    T.FLAGS = tuple(dict.fromkeys((*T.FLAGS, FLAG)))     # 0173's `with_fix` sets them all on, or clears them all
    S.KEEP_MORE = tuple(dict.fromkeys((*S.KEEP_MORE, "talk_echo")))
    keep_echo()
    named = S.holder
    S.holder = lambda a: named(a).replace("0171 (", f"0171 (0177 {'on' if on else 'off'}, ", 1)
    return T.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
