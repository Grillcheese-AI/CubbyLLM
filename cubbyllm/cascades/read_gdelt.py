"""cubbyllm/cascades/read_gdelt.py -- GDELT 2.0's event rows as events (order 0134, step 1).

Two inputs, one record:
- ``from_raw(row)``: a raw row of a 15-minute ``export`` file (61 tab-separated columns). Every geolocation keeps its
  geo type as the precision (``places.GDELT_PRECISION``), its coordinates and its feature id: the action's place is the
  event's ``place``, each actor's is in ``places``.
- ``from_archive(rec)``: a row of 0024's archive (``cubbyllm/sources/news/gdelt.py``), which kept the place's name and
  the action's coordinates but not the geo type: the precision is read from the name's fields
  (``places.precision_of_name``; ``provenance["precision_from"] = "name"``), or from ``geo_type`` when a row has it.
  An actor's place has no coordinates there, so it is not kept.

**When:** GDELT's ``Day`` (SQLDATE) is the day the event happened, by GDELT's reading of the article: precision
``day``, time zone ``unknown`` (GDELT does not state one for it). **Reported:** ``DATEADDED``, the 15-minute stamp of
the file that first carried it (UTC). **Sources:** the source URL's host and ``NumSources``. An event with no kind, no
day or no report stamp is not read (None).

Wired: STANDALONE (``validation/builders/build_cascade_events.py``; the archive's poll when ``CB_CASCADE=1``).
"""
from __future__ import annotations

import datetime as dt
from urllib.parse import urlsplit

from .event import Actor, Event, Kind, Place, UNKNOWN_PLACE, When
from .places import GDELT_PRECISION, number, parts, precision_of_name

__wiring__ = "STANDALONE"

# The raw row's columns (GDELT 2.0 event codebook), by position.
COL = {"id": 0, "day": 1, "code": 26, "base": 27, "root_code": 28, "n_sources": 32, "added": 59, "url": 60}
ACTOR = {"a1": (5, 6, 7, 12), "a2": (15, 16, 17, 22)}                 # code, name, country, type1
GEO = {"a1": 35, "a2": 43, "action": 51}                              # type, full name, cc, adm1, adm2, lat, lon, feature


def host(url: str) -> str:
    try:
        h = urlsplit(url or "").hostname or ""
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def _place(geo_type: str, name: str, cc: str, adm1: str, lat, lon, feature: str) -> Place:
    prec = GDELT_PRECISION.get((geo_type or "").strip(), "unknown")
    la, lo = number(lat), number(lon)
    if prec == "unknown" or la is None or lo is None:
        return UNKNOWN_PLACE
    ps = parts(name)
    return Place(precision=prec, lat=la, lon=lo, country=cc or "", region=adm1 or "",
                 city=ps[0] if prec == "city" and ps else "", name=name or "", feature=feature or "")


def _when(day: str) -> When | None:
    try:
        d = dt.datetime.strptime((day or "").strip(), "%Y%m%d").date()
    except ValueError:
        return None
    return When(start=d.isoformat(), tz="unknown", precision="day")


def _reported(stamp: str) -> str | None:
    try:
        t = dt.datetime.strptime((stamp or "").strip()[:14], "%Y%m%d%H%M%S")
    except ValueError:
        return None
    return t.replace(tzinfo=dt.timezone.utc).isoformat()


def _kind(code: str, base: str, root: str) -> Kind | None:
    code = (code or "").strip()
    if not code or not code.isdigit():
        return None
    return Kind("cameo", code, (base or "").strip(), (root or "").strip())


def _actor(code: str, name: str, country: str, group: str) -> Actor | None:
    if not (code or name):
        return None
    return Actor(code=code or "", name=name or "", country=country or "", group=group or "")


def from_raw(row: list[str], file: str = "") -> Event | None:
    if len(row) < 61:
        return None
    kind, when, rep = _kind(row[COL["code"]], row[COL["base"]], row[COL["root_code"]]), _when(row[COL["day"]]), \
        _reported(row[COL["added"]])
    if not (kind and when and rep):
        return None
    actors = tuple(a for a in (_actor(*(row[i] for i in ACTOR[r])) for r in ("a1", "a2")) if a)
    geos = {}
    for role, g in GEO.items():
        geos[role] = _place(row[g], row[g + 1], row[g + 2], row[g + 3], row[g + 5], row[g + 6], row[g + 7])
    url = row[COL["url"]]
    return Event(id=f"gdelt:{row[COL['id']]}", kind=kind, when=when, reported=rep, place=geos["action"],
                 actors=actors, sources=(host(url),) if host(url) else (), n_sources=int(number(row[COL["n_sources"]]) or 0),
                 provenance={"feed": "gdelt", "file": file or row[COL["added"]], "row": row[COL["id"]], "url": url},
                 places={r: geos[r] for r in ("a1", "a2") if geos[r].known})


def _archive_place(name: str, cc: str, adm1: str, lat, lon, geo_type: str = "") -> Place:
    prec = GDELT_PRECISION.get(geo_type, "unknown") if geo_type else precision_of_name(name, adm1, cc)
    la, lo = number(lat), number(lon)
    if prec == "unknown" or la is None or lo is None:
        return UNKNOWN_PLACE
    ps = parts(name)
    return Place(precision=prec, lat=la, lon=lo, country=cc or "", region=adm1 or "",
                 city=ps[0] if prec == "city" else "", name=name)


def _group(code: str, country: str) -> str:
    """The actor's type from its CAMEO code (0024 kept the code, not ``Type1Code``): after the country when the code
    starts with it (``BMUGOV`` -> GOV), else its first three letters (``BUS``)."""
    code = code or ""
    if country and code.startswith(country):
        return code[len(country):len(country) + 3]
    return code[:3] if not country else ""


def from_archive(rec: dict) -> Event | None:
    kind = _kind(rec.get("code", ""), rec.get("base", ""), rec.get("root_code", ""))
    when, rep = _when(rec.get("day", "")), _reported(rec.get("added", ""))
    if not (kind and when and rep):
        return None
    actors = tuple(a for a in (_actor(rec.get(f"{r}_code", ""), rec.get(f"{r}_name", ""), rec.get(f"{r}_country", ""),
                                      _group(rec.get(f"{r}_code", ""), rec.get(f"{r}_country", "")))
                               for r in ("a1", "a2")) if a)
    place = _archive_place(rec.get("geo", ""), rec.get("geo_cc", ""), rec.get("adm1", ""), rec.get("lat"), rec.get("lon"),
                           rec.get("geo_type", ""))
    url = rec.get("source_url", "")
    return Event(id=f"gdelt:{rec.get('id')}", kind=kind, when=when, reported=rep, place=place, actors=actors,
                 sources=(host(url),) if host(url) else (), n_sources=int(number(rec.get("n_sources")) or 0),
                 provenance={"feed": "gdelt", "via": "0024-archive", "file": rec.get("file", ""), "row": rec.get("id"),
                             "url": url, "precision_from": "geo type" if rec.get("geo_type") else "name"})
