"""validation/history_1i_events.py -- order 0134, step 1i: each kind's events and covered years at each place, and
how a kind observed at one unit reaches a place of another (the manifest's joins).

    ev = load(base)            # kind -> place -> (event years, covered years)
    sources(kind_a, b_place)   # the A places OR-ed together for a B place

Rules (the manifest's, fixed before the read):
- eruption: eVolv2k v3, VSSI >= 3 Tg S. |lat| <= 30 is felt in both hemispheres, else in its own (the ice-core
  placeholders 0 and +-45 follow the same rule). Covered: eVolv2k's span. As B it is one place, "world".
- cold (PAGES 2k region): 1h's rule. war (Brecke region): 1h's rule, 1,000 deaths, covered as the manifest.
- drought (country or North American Seshat region): the place's mean summer scPDSI <= -2.
- Mitchell kinds by country: a country-year is an event if any of its series of that kind fires, and covered if any
  can be tested (a value and at least 6 of the 10 years before, inside the series' own page). England adds CAMPOP's
  burials (death) and Clark's prices (price) before 1750.
A year a source does not cover is never a "no".
"""
from __future__ import annotations

import csv
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import exp_history_0134_1h as H  # noqa: E402
import history_1h_data as D  # noqa: E402
import history_1i_manifest as M  # noqa: E402
import history_1i_older as O  # noqa: E402

__wiring__ = "STANDALONE"

COUNTRY_KINDS = ("harvest", "price", "death", "disputes", "trade")
TABLE = {"C2": "harvest", "H1": "price", "A6": "death", "B3": "disputes", "C10": "trade"}
SOUTH_BRECKE, BOTH_BRECKE = {"2"}, {"7", "8", "11"}          # 7, 8 and 11 straddle the equator
SOUTH_PAGES = {"South America", "Australasia", "Antarctica"}


def _prev(vals: dict[int, float], t: int) -> list[float]:
    return [vals[y] for y in range(t - 10, t) if y in vals]


def fires(kind: str, vals: dict[int, float], t: int) -> bool | None:
    """The kind's rule on one series at year t; None if t cannot be tested."""
    prev = _prev(vals, t)
    if t not in vals or len(prev) < 6:
        return None
    v, med = vals[t], statistics.median(prev)
    if kind == "harvest":
        return v < 0.8 * med
    if kind == "price":
        return v > 1.25 * med
    if kind == "trade":
        return v < 0.7 * med
    if kind == "disputes":
        return v > 2 * med
    return v > statistics.mean(prev) + 2 * statistics.stdev(prev)     # death


def _add(out, place, ev, cov):
    e, c = out.setdefault(place, (set(), set()))
    e |= ev
    c |= cov


def mitchell(base: pathlib.Path, series=None) -> dict[str, dict[str, tuple[set, set]]]:
    """``series``: the Mitchell series to read (1j passes them spliced across pages); default, one per page."""
    out: dict[str, dict] = {k: {} for k in COUNTRY_KINDS}
    if series is None:
        series = [json.loads(line) for line in open(base / M.SERIES, encoding="utf-8")]
    for s in series:
        k = TABLE[s["table"]]
        vals = {int(y): float(v) for y, v in s["values"].items()}
        ev, cov = set(), set()
        for t in vals:
            f = fires(k, vals, t)
            if f is not None:
                cov.add(t)
                if f:
                    ev.add(t)
        _add(out[k], s["country"], ev, cov)
    pan = O.burial_panels(base)
    _add(out["death"], "England", {t for t, (x, b, _) in pan.items() if O.burial_spike(x, b)}, set(pan))
    cl = O.clark_prices(base)
    test = {t: O.price_spike(cl, t) for t in cl}
    _add(out["price"], "England", {t for t, f in test.items() if f}, {t for t, f in test.items() if f is not None})
    return out


def eruptions(base: pathlib.Path) -> dict[str, tuple[set, set]]:
    with open(base / M.EVOLV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    span = {int(float(r["yearCE"])) for r in rows}
    cov = set(range(min(span), max(span) + 1))
    n, s = set(), set()
    for r in rows:
        if float(r["vssi"]) < 3:
            continue
        y, lat = int(float(r["yearCE"])), float(r["lat"])
        if abs(lat) <= 30 or lat > 0:
            n.add(y)
        if abs(lat) <= 30 or lat < 0:
            s.add(y)
    return {"N": (n, cov), "S": (s, cov), "world": (n | s, cov)}


def cold(base: pathlib.Path) -> dict[str, tuple[set, set]]:
    out = {}
    for r, series in D.climate(base).items():
        ys = sorted(series)
        cov = {y for y in ys if sum(1 for k in ys if y - H.BASELINE <= k < y) >= H.MIN_BASE}
        out[r] = (H.cold_years(series), cov)
    return out


def war(base: pathlib.Path) -> dict[str, tuple[set, set]]:
    wars = D.wars(base)
    cover = M.region_cover(base)["war"]
    return {r: (H.war_years(wars, r, H.DEATHS) & cover[r], cover[r]) for r in cover}


def drought(base: pathlib.Path) -> dict[str, tuple[set, set]]:
    return {p: ({y for y, v in s.items() if v <= O.DROUGHT}, set(s)) for p, s in O.drought(base).items()}


def load(base: pathlib.Path, series=None) -> dict[str, dict[str, tuple[set, set]]]:
    return {"eruption": eruptions(base), "cold": cold(base), "war": war(base), "drought": drought(base),
            **mitchell(base, series)}


class Places:
    """The place tables: Mitchell's (country -> Seshat, Brecke, PAGES 2k) and 1h's crosswalk (Seshat -> Brecke,
    PAGES 2k), with North America's drought regions."""

    def __init__(self):
        self.pt = M.places()
        self.cw = D.crosswalk()
        self.nada = set(M.nada_regions())

    def unit(self, kind: str, place: str) -> str:
        if kind == "eruption":
            return "world"
        if kind == "cold":
            return "pages"
        if kind == "war":
            return "brecke"
        return "nada" if place in self.nada else "country"

    def hemi(self, unit: str, place: str) -> str:
        if unit == "brecke":
            return "both" if place in BOTH_BRECKE else ("S" if place in SOUTH_BRECKE else "N")
        if unit == "pages":
            return "S" if place in SOUTH_PAGES else "N"
        return "both" if unit == "world" else "N"

    def _region(self, unit: str, place: str, col: str) -> str | None:
        """A country's or a NADA region's Brecke ("brecke") or PAGES 2k ("pages") region, if certain."""
        if unit == "country":
            v = self.pt.get(place, {}).get({"brecke": "brecke_region", "pages": "pages2k_region"}[col], "")
            return D.certain(v)
        return D.certain(self.cw.get(place, {}).get(col, ""))

    def _linked(self, frm: str, to: str, region: str) -> set[str]:
        """Brecke <-> PAGES 2k regions sharing a Seshat region with both cells certain."""
        return {D.certain(r[to]) for r in self.cw.values() if D.certain(r[frm]) == region and D.certain(r[to])}

    def sources(self, ka: str, ev_a: dict, kb: str, b_place: str) -> list[str]:
        ub = self.unit(kb, b_place)
        if ka == "eruption":
            h = self.hemi(ub, b_place)
            return ["world"] if h == "both" else [h]
        if ub == "world":
            return sorted(ev_a)
        if ka == "cold":
            if ub == "pages":
                return [b_place]
            got = self._linked("brecke", "pages", b_place) if ub == "brecke" else {self._region(ub, b_place, "pages")}
            return sorted(p for p in got if p in ev_a)
        if ka == "war":
            if ub == "brecke":
                return [b_place]
            got = self._linked("pages", "brecke", b_place) if ub == "pages" else {self._region(ub, b_place, "brecke")}
            return sorted(p for p in got if p in ev_a)
        # A observed by country (or, for drought, also by NADA region).
        if ub in ("country", "nada"):
            return [b_place] if b_place in ev_a else []
        col = "brecke" if ub == "brecke" else "pages"
        return sorted(p for p in ev_a if self._region(self.unit(ka, p), p, col) == b_place)
