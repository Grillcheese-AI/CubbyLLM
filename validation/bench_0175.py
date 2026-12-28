"""validation/bench_0175.py -- order 0175's acceptance reads: `bench_0171`'s read (``--like`` an earlier read's own
flags, or an arm), with this order's three on top: ``CB_CACHE_KEYED=1`` (item 1), and the read on a pinned snapshot,
``CB_CACHE_PIN=<manifest>``, with its own scratch ``CB_CACHE_SCRATCH=_<out stem>.scratch/`` beside it, untracked
(item 3). ``--cache-off``: the read without them (the like-for-like control).

`bench_0171`'s own two flags (``CB_TALK_WHOLE``, ``CB_TALK_SEED``) follow its ``--flag-off``, as the earlier read had
them. The scratch folder is the read's own and is not committed (it holds what the read fetched); the manifest's hash
and what the read opened off it go in the read's meta (``cache_pin``, ``cache_pin_end``).

    <brain python> validation/bench_0175.py --pin cache_pins/<manifest> --like <read.jsonl> [--flag-off] --set <set> \
        --out <jsonl>          (the manifest under the data root; the read's meta then names no local path)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]
import bench_0171 as S  # noqa: E402

__wiring__ = "STANDALONE"

FLAGS = ("CB_CACHE_KEYED", "CB_CACHE_PIN", "CB_CACHE_SCRATCH")


def with_cache(env_of, pin: str | None, scratch: str):
    """`env_of` (bench_0171's like_env or arm_env), then this order's three, unless `pin` is None (``--cache-off``)."""
    def env(*a, **kw) -> dict:
        got = env_of(*a, **kw)
        for k in FLAGS:
            os.environ.pop(k, None)
            got.pop(k, None)
        more = {} if pin is None else {"CB_CACHE_KEYED": "1", "CB_CACHE_PIN": pin, "CB_CACHE_SCRATCH": scratch}
        os.environ.update(more)
        return {**got, **more}
    return env


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(add_help=False)
    pin = ap.add_mutually_exclusive_group(required=True)
    pin.add_argument("--pin", help="the snapshot's manifest (validation/cache_manifest_0175.py)")
    pin.add_argument("--cache-off", action="store_true", help="the read without this order's three flags")
    ap.add_argument("--out", required=True)
    a, rest = ap.parse_known_args(argv)
    if a.pin:                                            # under the data root unless absolute (cache_pin.current)
        from cubbyllm.local_paths import data_dir
        if not (pathlib.Path(a.pin) if pathlib.Path(a.pin).is_absolute() else data_dir(a.pin)).is_file():
            raise SystemExit(f"{a.pin}: no manifest")
    scratch = str(pathlib.Path(a.out).with_name("_" + pathlib.Path(a.out).stem + ".scratch"))   # untracked (_)
    fresh = not os.path.exists(a.out)                    # a resumed read keeps its scratch; a new one starts empty
    if a.pin and fresh and pathlib.Path(scratch).is_dir() and any(pathlib.Path(scratch).iterdir()):
        raise SystemExit(f"{pathlib.Path(scratch).name}: not empty, and {pathlib.Path(a.out).name} not begun: "
                         "a read's scratch is its own (pick a new --out)")
    S.like_env = with_cache(S.like_env, a.pin, scratch)
    S.arm_env = with_cache(S.arm_env, a.pin, scratch)
    return S.main([*rest, "--out", a.out])


if __name__ == "__main__":
    raise SystemExit(main())
