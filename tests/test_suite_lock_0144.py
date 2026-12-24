"""Order 0144 (Cowork, 2026-12-24 14:55): a full suite run takes the card's lock; a narrower run doesn't
(``tools/suite_lock.py``). Each test has a lock file of its own (``tests/conftest.py``)."""
from __future__ import annotations

import json
import os
import pathlib
import time

import suite_lock

from cubbyllm import card_lock

ROOT = pathlib.Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"


def test_the_full_suite_wants_the_lock_and_a_narrower_run_does_not(monkeypatch):
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    assert suite_lock.wants(["tests"], TESTS, ROOT)
    assert suite_lock.wants([], TESTS, ROOT)
    assert suite_lock.wants(["-q", str(TESTS)], TESTS, ROOT)
    assert suite_lock.wants(["."], TESTS, TESTS)
    assert not suite_lock.wants(["tests/reasoning"], TESTS, ROOT)
    assert not suite_lock.wants(["tests/test_guards.py::test_x"], TESTS, ROOT)
    monkeypatch.setenv("CB_SUITE_LOCK", "0")
    assert not suite_lock.wants(["tests"], TESTS, ROOT)


def test_held_by_another_job_the_full_suite_does_not_start(monkeypatch):
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    p = card_lock.path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"holder": "a read of Code C's", "pid": os.getpid(), "since": time.time()}), encoding="utf-8")
    why = suite_lock.start(["tests"], TESTS, ROOT)
    assert why and "a read of Code C's" in why
    assert suite_lock.start(["tests/reasoning"], TESTS, ROOT) is None      # a narrower run is not stopped


def test_free_it_takes_the_lock_and_finish_releases_it(monkeypatch):
    monkeypatch.delenv("CB_SUITE_LOCK", raising=False)
    assert suite_lock.start(["tests"], TESTS, ROOT) is None
    assert card_lock.held_by()["holder"] == suite_lock.HOLDER
    suite_lock.finish()
    assert card_lock.held_by() is None
