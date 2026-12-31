"""cubbyllm/sources/warnings/statement.py -- one official statement and how two of its versions differ (order 0025).

A statement is a plain dict, so a version is one JSON line:
- ``issuer`` (``eccc``, ``canada_travel``, ``uk_fcdo``, ``usgs``, ``gdacs``), ``sid`` (the issuer's own id for it: an
  alert at one area, a country, a quake), ``kind``, ``version`` (the issuer's own time for this version, UTC);
- ``level`` (an order within the issuer's scale, or None) and ``level_name`` (the issuer's own term);
- ``hazard``, ``headline`` (by language, as issued: never reworded, as Environment Canada's licence asks),
  ``area`` (``countries`` as ISO 3166 codes, ``names``, ``codes``, ``polygons`` and ``point`` as [lat, lon]),
  ``issued``, ``effective``, ``expires``, ``ended``, ``url`` (the official channel, by language), ``extra``;
- ``change``, only where the issuer itself says what this version is (Environment Canada's message type and previous
  colour): ``issued``, ``raised``, ``lowered``, ``updated`` or ``ended``.

``classify(prev, cur)`` gives the change between two versions the store holds, from the issuer's own fields only.

Wired: WIRED (the parsers and ``store``).
"""
from __future__ import annotations

import datetime as dt

__wiring__ = "WIRED"

CHANGES = ("issued", "raised", "lowered", "updated", "ended")
# What a first version means when the issuer does not say: a snapshot (the travel advice, read whole every poll) is a
# baseline, not a change it published at that time; an event's first record (a quake) is its issue.
FIRST_IS_ISSUE = {"usgs", "gdacs"}


def utc(text: str | None) -> str | None:
    """An issuer's timestamp in UTC, ISO 8601 to the second (None when absent)."""
    if not text:
        return None
    t = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError(f"a time without its zone: {text!r}")
    return t.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat()


def utc_ms(ms: int | None) -> str | None:
    return None if ms is None else dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).replace(microsecond=0).isoformat()


def classify(prev: dict | None, cur: dict) -> str | None:
    """The change from ``prev`` to ``cur`` (None for no change, or for a snapshot's first read)."""
    if prev is None:
        if cur.get("ended"):
            return None
        return "issued" if cur["issuer"] in FIRST_IS_ISSUE else None
    if cur.get("ended") and not prev.get("ended"):
        return "ended"
    if prev.get("ended") and not cur.get("ended"):
        return "issued"
    a, b = prev.get("level"), cur.get("level")
    if a is not None and b is not None and a != b:
        return "raised" if b > a else "lowered"
    if cur.get("version") != prev.get("version"):
        return "updated"
    return None
