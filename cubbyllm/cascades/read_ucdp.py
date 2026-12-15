"""cubbyllm/cascades/read_ucdp.py -- UCDP's georeferenced events (GED) as events (order 0134, step 1).

``from_ged(row, release)`` reads one row of GED's csv (by column name): a violent event with its sides, its deaths,
its place and its date, each with UCDP's own precision.

- **where:** ``where_prec`` 1 an exact place -> ``point``; 2 within 25 km -> ``city``; 3 a district, 4 a province,
  5 a road or a river, 7 international waters -> ``region``; 6 the country -> ``country``.
- **when:** ``date_start`` and ``date_end``; ``date_prec`` 1 -> ``day``, 2 and 3 (a span of up to a week) -> ``week``,
  4 -> ``month``, 5 -> ``year``. Time zone ``unknown``.
- **what:** the scheme ``ucdp``, the code its type of violence (1 state-based, 2 non-state, 3 one-sided).
- **reported:** GED states no report time. ``release="annual"`` (the yearly GED: a year's events come out with the next
  year's version, by June) puts it on July 1 of the next year; ``release="candidate"`` (the monthly candidate events)
  on the first day of the second month after it. Both are later than UCDP's own release, so no month looks ahead.
- **from whom:** the source offices, and UCDP's count of sources.

Wired: STANDALONE (``validation/builders/build_cascade_events.py``, once Nick says yes to the download).
"""
from __future__ import annotations

import datetime as dt

from .event import Actor, Event, Kind, Place, UNKNOWN_PLACE, When
from .places import number

__wiring__ = "STANDALONE"

WHERE = {"1": "point", "2": "city", "3": "region", "4": "region", "5": "region", "6": "country", "7": "region"}
DATE = {"1": "day", "2": "week", "3": "week", "4": "month", "5": "year"}


def _day(s: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat((s or "").strip()[:10])
    except ValueError:
        return None


def reported_of(start: dt.date, end: dt.date, release: str) -> str:
    if release == "annual":
        t = dt.date(end.year + 1, 7, 1)
    elif release == "candidate":
        m = end.month + 2
        t = dt.date(end.year + (m - 1) // 12, (m - 1) % 12 + 1, 1)
    else:
        raise ValueError(f"release {release!r}")
    return dt.datetime(t.year, t.month, t.day, tzinfo=dt.timezone.utc).isoformat()


def from_ged(row: dict, release: str = "annual") -> Event | None:
    start, end = _day(row.get("date_start", "")), _day(row.get("date_end", ""))
    prec = DATE.get(str(row.get("date_prec", "")).strip())
    kind = str(row.get("type_of_violence", "")).strip()
    if not (start and prec and kind):
        return None
    end = end or start
    wp = WHERE.get(str(row.get("where_prec", "")).strip())
    la, lo = number(row.get("latitude")), number(row.get("longitude"))
    place = UNKNOWN_PLACE if (wp is None or la is None or lo is None) else Place(
        precision=wp, lat=la, lon=lo, country=row.get("country", ""), region=row.get("adm_1", ""),
        city=row.get("where_coordinates", "") if wp in ("point", "city") else "",
        name=row.get("where_coordinates", ""), feature=str(row.get("priogrid_gid", "")))
    when = When(start=start.isoformat(), end=end.isoformat() if end != start else "", tz="unknown", precision=prec)
    offices = tuple(dict.fromkeys(o.strip() for o in (row.get("source_office") or "").split(";") if o.strip()))
    actors = tuple(Actor(name=row.get(s, "")) for s in ("side_a", "side_b") if row.get(s))
    return Event(id=f"ucdp:{row.get('id')}", kind=Kind("ucdp", kind, kind, kind), when=when,
                 reported=reported_of(start, end, release), place=place, actors=actors, sources=offices,
                 n_sources=int(number(row.get("number_of_sources")) or len(offices)),
                 provenance={"feed": "ucdp", "release": release, "row": str(row.get("id")),
                             "deaths": int(number(row.get("best")) or 0)})
