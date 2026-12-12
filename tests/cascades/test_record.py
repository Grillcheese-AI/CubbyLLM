"""Order 0134, step 1: a link's record on 2024 and 2025 -- a planted cascade passes the gate, a kind that follows
nothing does not, and no month's forecast reads anything reported after the month began."""
import datetime as dt

import pytest

from cascade_synth import world
from cubbyllm.cascades import record
from cubbyllm.cascades.event import day_of
from cubbyllm.cascades.frame import Frame
from cubbyllm.cascades.link import Link, Pattern, Relation
from cubbyllm.cascades.store import EventStore

UTC = dt.timezone.utc
END = dt.datetime(2026, 2, 1, tzinfo=UTC)
LAST_DAY = day_of(dt.date(2025, 12, 31))
PLANTED = Link("planted", "learned", Pattern(("cameo:14",)), Pattern(("cameo:17",)), Relation(same_place="country"),
               lag=7, km=50.0)
NULL = Link("null", "learned", Pattern(("cameo:14",)), Pattern(("cameo:04",)), Relation(same_place="country"),
            lag=7, km=50.0)


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    s = EventStore(tmp_path_factory.mktemp("cascades") / "events.sqlite")
    s.add(world())
    return s


@pytest.fixture(scope="module")
def frame(store):
    return Frame(store.rows(END))


@pytest.fixture(scope="module")
def span():
    return record.months("2024-01", "2025-12")


def test_planted_cascade_passes_the_gate(frame, span):
    r = record.score(frame, PLANTED, span, LAST_DAY)
    assert r["n"] >= record.GATE_FIRINGS
    assert r["skill"] >= 0.3 and r["acts"]
    assert 0.45 < r["hits"] / r["n"] < 0.75                       # P_FOLLOW = 0.6, plus a little chance


def test_kind_that_follows_nothing_does_not_act(frame, span):
    r = record.score(frame, NULL, span, LAST_DAY)
    assert r["n"] >= record.GATE_FIRINGS
    assert not r["acts"]
    assert r["skill"] is None or r["skill"] < record.GATE_SKILL      # None: no firing was followed by B


def test_skill_is_undefined_without_a_followed_firing():
    s = record.summary([("2024-01", 1e-6, 1e-4, 0)] * 30)
    assert s["skill"] is None and not s["acts"]
    s = record.summary([("2024-01", 0.6, 0.1, 1)] * 18 + [("2024-01", 0.6, 0.1, 0)] * 12)
    assert s["skill"] > 0.05 and s["acts"]
    assert not record.summary([("2024-01", 0.1, 0.6, 0)] * 30 + [("2024-01", 0.1, 0.6, 1)])["acts"]


def test_no_month_looks_ahead(store, frame, span):
    """A month's forecasts from the whole store equal those from the store cut at the month's first instant."""
    for m in (span[0], span[7], span[-1]):
        cut = Frame(store.rows(dt.datetime.fromtimestamp(m.t0, UTC)))
        firing = [frame.h[i] for i in frame.of(PLANTED.a) if m.t0 <= frame.h[i].reported < m.t1]
        assert firing
        assert all(a.reported >= m.t0 for a in firing) and all(x.reported < m.t0 for x in cut.h)
        for a in firing[:5]:
            for link in (PLANTED, NULL):
                assert record.forecast(frame, link, a, m) == record.forecast(cut, link, a, m)


def test_late_reports_are_not_seen_early(store, span):
    """An event that happened before a month but was reported after it began is absent from the month's view."""
    m = span[3]
    t0 = dt.datetime.fromtimestamp(m.t0, UTC)
    late = [e for e in store.events(END) if e.when.day() < m.d0 and e.reported_at() >= t0]
    assert late                                                   # the synthetic world reports 5% of protests 40 days late
    seen = {x.id for x in Frame(store.rows(t0)).h}
    assert not seen & {e.id for e in late}


def test_pooled_verdicts(frame, span):
    recs = {l.id: record.score(frame, l, span, LAST_DAY) for l in (PLANTED, NULL)}
    out = record.pooled([PLANTED, NULL], recs)
    assert set(out["per_b_kind"]) == {"cameo:17", "cameo:04"}
    assert "cameo:17" in out["b_kinds_passing"] and "cameo:04" not in out["b_kinds_passing"]
    assert record.pooled([NULL], {"null": recs["null"]})["verdict"].startswith(("kill", "neither", "void"))
    assert record.verdict({"n": 0}).startswith("void")


def test_control_windows_end_before_a():
    for lag in (1, 7, 30):
        assert all(s > lag for s in record.control_shifts(lag))
