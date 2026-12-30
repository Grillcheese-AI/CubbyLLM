"""Order 0147 (b), c018, under order 0152's flag (``CB_STATEMENT_TIME=1``): a value whose source gave only an end has
ended, so it drops out of the hop's tie-break with the other ended values instead of leaving the set unordered.

Pinned: off, ``_latest_dated`` is what it was (Koror's end alone still orders nothing); on, the end-only value drops
out and the value still standing is the one; a value with no point, no start and no end still leaves the set
unordered; an end later than today has not come, so it is no end; the tie-break's other rules hold on as off.
"""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import statement_time
from cubbyllm.reasoning.pipeline import _latest_dated
from cubbyllm.reasoning.planner import Triple

NG, KO = "Ngerulmud is the capital of Palau", "Koror is the capital of Palau"
CANDS = [(NG, Triple("Ngerulmud", "capital", "Palau")), (KO, Triple("Koror", "capital", "Palau"))]
C018 = {NG: {"start": "2006-10-07"}, KO: {"end": "2006-10-06"}}       # the source's dates, as the repro recorded them


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("CB_STATEMENT_TIME", "1")
    monkeypatch.setattr(statement_time, "today", lambda: "2026-12-24")


def test_off_an_end_alone_orders_nothing_as_before(monkeypatch):
    monkeypatch.delenv("CB_STATEMENT_TIME", raising=False)
    assert _latest_dated(CANDS, C018) is None


def test_on_an_end_alone_is_an_ended_value_and_the_standing_one_is_picked(on):
    assert _latest_dated(CANDS, C018)[1].obj == "Ngerulmud"
    assert _latest_dated(CANDS[::-1], C018)[1].obj == "Ngerulmud"


def test_on_a_value_with_no_date_at_all_still_leaves_the_set_unordered(on):
    assert _latest_dated(CANDS, {NG: {"start": "2006-10-07"}, KO: {}}) is None
    assert _latest_dated(CANDS, {NG: {"start": "2006-10-07"}}) is None


def test_on_an_end_later_than_today_has_not_come(on):
    assert _latest_dated(CANDS, {NG: {"start": "2006-10-07"}, KO: {"end": "2031-01-01"}}) is None    # no start: undated
    later = {NG: {"start": "2006-10-07"}, KO: {"start": "2010-01-01", "end": "2031-01-01"}}
    assert _latest_dated(CANDS, later)[1].obj == "Koror"                  # standing, and the later start


def test_on_every_value_ended_orders_nothing_and_a_bce_end_has_come(on):
    assert _latest_dated(CANDS, {NG: {"end": "2020-01-01"}, KO: {"end": "2006-10-06"}}) is None
    assert statement_time.ended({"end": "-0044-03-15"}) and not statement_time.ended({}) and not statement_time.ended({"end": ""})


def test_on_the_other_rules_hold():
    """The off tests of the tie-break, run again with the flag on."""
    import test_ask as T
    mp = pytest.MonkeyPatch()
    try:
        mp.setenv("CB_STATEMENT_TIME", "1")
        T.test_the_latest_dated_value_wins_and_an_undated_set_still_refuses()
        T.test_a_start_with_no_end_still_orders_and_a_single_candidate_does_not()
        T.test_a_value_that_ended_never_beats_one_still_standing()
    finally:
        mp.undo()
