"""cubbyllm/cascades/read_web.py -- the claims 0093's read kept, as events (order 0134, step 1).

``events_of(read, gazetteer, reported)`` takes the record ``cubbyllm.sources.web_report.read`` returns and makes an
event of each **kept** claim (two independent sites state it; a held claim is never an event) whose sentence has a
kind (``kinds.web_kind``; a sentence with none is no event):

- **where:** the claim's names resolved against the store's places (``places.Gazetteer``), a country among them
  settling a tie. Places all in one country give the most precise of them; places in two countries, or none, give an
  unknown place: the sentence does not say which one is the event's, and it is never guessed.
- **when:** the claim's one date (0093 reads dates as ISO), precision ``day``; none or several, ``unknown``.
- **reported:** when Cubby read the page (the caller's time, UTC): a page's own date is not in the read's record.
- **who:** the claim's names that are not places, by name only (no group is guessed from a name).
- **from whom:** the sites that state it and how many are independent.

Nothing of the user's question is kept: an event from the web is public; its provenance is the page and the sites.

Wired: STANDALONE (``cubbyllm/reasoning/web_report_answer.py`` hands its read here when ``CB_CASCADE=1``).
"""
from __future__ import annotations

import hashlib
import re

from .event import Actor, Event, Kind, UNKNOWN_PLACE, When
from .kinds import web_kind
from .places import Gazetteer

__wiring__ = "STANDALONE"

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def place_of(names: list[str], gaz: Gazetteer):
    """The claim's place (or unknown) and the names that named a place."""
    countries = {gaz.country(n) for n in names} - {None}
    hint = next(iter(countries)) if len(countries) == 1 else ""
    found, used = [], set()
    for n in names:
        p = gaz.resolve(n, hint) or (gaz.resolve(n) if not hint else None)
        if p is not None:
            found.append(p)
            used.add(n)
    if not found or len({p.country for p in found}) > 1:
        return UNKNOWN_PLACE, used
    order = {"point": 0, "city": 1, "region": 2, "country": 3}
    return min(found, key=lambda p: order[p.precision]), used


def event_of(claim: dict, gaz: Gazetteer, reported: str) -> Event | None:
    code = web_kind(claim.get("sentence", ""))
    if code is None:
        return None
    dates = sorted({n for n in claim.get("numbers", ()) if _ISO.match(n)})
    when = When(start=dates[0], tz="unknown", precision="day") if len(dates) == 1 else When()
    names = list(claim.get("names", ()))
    place, used = place_of(names, gaz)
    key = hashlib.sha1(f"{claim.get('url', '')}\n{claim.get('sentence', '')}".encode("utf-8")).hexdigest()[:16]
    sites = tuple(claim.get("sites") or (claim.get("site"),))
    return Event(id=f"web:{key}", kind=Kind("cameo", code, code, code), when=when, reported=reported, place=place,
                 actors=tuple(Actor(name=n) for n in names if n not in used), sources=sites,
                 n_sources=int(claim.get("witnesses", len(sites))),
                 provenance={"feed": "web", "url": claim.get("url", ""), "sentence": claim.get("sentence", ""),
                             "sites": list(sites)})


def events_of(read: dict, gaz: Gazetteer, reported: str) -> list[Event]:
    return [e for e in (event_of(c, gaz, reported) for c in read.get("kept", ())) if e is not None]
