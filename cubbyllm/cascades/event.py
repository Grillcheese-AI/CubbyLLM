"""cubbyllm/cascades/event.py -- an event's record (order 0134, step 1): what, who, where, when and from whom.

- **what** (``Kind``): a scheme (``cameo`` for GDELT and the web reader, ``ucdp`` for UCDP's GED) and a code with its
  parents (CAMEO's 4-digit code, its 3-digit base, its 2-digit root), so a link's pattern can name any level.
- **who** (``Actor``): a code, a name, a country and a group (CAMEO's actor type: GOV, MIL, REB, ...); the parents a
  pattern can name are the country and the group.
- **where** (``Place``): latitude and longitude, the hierarchy (country, region, city as the source names them), the
  source's feature id, and the precision: ``point``, ``city``, ``region``, ``country`` or ``unknown``. An unknown
  place has no coordinates: it is never guessed.
- **when** (``When``): the moment it happened (``start``, ISO), its ``end`` when it lasts, the time zone (``UTC``, an
  offset, or ``unknown``) and the precision: ``minute``, ``hour``, ``day``, ``week``, ``month``, ``year`` or
  ``unknown``.
- **reported**: the time the event was first reported (GDELT's 15-minute stamp, a page's date, UCDP's release), kept
  apart from ``when``: a link measures the lag between the events, the record's no-look-ahead goes by the report.
- **from whom**: ``sources`` (the hosts that reported it), ``n_sources`` (the count the source gives, which can be
  larger than the hosts listed) and ``provenance`` (the feed, the file, the row).

``world`` is the world the event belongs to: ``reality:news-events:<year>``, by the year it happened (one world per
era, as 0015's events are; MoWM, Nick 2026-12-11).

Wired: STANDALONE (the readers make them, ``store`` keeps them, ``mine`` and ``record`` read them).
"""
from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass, field

__wiring__ = "STANDALONE"

PLACE_PRECISION = ("point", "city", "region", "country", "unknown")
TIME_PRECISION = ("minute", "hour", "day", "week", "month", "year", "unknown")
EPOCH = dt.date(1970, 1, 1)


@dataclass(frozen=True)
class Kind:
    scheme: str
    code: str
    base: str = ""
    root: str = ""

    def levels(self) -> tuple[str, ...]:
        """The kind and its parents, most specific first, each as ``scheme:code`` (``cameo:1451``, ``cameo:145``,
        ``cameo:14``)."""
        out = []
        for c in (self.code, self.base, self.root):
            if c and f"{self.scheme}:{c}" not in out:
                out.append(f"{self.scheme}:{c}")
        return tuple(out)


@dataclass(frozen=True)
class Actor:
    code: str = ""
    name: str = ""
    country: str = ""
    group: str = ""


@dataclass(frozen=True)
class Place:
    precision: str = "unknown"
    lat: float | None = None
    lon: float | None = None
    country: str = ""          # the source's country code (GDELT and the web: FIPS 10-4; UCDP: its own name)
    region: str = ""           # the first-level division's code (GDELT's ADM1, ``USTX``) or name
    city: str = ""
    name: str = ""             # the full name as the source gives it
    feature: str = ""          # the source's feature id (GeoNames / GNS), when it gives one

    def __post_init__(self):
        if self.precision not in PLACE_PRECISION:
            raise ValueError(f"place precision {self.precision!r}")
        if self.precision == "unknown" and (self.lat is not None or self.lon is not None):
            raise ValueError("an unknown place has no coordinates")
        if self.precision != "unknown" and (self.lat is None or self.lon is None):
            raise ValueError(f"a {self.precision} place needs its coordinates")

    @property
    def known(self) -> bool:
        return self.precision != "unknown"


UNKNOWN_PLACE = Place()


@dataclass(frozen=True)
class When:
    start: str = ""            # ISO date or datetime ("" when unknown)
    end: str = ""
    tz: str = "unknown"
    precision: str = "unknown"

    def __post_init__(self):
        if self.precision not in TIME_PRECISION:
            raise ValueError(f"time precision {self.precision!r}")
        if (self.precision == "unknown") != (not self.start):
            raise ValueError("a time has a start exactly when its precision is known")

    def day(self) -> int | None:
        """The day it started, as days since 1970-01-01; None when unknown or coarser than a day."""
        if self.precision not in ("minute", "hour", "day"):
            return None
        return (dt.date.fromisoformat(self.start[:10]) - EPOCH).days


@dataclass(frozen=True)
class Event:
    id: str
    kind: Kind
    when: When
    reported: str                       # ISO datetime, UTC
    place: Place = UNKNOWN_PLACE
    actors: tuple[Actor, ...] = ()
    sources: tuple[str, ...] = ()
    n_sources: int = 0
    provenance: dict = field(default_factory=dict, hash=False, compare=False)
    places: dict = field(default_factory=dict, hash=False, compare=False)   # the actors' own places, by role

    @property
    def world(self) -> str:
        year = self.when.start[:4] if self.when.start else "undated"
        return f"reality:news-events:{year}"

    def reported_at(self) -> dt.datetime:
        return parse_utc(self.reported)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["actors"] = [asdict(a) for a in self.actors]
        d["places"] = {k: asdict(p) for k, p in self.places.items()}
        d["world"] = self.world
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Event":
        return cls(id=d["id"], kind=Kind(**d["kind"]), when=When(**d["when"]), reported=d["reported"],
                   place=Place(**d["place"]), actors=tuple(Actor(**a) for a in d.get("actors", ())),
                   sources=tuple(d.get("sources", ())), n_sources=int(d.get("n_sources", 0)),
                   provenance=dict(d.get("provenance", {})),
                   places={k: Place(**p) for k, p in (d.get("places") or {}).items()})


def parse_utc(s: str) -> dt.datetime:
    """An ISO time (``2026-10-23T00:15:00+00:00``, ``2026-10-23T00:15:00Z``, ``2026-10-23``) as an aware UTC time."""
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00")) if "T" in s else dt.datetime.fromisoformat(s + "T00:00:00")
    return t.replace(tzinfo=dt.timezone.utc) if t.tzinfo is None else t.astimezone(dt.timezone.utc)


def day_of(t: dt.datetime | dt.date) -> int:
    d = t.date() if isinstance(t, dt.datetime) else t
    return (d - EPOCH).days


def date_of(day: int) -> dt.date:
    return EPOCH + dt.timedelta(days=int(day))
