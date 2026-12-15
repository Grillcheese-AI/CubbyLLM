"""Order 0134, step 1: GDELT's history kept compact reads as the full record does (cubbyllm/cascades/history.py)."""
from __future__ import annotations

import datetime as dt

from cubbyllm.cascades import history
from cubbyllm.cascades.read_gdelt import from_raw
from cubbyllm.cascades.store import EventStore

from test_events import raw_row

UTC = dt.timezone.utc
LATER = dt.datetime(2030, 1, 1, tzinfo=UTC)


def row(gid, n_sources="3", **kw):
    r = raw_row(**kw)
    r[0], r[32] = str(gid), n_sources
    return r


def test_a_compact_row_reads_as_its_full_record(tmp_path):
    rows = [row(1), row(2, code="0841", geo_type="1", name="Ukraine", lat="49", lon="32"),
            row(3, added="20240307001500", day="20240306")]
    full, compact = EventStore(tmp_path / "full.sqlite"), EventStore(tmp_path / "compact.sqlite")
    full.add(from_raw(r) for r in rows)
    history.take(compact.db, rows)
    assert compact.rows(LATER) == full.rows(LATER)


def test_only_two_sources_are_kept_and_every_event_is_counted(tmp_path):
    s = EventStore(tmp_path / "e.sqlite")
    n, kept = history.take(s.db, [row(1, n_sources="1"), row(2), row(3, n_sources="2", code="141"),
                                  row(4, code=""), row(5)[:40]])
    assert (n, kept) == (3, 2) and history.count(s.db) == 2
    counts = dict(((r, c), k) for _, r, c, k in s.db.execute("SELECT * FROM counts"))
    assert counts == {("19", "UP"): 2, ("14", "UP"): 1}
    assert history.take(s.db, [row(2)]) == (1, 0)                   # kept once; counted again (the caller resumes)
    assert s.gazetteer().country("Ukraine") is None                 # a city's name is not kept from the history
    history.take(s.db, [row(6, geo_type="1", name="Ukraine", lat="49", lon="32")])
    assert s.gazetteer().country("Ukraine") == "UP"


def test_the_history_reads_nothing_reported_later_and_no_unknown_place(tmp_path):
    s = EventStore(tmp_path / "e.sqlite")
    history.take(s.db, [row(1), row(2, added="20240310001500"), row(3, lat="", lon="")])
    assert [r[0] for r in s.rows(dt.datetime(2024, 3, 7, tzinfo=UTC))] == ["gdelt:1"]
    assert [r[0] for r in s.rows(LATER)] == ["gdelt:1", "gdelt:2"]
    assert s.db.execute("SELECT lat, prec FROM history WHERE gid = 3").fetchone() == (None, 0)
