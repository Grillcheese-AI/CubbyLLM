"""validation/bench_0173.py -- order 0173's reads: `bench_0175`'s pinned read (`bench_0171`'s ``--like`` an earlier read's
own flags, or an arm, on the snapshot ``--pin``), with the fix on top: ``CB_FACT_ROUTE=1`` and ``CB_TALK_ROUTE=1``
(Cowork, 2026-12-28 09:39: every fix-on read carries both; the boot refuses this order's alone). ``--fix-off``: the
same read without them, the like-for-like control at the same commit on the same snapshot.

`bench_0171`'s two flags follow its ``--flag-off``, as the earlier read had them; `bench_0175`'s cache flags follow
its ``--pin`` / ``--cache-off``. The read's meta lists every flag set (``env``) and the snapshot (``cache_pin``).

    <brain python> validation/bench_0173.py [--fix-off] --pin cache_pins/<manifest> --like <read.jsonl> --set <set> \
        --out <jsonl> [--dev]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import os
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0171 as S  # noqa: E402
import bench_0175 as C  # noqa: E402

__wiring__ = "STANDALONE"

FLAGS = ("CB_FACT_ROUTE", "CB_TALK_ROUTE")


def with_fix(env_of, on: bool):
    """`env_of` (bench_0171's like_env or arm_env, which leave CB_FACT_ROUTE off), then the fix's two unless off."""
    def env(*a, **kw) -> dict:
        got = env_of(*a, **kw)
        for k in FLAGS:
            os.environ.pop(k, None)
            got.pop(k, None)
        more = {k: "1" for k in FLAGS} if on else {}
        os.environ.update(more)
        return {**got, **more}
    return env


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    on = "--fix-off" not in argv
    argv = [x for x in argv if x != "--fix-off"]
    S.like_env = with_fix(S.like_env, on)
    S.arm_env = with_fix(S.arm_env, on)
    held = S.holder
    S.holder = lambda a: held(a).replace("0171 (", f"0173 (fix {'on' if on else 'off'}, ", 1)
    return C.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
