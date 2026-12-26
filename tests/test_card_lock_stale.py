"""tests/test_card_lock_stale.py -- a stale lock is set aside under its own name, never over an earlier one.

Cowork, 2026-12-26 13:04: at 12:50 a stale lock was moved onto a plain ``card.lock.stale``, where an older one would
have been overwritten. ``take`` now names it ``card.lock.stale_<session>_<order>_<date>``.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time

from cubbyllm import card_lock as C

__wiring__ = "TEST"


def _dead_pid() -> int:
    return int(subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"],
                              capture_output=True, text=True).stdout)


def _stale(lock, holder, since):
    lock.write_text(json.dumps({"holder": holder, "pid": _dead_pid(), "since": since}), encoding="utf-8")


def test_the_name_comes_from_the_holder_its_order_and_its_day(tmp_path):
    lock = tmp_path / "card.lock"
    since = time.mktime((2026, 12, 26, 12, 0, 0, 0, 0, -1))
    _stale(lock, "code-c: 0150 loop wrongs (served)", since)
    assert C.stale_name(lock).name == "card.lock.stale_code-c_0150_2026-12-26"
    _stale(lock, "pytest full suite", since)
    assert C.stale_name(lock).name == "card.lock.stale_pytest full suite_2026-12-26".replace(" ", "-")
    lock.write_text("not json", encoding="utf-8")
    assert C.stale_name(lock).name.startswith("card.lock.stale_unknown_")


def test_two_stale_locks_of_one_holder_and_day_are_both_kept(tmp_path):
    lock = tmp_path / "card.lock"
    since = time.mktime((2026, 12, 26, 9, 0, 0, 0, 0, -1))
    (tmp_path / "card.lock.stale").write_text("an older plain one", encoding="utf-8")
    for n in range(2):
        _stale(lock, f"code-a: 0084 bench 3 run {n}", since)
        assert C.take("nap", lock)
        C.release("nap", lock)
    kept = sorted(p.name for p in tmp_path.glob("card.lock.stale*"))
    assert kept == ["card.lock.stale", "card.lock.stale_code-a_0084_2026-12-26", "card.lock.stale_code-a_0084_2026-12-26_2"]
    assert (tmp_path / "card.lock.stale").read_text(encoding="utf-8") == "an older plain one"
    assert json.loads((tmp_path / "card.lock.stale_code-a_0084_2026-12-26_2").read_text())["holder"].endswith("run 1")
