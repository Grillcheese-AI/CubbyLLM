"""Order 0144 (Cowork, 2026-12-24 14:32): a run of the trainer takes the card's lock and doesn't start while another job
holds it. Pinned: held by another live job, ``main`` exits naming the holder and runs nothing; free, it holds the lock
for the run and releases it after, also when the run fails; ``CB_CARD_LOCK=0`` (a machine of its own) leaves the lock
alone. Each test has a lock file of its own (``tests/conftest.py``).
"""
from __future__ import annotations

import json
import os
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VALIDATION = os.path.join(ROOT, "validation")
if VALIDATION not in sys.path:
    sys.path.insert(0, VALIDATION)

import train_base as tb  # noqa: E402

from cubbyllm import card_lock  # noqa: E402


def _held_by_another():
    p = card_lock.path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"holder": "a read of Code C's", "pid": os.getpid(), "since": time.time()}), encoding="utf-8")


@pytest.fixture
def ran(monkeypatch):
    seen = []
    monkeypatch.setattr(tb, "device", lambda: "cpu")
    monkeypatch.setattr(tb, "train", lambda dev: seen.append(card_lock.held_by()))
    monkeypatch.setattr(tb, "MODE", "train")
    monkeypatch.setattr(tb, "CARD_LOCK", 1)
    return seen


def test_held_by_another_job_the_run_does_not_start(ran):
    _held_by_another()
    with pytest.raises(SystemExit, match="a read of Code C's"):
        tb.main()
    assert ran == [] and card_lock.held_by()["holder"] == "a read of Code C's"


def test_free_the_run_holds_the_lock_and_releases_it(ran):
    tb.main()
    assert ran and ran[0]["holder"].startswith("train_base train ") and ran[0]["pid"] == os.getpid()
    assert card_lock.held_by() is None


def test_a_failed_run_still_releases(ran, monkeypatch):
    monkeypatch.setattr(tb, "train", lambda dev: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        tb.main()
    assert card_lock.held_by() is None


def test_with_the_lock_off_it_is_left_alone(ran, monkeypatch):
    monkeypatch.setattr(tb, "CARD_LOCK", 0)
    _held_by_another()
    tb.main()
    assert ran and ran[0]["holder"] == "a read of Code C's"
