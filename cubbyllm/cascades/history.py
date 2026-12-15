"""cubbyllm/cascades/history.py -- GDELT's history in the events' store, one compact row an event (order 0134, step 1).

GDELT 2.0's ``export`` files from 2015-02-18 hold some 500M rows; the ~7% with two sources or more are kept (Nick's
yes, 2026-12-12: about 1-3 GB kept). A whole record as JSON is ~1 KB, ~40 GB for them all, so the history keeps one
row of ~70 bytes an event, in the store's own file (table ``history``):

- ``gid``: GDELT's event id (unique, rising with time); the event's id is ``gdelt:<gid>``.
- ``code``: the CAMEO code; its base and root are its first three and two digits (9,150 of 9,150 rows checked in four
  files from 2015 to 2024).
- ``day``: the day it happened (GDELT's ``Day``, days since 1970-01-01; precision day, time zone unknown).
- ``reported``: ``DATEADDED``, the 15-minute stamp of the file that carried it (UTC, seconds).
- the action's place: ``lat``/``lon`` in 1e-4 degrees, ``prec`` (an index of ``PRECISIONS``, from the geo type),
  ``country``, ``region``. NULL coordinates when GDELT gives none: never guessed.
- ``n_sources``, ``actors`` (``group|country|code`` joined by ``;``), ``host`` (the source's).

The world is the day's year (``reality:news-events:<year>``). What a row drops (the names, the actors' places, the
source's URL) is in GDELT's file the report stamp names, at row ``gid``: the provenance.

``counts``: every event read, kept or not, adds one to (day, root, country), for base rates and GDELT's volume over the
years (it grew and shrank: a rate reads against it). The countries and regions the kept events name (the action's
and the actors') go to the store's ``places``, so a seed rule's ``in: Ukraine`` resolves by name.

**No look-ahead:** ``rows`` takes the report time a read is bounded by, as the store's own reads do.

Wired: STANDALONE (``validation/builders/build_cascade_events.py`` writes; ``store.EventStore.rows`` reads).
"""
from __future__ import annotations

import datetime as dt
from collections import Counter
from collections.abc import Iterable

from .event import EPOCH, Event
from .read_gdelt import COL, from_raw

__wiring__ = "STANDALONE"

MIN_SOURCES = 2
PRECISIONS = ("unknown", "country", "region", "city", "point")
NAMED = ("country", "region")       # the places whose names go to the store's ``places`` (a city's would be ~500k)
SCHEMA = """
CREATE TABLE IF NOT EXISTS history(gid INTEGER PRIMARY KEY, code TEXT, day INTEGER, reported INTEGER,
  lat INTEGER, lon INTEGER, prec INTEGER, country TEXT, region TEXT, n_sources INTEGER, actors TEXT, host TEXT);
CREATE TABLE IF NOT EXISTS counts(day INTEGER, root TEXT, country TEXT, n INTEGER, PRIMARY KEY(day, root, country))
  WITHOUT ROWID;
"""
INSERT = "INSERT OR IGNORE INTO history VALUES (?,?,?,?,?,?,?,?,?,?,?,?)"
UPSERT = ("INSERT INTO counts VALUES (?,?,?,?) ON CONFLICT(day, root, country) DO UPDATE SET n = n + excluded.n")
ROWS = ("SELECT 'gdelt:' || gid, 'cameo', code, substr(code, 1, 3), substr(code, 1, 2), day, reported, "
        "lat / 10000.0, lon / 10000.0, country, region, n_sources, actors, host FROM history "
        "WHERE reported < ? AND lat IS NOT NULL AND n_sources >= ?")


def compact(e: Event) -> tuple:
    """An event read by ``read_gdelt.from_raw`` as a ``history`` row."""
    from .store import actors_text, ts
    p = e.place
    lat, lon = (round(p.lat * 1e4), round(p.lon * 1e4)) if p.known else (None, None)
    return (int(e.provenance["row"]), e.kind.code, e.when.day(), ts(e.reported_at()), lat, lon,
            PRECISIONS.index(p.precision), p.country, p.region, e.n_sources, actors_text(e),
            e.sources[0] if e.sources else "")


def _count_key(row: list[str]) -> tuple | None:
    """(day, root, country) of a raw row ``from_raw`` would read, without reading the rest of it."""
    code, day = row[COL["code"]].strip(), row[COL["day"]].strip()
    if not (code.isdigit() and len(day) == 8 and day.isdigit() and row[COL["added"]].strip()):
        return None
    try:
        d = (dt.date(int(day[:4]), int(day[4:6]), int(day[6:])) - EPOCH).days
    except ValueError:
        return None
    return d, code[:2], row[53]                                         # ActionGeo_CountryCode


def take(db, raw_rows: Iterable[list[str]]) -> tuple[int, int]:
    """One file's raw rows into ``history`` (2+ sources), ``counts`` (all) and ``places`` (the countries and regions
    the kept rows name); (rows read, rows new in history). Not committed here: the caller commits."""
    counts, keep, places, n = Counter(), [], set(), 0
    for r in raw_rows:
        if len(r) < 61:
            continue
        k = _count_key(r)
        if k is None:
            continue
        n += 1
        counts[k] += 1
        if r[COL["n_sources"]].strip().isdigit() and int(r[COL["n_sources"]]) >= MIN_SOURCES:
            e = from_raw(r)
            if e is not None:
                keep.append(compact(e))
                places.update((p.name, p.precision, p.lat, p.lon, p.country, p.region, p.city, p.feature)
                              for p in (e.place, *e.places.values()) if p.precision in NAMED and p.name)
    before = db.total_changes
    db.executemany(INSERT, keep)
    added = db.total_changes - before
    db.executemany(UPSERT, [(*k, v) for k, v in counts.items()])
    db.executemany("INSERT OR IGNORE INTO places VALUES (?,?,?,?,?,?,?,?)", places)
    return n, added


def rows(db, reported_before: int, min_sources: int = 1) -> list[tuple]:
    """``store.EventStore.rows``'s columns for the history's placed events reported before the time (UTC seconds)."""
    return db.execute(ROWS, (reported_before, min_sources)).fetchall()


def count(db) -> int:
    return db.execute("SELECT COUNT(*) FROM history").fetchone()[0]
