"""validation/ne_outlines.py -- order 0134, step 1i: Natural Earth's 1:50m map units (public domain), as outlines for
picking the drought atlases' land cells inside a country (Cowork, 2026-12-23 11:13).

``load(path)`` gives name -> polygons, each polygon a list of rings of (lon, lat). ``inside`` is the even-odd rule
over a polygon's rings, so a hole (a lake, an enclave) is outside. A bounding box is checked first.
"""
from __future__ import annotations

import json
import pathlib

__wiring__ = "STANDALONE"


def load(path: pathlib.Path) -> dict[str, list[list[list[tuple[float, float]]]]]:
    d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    out: dict[str, list] = {}
    for f in d["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        out.setdefault(f["properties"]["NAME"], []).extend(
            [[[(float(x), float(y)) for x, y, *_ in ring] for ring in poly] for poly in polys])
    return out


def _ring(ring: list[tuple[float, float]], x: float, y: float) -> bool:
    hit, j = False, len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def inside(polys: list, lon: float, lat: float) -> bool:
    for poly in polys:
        xs = [p[0] for p in poly[0]]
        ys = [p[1] for p in poly[0]]
        if not (min(xs) <= lon <= max(xs) and min(ys) <= lat <= max(ys)):
            continue
        if sum(_ring(r, lon, lat) for r in poly) % 2:
            return True
    return False
