"""cubbyllm/cascades/store.py -- the events in the fact store (order 0134, step 1), each in its year's world.

``EventStore(path)`` is one sqlite file (``events.sqlite`` under ``$CUBBY_CASCADES``, else ``$CUBBY_WORLDS/cascades``,
else the data root's ``cascades``): one row an event, its whole record as JSON beside the columns a query needs (the
world, the kind's levels, the day it happened, the report time, the place, the sources). Adding is idempotent (an id
already kept is kept as it was) and nothing is deleted.

**No look-ahead lives here:** every read takes ``reported_before`` (an aware UTC time) and returns only events reported
before it. ``record`` asks for a month's data with the month's first instant, so what a month sees is what was known
before it began. ``places`` lists every known place the events name, for ``gazetteer()``. GDELT's history from 2015
is in the same file, one compact row an event (``history.py``); ``rows`` reads both.

Wired: STANDALONE (the builders and the archive's poll write; ``mine`` and ``record`` read).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sqlite3
from collections.abc import Iterable, Iterator

from . import history
from .event import Event

__wiring__ = "STANDALONE"

SCHEMA = """
CREATE TABLE IF NOT EXISTS events(
  id TEXT PRIMARY KEY, world TEXT, scheme TEXT, code TEXT, base TEXT, root TEXT,
  day INTEGER, precision_time TEXT, reported INTEGER, lat REAL, lon REAL, precision_place TEXT,
  country TEXT, region TEXT, n_sources INTEGER, feed TEXT, actors TEXT, hosts TEXT, record TEXT);
CREATE INDEX IF NOT EXISTS events_reported ON events(reported);
CREATE INDEX IF NOT EXISTS events_day ON events(day);
CREATE INDEX IF NOT EXISTS events_root ON events(scheme, root, day);
CREATE TABLE IF NOT EXISTS places(name TEXT, precision TEXT, lat REAL, lon REAL, country TEXT, region TEXT,
  city TEXT, feature TEXT, PRIMARY KEY(name, precision, feature, lat, lon));
"""


ROWS = ("SELECT id, scheme, code, base, root, day, reported, lat, lon, country, region, n_sources, actors, hosts "
        "FROM events WHERE reported < ? AND day IS NOT NULL AND lat IS NOT NULL AND n_sources >= ? UNION ALL "
        + history.ROWS)
HAPPENINGS = ("SELECT id, scheme, code, base, root, day, MIN(reported), lat, lon, country, region, n_sources, actors, "
              "group_concat(DISTINCT hosts) FROM (" + ROWS + ") GROUP BY scheme, code, day, round(lat, 1), "
              "round(lon, 1), country, region, actors ORDER BY 6, 1")


def default_path() -> pathlib.Path:
    from cubbyllm.local_paths import data_dir, value
    root = value("CUBBY_CASCADES") or (str(pathlib.Path(value("CUBBY_WORLDS")) / "cascades") if value("CUBBY_WORLDS")
                                      else str(data_dir("cascades")))
    return pathlib.Path(root) / "events.sqlite"


def ts(t: dt.datetime) -> int:
    if t.tzinfo is None:
        raise ValueError("reported_before must be an aware time (UTC)")
    return int(t.timestamp())


class EventStore:
    def __init__(self, path=None) -> None:
        self.path = pathlib.Path(path) if path else default_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path))
        self.db.executescript(SCHEMA)
        self.db.executescript(history.SCHEMA)

    def add(self, events: Iterable[Event]) -> int:
        """Keep the events not kept yet; the count added."""
        before = self.count()
        rows, events_kept = [], []
        for e in events:
            events_kept.append(e)
            rows.append((e.id, e.world, e.kind.scheme, e.kind.code, e.kind.base, e.kind.root, e.when.day(),
                         e.when.precision, ts(e.reported_at()), e.place.lat, e.place.lon, e.place.precision,
                         e.place.country, e.place.region, e.n_sources, e.provenance.get("feed", ""),
                         actors_text(e), "|".join(e.sources), json.dumps(e.to_dict(), ensure_ascii=False)))
        self.db.executemany("INSERT OR IGNORE INTO events VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        self.db.executemany("INSERT OR IGNORE INTO places VALUES (?,?,?,?,?,?,?,?)",
                            [(p.name, p.precision, p.lat, p.lon, p.country, p.region, p.city, p.feature)
                             for e in events_kept for p in (e.place, *e.places.values()) if p.known and p.name])
        self.db.commit()
        return self.count() - before

    def count(self, reported_before: dt.datetime | None = None) -> int:
        if reported_before is None:
            return self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        return self.db.execute("SELECT COUNT(*) FROM events WHERE reported < ?", (ts(reported_before),)).fetchone()[0]

    def events(self, reported_before: dt.datetime, day_from: int | None = None, day_to: int | None = None,
               feed: str | None = None) -> Iterator[Event]:
        """Events reported before ``reported_before``, happened on days in [day_from, day_to) when given."""
        q, args = "SELECT record FROM events WHERE reported < ?", [ts(reported_before)]
        if day_from is not None:
            q += " AND day >= ?"; args.append(day_from)
        if day_to is not None:
            q += " AND day < ?"; args.append(day_to)
        if feed:
            q += " AND feed = ?"; args.append(feed)
        for (rec,) in self.db.execute(q + " ORDER BY day, id", args):
            yield Event.from_dict(json.loads(rec))

    def rows(self, reported_before: dt.datetime, min_sources: int = 1) -> list[tuple]:
        """The columns ``frame`` needs, for every dated, placed event reported before the time: (id, scheme, code,
        base, root, day, reported, lat, lon, country, region, n_sources, actors, hosts)."""
        t = ts(reported_before)
        return self.db.execute(ROWS + " ORDER BY 6, 1", (t, min_sources, t, min_sources)).fetchall()

    def happenings(self, reported_before: dt.datetime, min_sources: int = 1, chunk: int = 100_000):
        """``rows`` merged into happenings in SQL, ``happening.collapse``'s rule (the earliest report's id, place and
        source count: SQLite takes a bare column from the row ``MIN`` picked; hosts joined), in day order, a chunk at a
        time: what ``frame.Frame.from_store`` builds a frame of GDELT's size from."""
        t = ts(reported_before)
        cur = self.db.execute(HAPPENINGS, (t, min_sources, t, min_sources))
        while True:
            got = cur.fetchmany(chunk)
            if not got:
                return
            yield from got

    def gazetteer(self):
        """The places the store's events name (``places.Gazetteer``): what a page's place is resolved against."""
        from .event import Place
        from .places import Gazetteer
        g = Gazetteer()
        for row in self.db.execute("SELECT precision, lat, lon, country, region, city, name, feature FROM places"):
            g.add(Place(*row))
        return g

    def actor_countries(self) -> dict[str, str]:
        """Country actors' names, folded, to their CAMEO code (``RUSSIA`` -> ``RUS``), from the events kept whole: what
        a seed rule's ``by: Russia`` reads (the history keeps no names)."""
        from .places import fold
        out: dict[str, str] = {}
        for (rec,) in self.db.execute("SELECT record FROM events"):
            for a in json.loads(rec).get("actors", ()):
                if a.get("name") and a.get("code") and a["code"] == a.get("country"):
                    out.setdefault(fold(a["name"]), a["code"])
        return out

    def worlds(self) -> dict[str, int]:
        return dict(self.db.execute("SELECT world, COUNT(*) FROM events GROUP BY world ORDER BY world").fetchall())

    def close(self) -> None:
        self.db.close()


def actors_text(e: Event) -> str:
    """The actors as ``group|country|code`` joined by ``;`` (what a pattern's ``by:`` reads)."""
    return ";".join(f"{a.group}|{a.country}|{a.code}" for a in e.actors)
