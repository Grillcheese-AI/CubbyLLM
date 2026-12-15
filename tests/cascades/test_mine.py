"""Order 0134, step 1: links learned from the events before 2024 find the planted cascade and nothing else, and the
learned links are scored on 2024 and 2025 as the record scores any link."""
import datetime as dt

import pytest

from cascade_synth import world
from cubbyllm.cascades import mine, record
from cubbyllm.cascades.event import day_of
from cubbyllm.cascades.frame import Frame
from cubbyllm.cascades.store import EventStore

UTC = dt.timezone.utc
CUT = dt.datetime(2024, 1, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    s = EventStore(tmp_path_factory.mktemp("mine") / "events.sqlite")
    s.add(world())
    return s


@pytest.fixture(scope="module")
def links(store):
    return mine.learn(store, CUT)


def test_the_planted_cascade_is_learned_and_nothing_else(links):
    pairs = {(l.a.kinds, l.b.kinds) for l in links}
    assert pairs == {(("cameo:14",), ("cameo:17",))}
    l = links[0]
    assert l.origin == "learned" and l.a.place == "XX" and l.rel.same_place == "country"
    assert 0.45 < l.p < 0.75 and l.base < 0.1 and l.episodes >= mine.MIN_EPISODES
    assert l.lags[1] <= 3 and l.dists[1] < 50                  # learned on 1-3 days and ~10-30 km
    assert l.direction == "harm" and not l.acts                # acting is the record's to grant


def test_mining_reads_nothing_reported_after_the_cutoff(tmp_path, links):
    """Events reported after the cutoff (some of them about days before it) change nothing that is learned."""
    early = [e for e in world() if e.reported_at() < CUT]
    s = EventStore(tmp_path / "early.sqlite")
    s.add(early)
    assert [l.to_dict() for l in mine.learn(s, CUT)] == [l.to_dict() for l in links]


def test_learned_links_pass_on_the_held_out_years(store, links):
    frame = Frame(store.rows(dt.datetime(2026, 2, 1, tzinfo=UTC), mine.MIN_SOURCES))
    span = record.months("2024-01", "2025-12")
    recs = {l.id: record.score(frame, l, span, day_of(dt.date(2025, 12, 31))) for l in links}
    assert all(r["acts"] for r in recs.values())
    assert record.pooled(links, recs)["verdict"] == "pass"
