"""cubbyllm/sources/warnings/watch.py -- the watch list: for each place, the statements in effect and the changes since
a time (order 0025, step A; the engine of 0188's family watch).

A place is ``{"name", "countries": [ISO 3166 codes], "point": [lat, lon]}``. A statement concerns it:
- travel advice: the place's country is the statement's;
- an alert with polygons (Environment Canada): the place's point is inside one;
- a quake (USGS): its epicentre within the radius its magnitude sets, fixed before the polling (Cowork 2026-12-31):
  M4.5+ 100 km, M6+ 300 km, M7+ 600 km;
- otherwise (no polygon, no point), the country.

``in_effect``: not ended, and before its expiry (an alert past it is never given as current). A quake is an event,
never "in effect": it is in the changes only. Each change carries ``expired`` when its statement's expiry has passed,
so a past alert's changes are said in the past.

Wired: STANDALONE -- ``reply`` and the tests call it; no production path does until the ask loop takes the reply
(0025's flag, Nick's) or 0188's watch does.
"""
from __future__ import annotations

import math

from .store import Store

__wiring__ = "STANDALONE"

RADII_KM = ((7.0, 600.0), (6.0, 300.0), (4.5, 100.0))         # Cowork 2026-12-31 04:02, fixed before the polling


def km(a: list[float], b: list[float]) -> float:
    """Great-circle distance in km between two [lat, lon] points."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def radius_km(magnitude: float | None) -> float:
    for line, r in RADII_KM:
        if magnitude is not None and magnitude >= line:
            return r
    return 0.0


def inside(point: list[float], polygon: list[list[float]]) -> bool:
    """Ray casting over [lat, lon] vertices (the polygons are small: no wrap at the antimeridian)."""
    y, x, hit = point[0], point[1], False
    for (y1, x1), (y2, x2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def concerns(s: dict, place: dict) -> bool:
    area, pt = s.get("area") or {}, place.get("point")
    if s.get("kind") == "earthquake":
        q = area.get("point")
        mag = (s.get("extra") or {}).get("magnitude")
        return bool(q and pt) and km(q, pt) <= radius_km(mag)
    if s.get("kind") == "travel_advice":
        return bool(set(area.get("countries") or []) & set(place.get("countries") or []))
    if area.get("polygons"):
        return bool(pt) and any(inside(pt, poly) for poly in area["polygons"])
    if area.get("point") and pt:
        return km(area["point"], pt) <= radius_km((s.get("extra") or {}).get("magnitude"))
    return bool(set(area.get("countries") or []) & set(place.get("countries") or []))


def in_effect(s: dict, now: str) -> bool:
    if s.get("kind") == "earthquake" or s.get("ended"):
        return False
    return s.get("expires") is None or s["expires"] > now


def watch(store: Store, places: list[dict], since: str, now: str) -> dict[str, dict]:
    """For each place (by name): the statements in effect at ``now`` and the changes published after ``since``."""
    cur = store.current()
    changes = store.changes(since=since)
    out = {}
    for place in places:
        live = [s for s in cur.values() if in_effect(s, now) and concerns(s, place)]
        got = []
        for c in changes:
            s = cur.get((c["issuer"], c["sid"]))
            if s is None or c["published"] > now or not concerns(s, place):
                continue
            got.append({**c, "statement": s, "expired": bool(s.get("expires") and s["expires"] <= now)})
        out[place["name"]] = {"in_effect": sorted(live, key=lambda s: (s["issuer"], s["sid"])),
                              "changes": sorted(got, key=lambda c: (c["published"], c["issuer"], c["sid"]))}
    return out
