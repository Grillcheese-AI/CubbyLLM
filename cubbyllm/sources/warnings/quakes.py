"""cubbyllm/sources/warnings/quakes.py -- USGS's earthquakes of magnitude 4.5 and more, one statement a quake
(order 0025).

The GeoJSON summary feed (``earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson``): USGS-produced data,
in the U.S. public domain by its standing policy, credited (its own page did not answer ``CubbyLLM/0.1`` on 2026-12-31:
"not read at the source" until it does). A quake is an event, not a warning in effect: it is said in the past, with
its time. Its ``level`` is USGS's own impact alert where it has one (green 1, yellow 2, orange 3, red 4), else None.

Wired: WIRED (``poll``).
"""
from __future__ import annotations

import json

from .statement import utc_ms

__wiring__ = "WIRED"

ALERTS = {"green": 1, "yellow": 2, "orange": 3, "red": 4}


def usgs(body: bytes) -> list[dict]:
    out = []
    for f in json.loads(body).get("features", []):
        p, g = f["properties"], (f.get("geometry") or {}).get("coordinates") or [None, None, None]
        if p.get("type") not in (None, "earthquake"):
            continue                                          # quarry blasts and the like are not quakes
        out.append({
            "issuer": "usgs", "sid": f["id"], "kind": "earthquake", "version": utc_ms(p.get("updated")),
            "level": ALERTS.get(p.get("alert") or ""), "level_name": p.get("alert"), "hazard": "earthquake",
            "headline": {}, "area": {"countries": [], "names": {"en": p.get("place")},
                                     "point": [g[1], g[0]] if g[0] is not None else None},
            "issued": utc_ms(p.get("time")), "effective": None, "expires": None, "ended": False,
            "url": {"en": p.get("url")},
            "extra": {"magnitude": p.get("mag"), "depth_km": g[2], "tsunami": bool(p.get("tsunami")),
                      "status": p.get("status")}})
    return out
