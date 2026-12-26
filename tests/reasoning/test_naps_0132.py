"""Order 0132 step 1: the card's lock across processes, and naps.

Pinned: a lock taken is refused to another holder and released only by its own; a lock whose process is gone is taken
over and set aside, never deleted; a nap never runs while another job holds the card; a nap starts only after the idle
time, runs its steps under the lock, and a turn stops it before its next step (the step in flight finishes, and
``stopping()`` tells it); the night runs once a day at its hour, waits while the card is held and is skipped after
``NIGHT_WAIT_S``; off, nothing starts."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime

import pytest

from cubbyllm import card_lock as C
from cubbyllm.reasoning import naps as N


@pytest.fixture
def lock(tmp_path):
    return tmp_path / "card.lock"


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


# -- the lock --------------------------------------------------------------------------------------------------------
def test_a_held_card_is_refused_and_only_its_holder_releases_it(lock):
    assert C.take("exp", lock) and C.held_by(lock)["holder"] == "exp"
    assert not C.take("nap", lock)
    assert not C.release("nap", lock) and C.held_by(lock)["holder"] == "exp"
    assert C.release("exp", lock) and C.held_by(lock) is None
    assert (lock.parent / "card.lock.released").exists()                # moved aside, not deleted
    with C.hold("exp2", lock):
        with pytest.raises(RuntimeError, match="exp2"):
            with C.hold("nap", lock):
                pass
    assert C.held_by(lock) is None


def test_a_lock_whose_process_is_gone_is_taken_over_and_set_aside(lock):
    dead = subprocess.run([sys.executable, "-c", "import os; print(os.getpid())"], capture_output=True, text=True)
    lock.write_text(json.dumps({"holder": "crashed", "pid": int(dead.stdout), "since": 0}), encoding="utf-8")
    assert C.held_by(lock) is None
    assert C.take("nap", lock) and C.held_by(lock)["pid"] == os.getpid()
    aside = list(lock.parent.glob("card.lock.stale_crashed_*"))           # its own name (Cowork, 2026-12-26)
    assert len(aside) == 1 and json.loads(aside[0].read_text())["holder"] == "crashed"


# -- naps ------------------------------------------------------------------------------------------------------------
def make(lock, steps, **kw):
    clock, done = Clock(), []

    def work():
        return [(lambda i=i: done.append(i)) for i in range(steps)]
    return N.Napper(work=work, idle=600.0, lock=lock, clock=clock, **kw), clock, done


def test_a_nap_waits_for_the_idle_time_and_runs_its_steps_under_the_lock(lock):
    nap, clock, done = make(lock, 3)
    clock.t = 599.0
    assert nap.poll() is None and done == []
    clock.t = 600.0
    held = []
    nap.work = lambda: [lambda: held.append(C.held_by(lock)["holder"]) for _ in range(2)]
    assert nap.poll() == "nap" and held == ["nap", "nap"]
    assert C.held_by(lock) is None and nap.log[-1]["ended"] == "done" and nap.log[-1]["steps"] == 2


def test_a_nap_never_runs_while_another_job_holds_the_card(lock):
    nap, clock, done = make(lock, 3)
    clock.t = 10_000.0
    with C.hold("exp_0130", lock):
        assert nap.poll() is None and done == [] and not nap.log
    assert nap.poll() == "nap" and done == [0, 1, 2]


def test_a_turn_stops_the_nap_before_its_next_step(lock):
    nap, clock, done = make(lock, 0)
    seen = []

    def step(i):
        def run():
            seen.append((i, N.stopping()))
            if i == 1:
                nap.touch()                              # a turn arrives during step 1
                seen.append(("after touch", N.stopping()))
        return run
    nap.work = lambda: [step(i) for i in range(4)]
    clock.t = 600.0
    assert nap.poll() == "nap"
    assert seen == [(0, False), (1, False), ("after touch", True)]       # step 1 finished; 2 and 3 never ran
    assert nap.log[-1] == dict(nap.log[-1], steps=2, ended="stopped by a turn")
    assert C.held_by(lock) is None and not N.stopping()


def test_a_failed_step_ends_the_nap_and_releases_the_card(lock):
    nap, clock, _ = make(lock, 0)
    nap.work = lambda: [lambda: 1 / 0, lambda: None]
    clock.t = 600.0
    assert nap.poll() == "nap" and nap.log[-1]["ended"] == "failed: ZeroDivisionError"
    assert C.held_by(lock) is None


# -- the night -------------------------------------------------------------------------------------------------------
def test_the_night_runs_once_a_day_at_its_hour_and_waits_for_the_card(lock):
    ran, now = [], [datetime(2026, 12, 11, 2, 59)]
    nap = N.Napper(night=lambda: ran.append(C.held_by(lock)["holder"]), at=(3, 0), lock=lock, clock=Clock(),
                   wall=lambda: now[0])
    assert nap.poll() is None
    now[0] = datetime(2026, 12, 11, 3, 0)
    with C.hold("exp", lock):
        assert nap.poll() is None and ran == []
    assert nap.poll() == "night" and ran == ["night"]
    assert nap.poll() is None and ran == ["night"]                       # once a day
    now[0] = datetime(2026, 12, 12, 3, 5)
    assert nap.poll() == "night" and len(ran) == 2


def test_a_night_whose_card_stays_held_is_skipped_for_the_day(lock):
    clock, ran = Clock(), []
    nap = N.Napper(night=lambda: ran.append(1), at=(3, 0), lock=lock, clock=clock,
                   wall=lambda: datetime(2026, 12, 11, 3, 30))
    with C.hold("exp", lock):
        assert nap.poll() is None
        clock.t = N.NIGHT_WAIT_S
        assert nap.poll() is None
    assert nap.log[-1]["ended"] == "skipped: the card stayed held" and nap.log[-1]["held_by"] == "exp"
    assert nap.poll() is None and ran == []


def test_off_and_the_settings(monkeypatch):
    for f in ("CB_NAPS", "CB_NAP_IDLE", "CB_NIGHT_AT"):
        monkeypatch.delenv(f, raising=False)
    assert not N.on() and N.idle_s() == 600.0 and N.night_at() is None
    monkeypatch.setenv("CB_NAP_IDLE", "2.5")
    monkeypatch.setenv("CB_NIGHT_AT", "03:30")
    assert N.idle_s() == 150.0 and N.night_at() == (3, 30)
    monkeypatch.setenv("CB_NIGHT_AT", "25:00")
    assert N.night_at() is None


# -- a decode in flight ----------------------------------------------------------------------------------------------
def test_a_decode_in_a_nap_ends_at_the_token_a_turn_arrives(lock, monkeypatch):
    from cubbyllm.ops import grilly_seats as G
    seen, nap, hooks = [], None, []

    def decode(model, rows, max_new_tokens, eos, temperature, top_k, g, hook):
        hooks.append(sorted(hook))
        for t in range(10):
            seen.append(t)
            if t == 3 and nap is not None:
                nap.touch()                              # a turn arrives at the fourth token
            if "streamer" in hook:
                hook["streamer"].put([t])
        return rows
    monkeypatch.setattr(G, "_generate", decode)
    monkeypatch.setattr(G, "fast_decode", lambda: False)
    G.generate(None, [[1]], 10, 0, g=object())
    assert seen == list(range(10)) and hooks == [[]]     # outside a nap: no streamer, the decode runs to its end
    seen.clear()
    nap = N.Napper(work=lambda: [lambda: G.generate(None, [[1]], 10, 0, g=object()), lambda: seen.append("next")],
                   idle=0.0, lock=lock)
    assert nap.poll() == "nap" and seen == [0, 1, 2, 3]
    assert nap.log[-1]["ended"] == "stopped by a turn" and nap.log[-1]["steps"] == 0
    assert C.held_by(lock) is None
