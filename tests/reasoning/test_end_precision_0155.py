"""Order 0155's ruling 4 (Cowork, 2026-12-25 05:12): an end is read at its own precision, and it has ended when it is
not after today. A year in its own year, a month in its own month, a day on that day; the source's year-only ends
written as 1 January (or with any digits below the year) are read as the year."""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import statement_time as st


@pytest.fixture
def christmas(monkeypatch):
    monkeypatch.setattr(st, "today", lambda: "2026-12-25")


def ended_at(t: str, precision: int) -> bool:
    q = {"P582": [{"snaktype": "value", "datavalue": {"value": {"time": t, "precision": precision}}}]}
    statement = {"rank": "normal", "qualifiers": q}
    return st.ended(st.read(statement, {"end": ("-" if t.startswith("-") else "") + t[1:11]}, None))


def test_a_year_has_ended_in_its_own_year(christmas):
    assert st.ended({"end": "2026-00-00"}) and not st.ended({"end": "2027-00-00"})
    assert ended_at("+2026-00-00T00:00:00Z", 9) and not ended_at("+2027-00-00T00:00:00Z", 9)


def test_a_month_has_ended_in_its_own_month(christmas):
    assert st.ended({"end": "2026-12-00"}) and st.ended({"end": "2026-05-00"}) and not st.ended({"end": "2027-01-00"})
    assert ended_at("+2026-12-00T00:00:00Z", 10) and not ended_at("+2027-01-00T00:00:00Z", 10)


def test_a_day_has_ended_on_that_day(christmas):
    assert st.ended({"end": "2026-12-25"}) and not st.ended({"end": "2026-12-26"})
    assert ended_at("+2026-12-25T00:00:00Z", 11) and not ended_at("+2026-12-26T00:00:00Z", 11)


def test_the_source_writing_a_year_as_a_day_is_read_as_the_year(christmas):
    assert ended_at("+2026-01-01T00:00:00Z", 9)                          # the 1 January form
    assert ended_at("+2026-12-30T00:00:00Z", 9)                          # read by its digits: not yet; as a year: ended
    assert not ended_at("+2027-01-01T00:00:00Z", 9)
    assert ended_at("+2026-12-30T00:00:00Z", 10) and not ended_at("+2026-12-30T00:00:00Z", 11)


def test_the_items_own_end_at_its_precision(christmas):
    claims = {"P576": [{"rank": "normal", "mainsnak": {"snaktype": "value", "datavalue": {
        "type": "time", "value": {"time": "+2026-12-30T00:00:00Z", "precision": 9}}}}]}
    assert st.item_end(claims) == "2026-00-00"
    lang = st.read({"rank": "normal"}, {}, st.item_end(claims))
    assert lang["ended_with"] == "item" and st.ended(lang)


def test_unknown_and_bce_and_none(christmas):
    assert st.ended({"end": "?"}) and st.ended({"end": "-0044-03-15"}) and not st.ended({}) and not st.ended({"end": ""})
    assert st.read({"rank": "normal"}, {"end": "-0044-03-15"}, None)["end"] == "-0044-03-15"
