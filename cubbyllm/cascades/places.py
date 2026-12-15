"""cubbyllm/cascades/places.py -- where an event happened (order 0134, step 1): distance, precision, the gazetteer.

- ``km(a, b)``: the great-circle distance between two known places (haversine, a 6,371 km sphere).
- ``GDELT_PRECISION``: GDELT's geo type as a precision (1 a country, 2 a U.S. state and 5 a world region are
  ``region`` or ``country``, 3 a U.S. city and 4 a world city are ``city``); GDELT has no ``point``.
- ``precision_of_name(name, region, country)``: GDELT's full name read by its fields, for 0024's rows that kept the
  name but not the type: "Country" -> country, "Region, Country" -> region, "City, Region, Country" (or a feature
  with empty fields, "Atlantic Ocean, ,") -> city; a region code equal to the country code -> country; an empty name
  -> unknown. Measured on five raw 15-minute files (2026-10-22/23, 15,881 geolocations): 2.75% differ from GDELT's
  geo type, nearly all a region written in three fields ("Oyo State, Oyo, Nigeria" is type 5), which the name alone
  cannot tell from a city ("Tehran, Tehran, Iran" is type 4).
- ``Gazetteer``: the places the store already holds, by name. A page's place resolves only when exactly one place
  carries that name (a country named beside it can settle a tie); two or none, and it stays unknown, never guessed.
  Country names come from the same rows (GDELT's country-level places: its FIPS code and its name), so a seed rule's
  "in: Ukraine" resolves against the data, not against a hand-made table.

Wired: STANDALONE (the readers, ``store``, ``mine``).
"""
from __future__ import annotations

import math
import unicodedata

from .event import Place

__wiring__ = "STANDALONE"

R_KM = 6371.0
GDELT_PRECISION = {"1": "country", "2": "region", "3": "city", "4": "city", "5": "region"}


def km(a: Place, b: Place) -> float:
    """Great-circle distance in km; ``inf`` when either place is unknown (an unknown place is never near)."""
    if not (a.known and b.known):
        return math.inf
    p1, p2 = math.radians(a.lat), math.radians(b.lat)
    dp, dl = p2 - p1, math.radians(b.lon - a.lon)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R_KM * math.asin(min(1.0, math.sqrt(h)))


def xyz_km(lat: float, lon: float) -> tuple[float, float, float]:
    """A place on the sphere in km (the chord between two of them is their distance, to <1% under 1,000 km)."""
    p, l = math.radians(lat), math.radians(lon)
    return (R_KM * math.cos(p) * math.cos(l), R_KM * math.cos(p) * math.sin(l), R_KM * math.sin(p))


def fold(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c))
    return " ".join(s.lower().replace(".", " ").split())


def parts(name: str) -> list[str]:
    return [p.strip() for p in (name or "").split(",") if p.strip()]


def precision_of_name(name: str, region: str = "", country: str = "") -> str:
    if not (name or "").strip(" ,"):
        return "unknown"
    if region and country and region == country:
        return "country"
    n = len(name.split(","))
    return "country" if n == 1 else "region" if n == 2 else "city"


def number(s) -> float | None:
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


class Gazetteer:
    """Places by folded name; ``resolve`` answers only when one place carries the name."""

    def __init__(self) -> None:
        self.by_name: dict[str, dict[tuple, Place]] = {}
        self.countries: dict[str, str] = {}        # folded country name -> the source's country code

    def add(self, p: Place) -> None:
        if not p.known or not p.name:
            return
        key = (p.feature or (round(p.lat, 3), round(p.lon, 3)), p.precision)
        ps = parts(p.name)
        names = {fold(p.name)}
        if p.precision in ("city", "region") and ps:
            names.add(fold(ps[0]))
        if p.precision == "country" and p.country:
            self.countries.setdefault(fold(p.name), p.country)
        for n in names:
            self.by_name.setdefault(n, {})[key] = p

    def resolve(self, name: str, country: str = "") -> Place | None:
        """The one place named ``name`` (in ``country`` when given: a country code); None when none or several."""
        found = list(self.by_name.get(fold(name), {}).values())
        if country:
            found = [p for p in found if p.country == country]
        if not found:
            return None
        same = all(p.precision == found[0].precision and km(p, found[0]) < 5 for p in found)
        return found[0] if same else None        # the same place under two feature ids is still one place

    def country(self, name: str) -> str | None:
        return self.countries.get(fold(name))

    def __len__(self) -> int:
        return len(self.by_name)
