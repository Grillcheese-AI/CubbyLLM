"""validation/history_1i_older.py -- order 0134, step 1i: the three kinds Cowork added on 2026-12-23 (10:53).

- ``drought``: a place's summer scPDSI, the mean over the atlas cells inside its box (``data/cascades/boxes_1i.csv``):
  OWDA (Cook 2015) for Europe, NADA v2 for North America. A drought year has a mean of -2 or below (Palmer's
  "moderate drought"); -3 or below ("severe") is read beside. A cell is in a box if its centre is.
- ``burials``: England's burials before 1750 from CAMPOP's 621 parishes (UKDS ReShare 854344). For a year t, the
  panel is the parishes with a count in t and in each of the 10 years before. A year whose panel has fewer than
  ``FLOOR`` parishes stays empty, so a change in coverage is never read as deaths. Spike rule as Mitchell's death
  kind: the panel's total in t above the mean + 2 sd of its totals over the 10 years before.
- ``clark_prices``: Clark's English cost of living (Wages 2014, 1209-1869), before 1750. Spike rule as Mitchell's
  price kind: above 1.25 times the median of the 10 years before (at least 6 with values).

``*_cover`` functions say only which years have a value; the manifest reads those and nothing else. The value
functions are for the one read.
"""
from __future__ import annotations

import csv
import io
import math
import pathlib
import statistics
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import ne_outlines  # noqa: E402
import xlsx_cells  # noqa: E402

__wiring__ = "STANDALONE"

BOXES = ROOT / "data" / "cascades" / "boxes_1i.csv"
OUTLINES = "older_1i/natural_earth/ne_50m_admin_0_map_units.geojson"
OWDA_TXT, OWDA_XY = "older_1i/owda/owda.txt", "older_1i/owda/owda-xy.txt"
NADA = "older_1i/nada/NADAv2-2008.nc"
BURIALS = "older_1i/burials/854344_BurialCounts.zip"
CLARK = "older_1i/clark/Wages_2014.xlsx"
CLARK_COL = "Cost of Living"
FLOOR = 20          # parishes in a year's panel (fixed before the read)
BEFORE = 1750       # burials and Clark's prices stand in for England only before this year
DROUGHT, SEVERE = -2.0, -3.0


def boxes() -> list[dict]:
    with open(BOXES, encoding="utf-8", newline="") as f:
        return [{**r, **{k: float(r[k]) for k in ("lat_s", "lat_n", "lon_w", "lon_e")}} for r in csv.DictReader(f)]


def _inside(b: dict, lat: float, lon: float) -> bool:
    return b["lat_s"] <= lat <= b["lat_n"] and b["lon_w"] <= lon <= b["lon_e"]


def owda(base: pathlib.Path) -> tuple[list[tuple[float, float]], dict[int, list[float]]]:
    """(cell lon/lat by column, year -> values by column); -99.999 is missing (NaN)."""
    xy = [(float(p[0]), float(p[1])) for p in (l.split() for l in open(base / OWDA_XY, encoding="latin-1")) if p]
    years = {}
    for line in open(base / OWDA_TXT, encoding="latin-1"):
        p = line.split()
        if not p or line.startswith("#") or not p[0].lstrip("-").isdigit():
            continue
        years[int(p[0])] = [math.nan if v.startswith("-99.9") else float(v) for v in p[1:]]
    return xy, years


def nada(base: pathlib.Path) -> tuple[list[tuple[float, float]], dict[int, list[float]]]:
    from scipy.io import netcdf_file
    f = netcdf_file(str(base / NADA), "r", mmap=False)
    lat, lon, t = f.variables["lat"][:], f.variables["lon"][:], f.variables["time"][:]
    p = f.variables["PDSI"][:]
    xy = [(float(lo), float(la)) for la in lat for lo in lon]
    return xy, {int(y): [float(v) for v in p[i].ravel()] for i, y in enumerate(t)}


def cells(b: dict, xy: list[tuple[float, float]], shapes: dict) -> list[int]:
    """The atlas columns whose cell centres lie in the place: inside its Natural Earth outline (the union of the
    named map units), or, for a unit with no present-day outline, inside its rectangle."""
    if b["shape"] == "outline":
        polys = [p for n in b["outline"].split("+") for p in shapes[n]]
        return [i for i, (lo, la) in enumerate(xy) if ne_outlines.inside(polys, lo, la)]
    return [i for i, (lo, la) in enumerate(xy) if _inside(b, la, lo)]


def drought(base: pathlib.Path) -> dict[str, dict[int, float]]:
    """place -> year -> the mean scPDSI over the place's cells with a value."""
    grids = {"owda": owda(base), "nada": nada(base)}
    shapes = ne_outlines.load(base / OUTLINES)
    out = {}
    for b in boxes():
        xy, years = grids[b["atlas"]]
        cols = cells(b, xy, shapes)
        series = {}
        for y, vals in years.items():
            v = [vals[i] for i in cols if i < len(vals) and not math.isnan(vals[i])]
            if v:
                series[y] = sum(v) / len(v)
        out[b["place"]] = series
    return out


def drought_cover(base: pathlib.Path) -> dict[str, set[int]]:
    return {p: set(s) for p, s in drought(base).items()}


def drought_events(series: dict[int, float]) -> dict[int, tuple[bool, bool]]:
    """year -> (drought, severe)."""
    return {y: (v <= DROUGHT, v <= SEVERE) for y, v in series.items()}


def _burial_rows(base: pathlib.Path) -> dict[str, dict[int, int]]:
    z = zipfile.ZipFile(base / BURIALS)
    out: dict[str, dict[int, int]] = {}
    with z.open("621burialcounts.txt") as f:
        for r in csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"), delimiter="|"):
            out.setdefault((r["county"], r["parish"]), {})[int(r["year"])] = int(r["all"])
    return out


def burial_panels(base: pathlib.Path) -> dict[int, tuple[float, list[float], int]]:
    """year -> (the panel's total in t, its totals in t-10 .. t-1, panel size), for years before BEFORE with a panel
    of at least FLOOR parishes."""
    par = _burial_rows(base)
    years = sorted({y for s in par.values() for y in s})
    out = {}
    for t in years:
        if t >= BEFORE:
            continue
        need = range(t - 10, t + 1)
        panel = [s for s in par.values() if all(y in s for y in need)]
        if len(panel) >= FLOOR:
            out[t] = (float(sum(s[t] for s in panel)), [float(sum(s[y] for s in panel)) for y in range(t - 10, t)],
                      len(panel))
    return out


def burial_cover(base: pathlib.Path) -> set[int]:
    """Years with a panel of FLOOR parishes or more. Counts which parishes report, never how many burials."""
    par = {k: set(s) for k, s in _burial_rows(base).items()}
    years = sorted({y for s in par.values() for y in s})
    return {t for t in years if t < BEFORE
            and sum(all(y in s for y in range(t - 10, t + 1)) for s in par.values()) >= FLOOR}


def burial_spike(total: float, base_totals: list[float]) -> bool:
    return total > statistics.mean(base_totals) + 2 * statistics.stdev(base_totals)


def clark_prices(base: pathlib.Path) -> dict[int, float]:
    g = xlsx_cells.grid(base / CLARK, "Annual")
    col = next(c for (r, c), v in g.items() if r == 0 and v.startswith(CLARK_COL))
    out = {}
    for (r, c), v in g.items():
        if c != 0 or r == 0 or not v.split(".")[0].isdigit():
            continue
        y, x = int(float(v)), g.get((r, col), "")
        try:
            if y < BEFORE and x:
                out[y] = float(x)
        except ValueError:
            pass
    return out


def clark_cover(base: pathlib.Path) -> set[int]:
    return set(clark_prices(base))


def price_spike(series: dict[int, float], t: int) -> bool | None:
    prev = [series[y] for y in range(t - 10, t) if y in series]
    if t not in series or len(prev) < 6:
        return None
    return series[t] > 1.25 * statistics.median(prev)
