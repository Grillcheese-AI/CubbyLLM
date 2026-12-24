"""tools/suite_lock.py -- a full test suite run takes the card's lock (order 0144; Cowork, 2026-12-24 14:55).

Tests import grilly (the VSA facade, the seats, the GIF), and grilly's Vulkan core takes the home card; some run
grilly2 in a subprocess, which no in-process switch can keep off the card. So ``python -m pytest tests`` (the suite's
root, or no path at all) takes the lock at the session's start and doesn't start while another job holds it; a
narrower run (``tests/reasoning``, one file) doesn't. ``CB_SUITE_LOCK=0`` skips it (a machine of its own).
``tests/conftest.py`` calls ``start`` and ``finish``.

Wired: STANDALONE (test infrastructure: ``tests/conftest.py`` calls it; no production code does).
"""
from __future__ import annotations

import os
import pathlib

__wiring__ = "STANDALONE"

HOLDER = "pytest full suite"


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
    if card_lock.take(HOLDER):
        return None
    return f"not starting the full suite: the card is held by {card_lock.held_by()} ({card_lock.path()})"


def finish() -> None:
    from cubbyllm import card_lock
    card_lock.release(HOLDER)
