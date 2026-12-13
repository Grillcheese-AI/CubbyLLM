"""Order 0134, step 1: the columnar frame at GDELT's scale reads as the small one does -- the merge in SQL equals the
merge in Python, and thinning a month's history never looks ahead (cubbyllm/cascades/frame.py, record.thin)."""
from __future__ import annotations

import dataclasses
import datetime as dt

import numpy as np
import pytest

from cascade_synth import world
from cubbyllm.cascades import record
from cubbyllm.cascades.event import Event
from cubbyllm.cascades.frame import Frame
from cubbyllm.cascades.store import EventStore
from test_record import NULL, PLANTED

UTC = dt.timezone.utc
END = dt.datetime(2026, 2, 1, tzinfo=UTC)


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    """The synthetic world, and every tenth event again under another id, reported a day later by another host (one
    happening: the earliest report's id stays, the hosts join)."""
    evs = world()
    again = [Event.from_dict({**e.to_dict(), "id": e.id + "b", "sources": ("z.example",),
                              "reported": (e.reported_at() + dt.timedelta(days=1)).isoformat()}) for e in evs[::10]]
    s = EventStore(tmp_path_factory.mktemp("frame") / "events.sqlite")
    s.add(evs + again)
    return s


def test_the_merge_in_sql_equals_the_merge_in_python(store):
    py, sql = Frame(store.rows(END)), Frame.from_store(store, END)
    assert len(py) == len(sql) == store.count() - len(world()[::10])
    for col in ("uid", "day", "reported", "lat", "lon", "n_sources"):
        assert np.array_equal(getattr(py, col), getattr(sql, col)), col
    assert [dataclasses.astuple(h) for h in py.h] == [dataclasses.astuple(h) for h in sql.h]
    assert any(h.hosts == {"h0.example", "z.example"} for h in sql.h)


def test_a_capped_month_never_looks_ahead(store, monkeypatch):
    monkeypatch.setattr(record, "HISTORY", 25)
    monkeypatch.setattr(record, "FIRINGS", 2)
    frame, span = Frame.from_store(store, END), record.months("2024-01", "2025-12")
    for m in (span[0], span[11], span[-1]):
        cut = Frame.from_store(store, dt.datetime.fromtimestamp(m.t0, UTC))
        assert record.history(frame, PLANTED, m.t0, m.d0)[1] < 60 < len(frame.of(PLANTED.a))   # the cap is reached
        firing = [frame.h[i] for i in frame.of(PLANTED.a) if m.t0 <= frame.h[i].reported < m.t1]
        for a in firing[:3]:
            for link in (PLANTED, NULL):
                assert record.forecast(frame, link, a, m) == record.forecast(cut, link, a, m)
    r = record.score(frame, PLANTED, span, int(frame.day.max()))
    assert len(r["firings"]) < r["fired"] and r["acts"]


def test_thinning_keeps_a_subset_as_the_share_shrinks(store):
    f = Frame.from_store(store, END)
    ix = np.arange(len(f))
    small, large = set(record.thin(f, ix, 50)), set(record.thin(f, ix, 400))
    assert small < large and 20 < len(small) < 100
