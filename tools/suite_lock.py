"""tools/suite_lock.py -- a full test suite run takes the card's lock (order 0144; Cowork, 2026-12-24 14:55).

Tests import grilly (the VSA facade, the seats, the GIF), and grilly's Vulkan core takes the home card; some run
grilly2 in a subprocess, which no in-process switch can keep off the card. So ``python -m pytest tests`` (the suite's
root, or no path at all) takes the lock at the session's start and doesn't start while another job holds it; a
narrower run (``tests/reasoning``, one file) doesn't. ``CB_SUITE_LOCK=0`` skips it (a machine of its own).
``tests/conftest.py`` calls ``start`` and ``finish``. ``finish`` releases the file ``start`` took, whatever the lock's path
resolves to at the session's end (Code C's two suites on 2026-12-31 left theirs behind), and says so when it can't.

Wired: STANDALONE (test infrastructure: ``tests/conftest.py`` calls it; no production code does).
"""
from __future__ import annotations

import os
import pathlib
import sys

__wiring__ = "STANDALONE"

HOLDER = "pytest full suite"
_TAKEN: list = []                                       # the lock file this run took


def wants(args: list[str], tests_root: pathlib.Path, invocation_dir: pathlib.Path) -> bool:
    """A full run: the suite's root named (or no path), and the lock not switched off."""
    if os.environ.get("CB_SUITE_LOCK") == "0":
        return False
    paths = [a.split("::")[0] for a in args if not a.startswith("-")]
    if not paths:
        return True
    root = tests_root.resolve()
    return any((invocation_dir / p).resolve() in (root, root.parent) for p in paths)


def start(args, tests_root, invocation_dir) -> str | None:
    """Take the lock for a full run: None when taken or not wanted, else the reason not to start."""
    if not wants(list(args), pathlib.Path(tests_root), pathlib.Path(invocation_dir)):
        return None
    from cubbyllm import card_lock
    p = card_lock.path()
    if card_lock.take(HOLDER, where=p):
        _TAKEN.append(p)                                # a stack: a test's own start and finish leave the session's
        return None
    return f"not starting the full suite: the card is held by {card_lock.held_by()} ({card_lock.path()})"


def last_taken():
    """The lock file the last `start` took, or None: the session keeps it and hands it back to `finish`."""
    return _TAKEN[-1] if _TAKEN else None


def finish(path=None) -> None:
    """Release `path`, the file the caller's own `start` took (the session's); with none, the last one taken."""
    from cubbyllm import card_lock
    if path is not None and path in _TAKEN:
        _TAKEN.remove(path)
    p = path if path is not None else _TAKEN.pop() if _TAKEN else card_lock.path()
    if not card_lock.release(HOLDER, where=p):
        print(f"suite_lock: the card's lock at {p} was not released (held by {card_lock.held_by(p)})", file=sys.stderr)
