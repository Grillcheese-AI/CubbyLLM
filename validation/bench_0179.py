"""validation/bench_0179.py -- order 0179's regression reads: `bench_0177`'s pinned read (0173's two flags and 0177's on,
``--like`` an earlier read's own flags, on the snapshot ``--pin``) with this order's flag on top, ``CB_GROUND_WHOLE=1``
(a name or a number held only as a whole word of the facts, `ask_words.grounded_prose`). ``--whole-off``: the
control, the same read with this flag off (= `bench_0177`'s read at this commit). ``--fix-off``: all of them off
(0177's own control).

    <brain python> validation/bench_0179.py [--whole-off | --fix-off] --pin cache_pins/<manifest> --like <read.jsonl> \
        --set <set> --out <jsonl> [--dev | --set-sha <sha256>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0171 as S  # noqa: E402
import bench_0173 as T  # noqa: E402
import bench_0177 as E  # noqa: E402

__wiring__ = "STANDALONE"

FLAG = "CB_GROUND_WHOLE"


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    whole_on = "--whole-off" not in argv and "--fix-off" not in argv
    argv = [a for a in argv if a != "--whole-off"]
    if whole_on:
        T.FLAGS = tuple(dict.fromkeys((*T.FLAGS, FLAG)))  # with 0177's: `with_fix` sets them all on
    named = S.holder
    S.holder = lambda a: named(a).replace("0171 (", f"0171 (0179 {'on' if whole_on else 'off'}, ", 1)
    return E.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
