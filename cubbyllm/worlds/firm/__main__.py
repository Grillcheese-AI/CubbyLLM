"""Order 0139's command: ``python -m cubbyllm.worlds.firm --root <folder> --nightly`` (the overnight read), or
``--ask "<question>"`` against a world already read.

The store defaults to ``$CUBBY_WORLDS/firm/<name>.sqlite``, ``<name>`` being ``--name`` or the folder's own name. It
must lie outside the firm's folder. The log (JSON lines) goes to ``<store>.log.jsonl`` and to the screen.
``--threads`` (default 6) caps the native thread pools, as the shared machine's rule asks.

Wired: WIRED (the command line).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

__wiring__ = "WIRED"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m cubbyllm.worlds.firm")
    ap.add_argument("--root", help="the firm's folder (read-only)")
    ap.add_argument("--name", help="the firm's name (the world is firm:<name>); default: the folder's name")
    ap.add_argument("--store", help="the world's .sqlite file; default $CUBBY_WORLDS/firm/<name>.sqlite")
    ap.add_argument("--nightly", action="store_true", help="read the folder: new and changed files, retire the rest")
    ap.add_argument("--ask", help="answer one question from the world")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args(argv)
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(k, str(a.threads))
    name = a.name or (Path(a.root).resolve().name if a.root else None)
    store = a.store
    if not store:
        from cubbyllm.local_paths import value
        base = value("CUBBY_WORLDS")
        if not base or not name:
            ap.error("give --store, or set CUBBY_WORLDS and --root/--name")
        store = str(Path(base) / "firm" / f"{name}.sqlite")
    if a.nightly:
        if not a.root:
            ap.error("--nightly needs --root")
        from .nightly import inside, run
        if inside(a.root, store):                 # refused before anything is written: the folder is read-only
            ap.error("the store (and its log) must lie outside the firm's folder")
        Path(store).parent.mkdir(parents=True, exist_ok=True)
        with open(store + ".log.jsonl", "a", encoding="utf-8") as fh:
            def log(line: str) -> None:
                print(line, flush=True)
                fh.write(line + "\n")
            run(a.root, store, log)
    if a.ask:
        if not Path(store).is_file():
            ap.error(f"no world at {store}: run --nightly first")
        from .answer import answer
        from .index import FirmIndex
        print(json.dumps(answer(FirmIndex(store), a.ask, a.lang), ensure_ascii=False, indent=1))
    if not (a.nightly or a.ask):
        ap.error("nothing to do: give --nightly or --ask")
    return 0


if __name__ == "__main__":
    sys.exit(main())
