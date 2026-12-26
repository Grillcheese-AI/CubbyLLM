"""validation/history_1i_manifest.py -- order 0134, step 1i: the run manifest, written before any value is read.

    python validation/history_1i_manifest.py [--out validation/logs/history_1i_manifest_<date>.json]

It reads only which years and places each source covers, never a value's size. It writes:
- the kinds, each with its source, column, place unit and event rule;
- the held-out places, drawn with seed 0, a quarter of each unit where a B kind is observed (Brecke regions, PAGES
  2k regions, Mitchell's country units, North America's drought regions; Cowork, 2026-12-23 10:53);
- each ordered pair's cut (Build 4m's rule):
  - 1800 if both kinds' series begin before 1700;
  - otherwise the year at 60% of the pair's shared years;
- the controls, named.

Shared years are those in which at least one place covers both kinds through the place tables. The manifest holds
years and names only, never a value.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import itertools
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

import history_1h_data as D  # noqa: E402
import history_1i_older as O  # noqa: E402

__wiring__ = "STANDALONE"

EVOLV = "evolv2k/eVolv2k_v3_ds_1.csv"
SERIES = "mitchell/series/series.jsonl"
PLACES = ROOT / "data" / "cascades" / "places_mitchell_1i.csv"
# Mitchell names that cover the same land are one place unit, held out (or not) together.
GROUPS = [{"England", "Scotland", "Britain", "Great Britain", "UK", "United Kingdom", "Ireland", "Northern Ireland",
           "Southern Ireland"},
          {"Germany", "West Germany", "East Germany"},
          {"Austria", "Austria-Hungary", "Hungary", "Czechoslovakia"},
          {"Serbia", "Yugoslavia"}]
MITCHELL_KIND = {"A6": "death", "B3": "disputes", "C2": "harvest", "C10": "trade", "H1": "price"}
KINDS = {
    "eruption": {"source": "eVolv2k v3", "column": "vssi (Tg S)", "unit": "band",
                 "rule": "vssi >= 3; |lat| <= 30 felt everywhere, else its own hemisphere"},
    "cold": {"source": "PAGES 2k regional reconstructions", "column": "temperature", "unit": "pages2k_region",
             "rule": "as 1h: > 1 sd below the mean of the 100 years before (>= 10 of them)"},
    "war": {"source": "Brecke (Conflict Catalog and pre-1400 Europe)", "column": "TotalFatalities",
            "unit": "brecke_region", "rule": "as 1h: a conflict of >= 1,000 deaths starting that year"},
    "drought": {"source": "OWDA (Europe), NADA v2 (North America)", "column": "summer scPDSI, mean over the box's cells",
                "unit": "drought_place", "rule": "mean <= -2 (moderate); <= -3 (severe) read beside; boxes in "
                                                 "data/cascades/boxes_1i.csv"},
    "harvest": {"source": "Mitchell C2", "column": "each crop", "unit": "country",
                "rule": "< 0.8 x the median of the 10 years before (>= 6 with values)"},
    "price": {"source": "Mitchell H1; before 1750, England from Clark (cost of living, Wages 2014)",
              "column": "each index", "unit": "country",
              "rule": "> 1.25 x the median of the 10 years before (>= 6 with values)"},
    "death": {"source": "Mitchell A6; before 1750, England from CAMPOP's burials (621 parishes)",
              "column": "D (crude death rate); burials: a panel's total", "unit": "country",
              "rule": "> mean + 2 sd of the 10 years before (>= 6 with values); burials: the panel is the parishes "
                      "with a count in t and each of the 10 years before, at least 20 of them, else empty"},
    "disputes": {"source": "Mitchell B3", "column": "workers involved", "unit": "country",
                 "rule": "> 2 x the median of the 10 years before (>= 6 with values); Cowork, 11:13"},
    "trade": {"source": "Mitchell C10", "column": "I and E", "unit": "country",
              "rule": "< 0.7 x the median of the 10 years before (>= 6 with values)"},
}
NOT_YET = {
    "crisis": "beside only: CrisisDB is a selection of crises, not a census (169 cases over 155 polities, 142 with "
              "one case; median polity span 168 years); its readme claims no completeness",
    "earthquake": "beside only (Cowork): a second negative control; any link into earthquakes that passes shows "
                  "recording bias",
    "plague": "beside only: Biraben/Buentgen outbreaks, gaps noted by the 2018 critique",
    "REACHES, grape harvests, Dobrovolny": "beside only: checks on PAGES 2k's cold; Maddison is context",
    "epidemic": "beside only: the books and Chrystal by ruling; the events file is a list too, so no source gives a "
                "'no' year",
}


def mitchell_cover(base: pathlib.Path) -> dict[str, dict[str, set[int]]]:
    """kind -> country -> years with a value (any series of that kind)."""
    out: dict[str, dict[str, set[int]]] = {k: {} for k in MITCHELL_KIND.values()}
    for line in open(base / SERIES, encoding="utf-8"):
        s = json.loads(line)
        k = MITCHELL_KIND[s["table"]]
        out[k].setdefault(s["country"], set()).update(int(y) for y in s["values"])
    return out


def region_cover(base: pathlib.Path) -> dict[str, dict[str, set[int]]]:
    cold = {r: set(range(min(s) + 10, max(s) + 1)) for r, s in D.climate(base).items() if s}
    wars = D.wars(base)
    first = {"catalog": min(w["start"] for w in wars if w["source"] == "catalog" and w["start"] is not None),
             "europe": min(w["start"] for w in wars if w["source"] == "europe_pre1400" and w["start"] is not None)}
    regions = {str(r) for r in range(1, 13)}
    war = {r: set(range(first["catalog"], 2001)) for r in regions}
    for r in ("3", "4"):
        war[r] |= set(range(first["europe"], first["catalog"]))
    return {"cold": cold, "war": war}


def older_cover(base: pathlib.Path, cover: dict) -> None:
    """Drought by place; England's deaths and prices before 1750 from CAMPOP and Clark (years only)."""
    cover["drought"] = O.drought_cover(base)
    cover["death"].setdefault("England", set()).update(O.burial_cover(base))
    cover["price"].setdefault("England", set()).update(O.clark_cover(base))


def places() -> dict[str, dict[str, str]]:
    with open(PLACES, encoding="utf-8", newline="") as f:
        return {r["mitchell_name"]: {"seshat_region": r["seshat_region"], "brecke_region": r["brecke_region"],
                                     "pages2k_region": r["pages2k_region"]} for r in csv.DictReader(f)}


UNIT_COL = {"pages2k_region": "pages2k_region", "brecke_region": "brecke_region", "seshat_region": "seshat_region"}


def years_at(kind: str, place: str, cover, pt) -> set[int]:
    """The years ``kind`` covers at a Mitchell country ``place`` (a region kind through the place table)."""
    unit = KINDS[kind]["unit"]
    if unit == "band":
        return set(range(1, 1901))
    if unit in ("country", "drought_place"):
        return cover[kind].get(place, set())
    r = pt.get(place, {}).get(UNIT_COL[unit], "")
    return cover[kind].get(r, set()) if r else set()


def shared(a: str, b: str, cover, pt, regions) -> set[int]:
    units_ab = {KINDS[a]["unit"], KINDS[b]["unit"]}
    if "country" in units_ab or "drought_place" in units_ab:
        out = set().union(*[years_at(a, p, cover, pt) & years_at(b, p, cover, pt) for p in pt]) if pt else set()
        if "drought_place" in units_ab:   # North America's drought places are Seshat regions
            for r in nada_regions():
                out |= years_region(a, r, regions[r], cover) & years_region(b, r, regions[r], cover)
        return out
    # Two region-or-band kinds meet in a Seshat region, joined through the 1h crosswalk.
    out = set()
    for r, row in regions.items():
        ya = years_region(a, r, row, cover)
        yb = years_region(b, r, row, cover)
        out |= ya & yb
    return out


def years_region(kind: str, r: str, row: dict, cover) -> set[int]:
    unit = KINDS[kind]["unit"]
    if unit == "band":
        return set(range(1, 1901))
    if unit == "drought_place":
        return cover[kind].get(r, set())
    if unit == "country":
        return set()
    key = {"seshat_region": r, "brecke_region": D.certain(row["brecke"]), "pages2k_region": D.certain(row["pages"])}[unit]
    return cover[kind].get(key, set()) if key else set()


def nada_regions() -> list[str]:
    return sorted(b["place"] for b in O.boxes() if b["unit"] == "seshat_region")


LEARN_FLOOR = 30    # shared years in the learning part (Cowork, 11:13): below it a pair is not tried, nor counted


def cut(a: str, b: str, ys: set[int], first: dict[str, int]) -> dict:
    if not ys:
        return {"tried": False, "why": "no shared years"}
    if first[a] < 1700 and first[b] < 1700:
        out = {"rule": "before 1800", "cut": 1800, "shared": len(ys), "learn": sum(y < 1800 for y in ys)}
    else:
        s = sorted(ys)
        c = s[int(0.6 * len(s))]
        out = {"rule": "first 60%", "cut": c, "shared": len(s), "learn": sum(y < c for y in s)}
    ok = out["learn"] >= LEARN_FLOOR
    return {"tried": ok, **out, **({} if ok else {"why": f"under {LEARN_FLOOR} shared years to learn from"})}


ERAS = [(1, 899), (900, 1399), (1400, 1599), (1600, 1799), (1800, 1899), (1900, 1999)]


def era_pairs(first: dict[str, int]) -> dict[str, list[int]]:
    """pair -> the era lags (1, 2) it can be tried at. A lag needs one transition to learn from (into an era that
    starts before 1600) and one to score, with A covering the first era and B the second."""
    def covers(k, e):
        return first[k] is not None and first[k] <= ERAS[e][1]
    out = {}
    for a, b in itertools.permutations(KINDS, 2):
        lags = []
        for lag in (1, 2):
            moves = [(e, e + lag) for e in range(len(ERAS) - lag) if covers(a, e) and covers(b, e + lag)]
            if any(ERAS[t][0] < 1600 for _, t in moves) and any(ERAS[t][0] >= 1600 for _, t in moves):
                lags.append(lag)
        if lags:
            out[f"{a}->{b}"] = lags
    return out


def units(names: list[str]) -> list[list[str]]:
    done, out = set(), []
    for g in GROUPS:
        m = sorted(n for n in names if n in g)
        if m:
            out.append(m)
            done |= set(m)
    out += [[n] for n in sorted(names) if n not in done]
    return sorted(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=str(ROOT / "validation" / "logs" /
                                         f"history_1i_manifest_{dt.date.today().isoformat()}.json"))
    a = ap.parse_args()
    base = D.root()
    pt, regions = places(), D.crosswalk()
    cover = {**mitchell_cover(base), **region_cover(base)}
    older_cover(base, cover)
    first = {k: min((min(v) for v in cover[k].values() if v), default=None) for k in KINDS if k != "eruption"}
    first["eruption"] = 1
    with open(base / EVOLV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    header = list(rows[0])
    assert "vssi" in header and "lat" in header, header
    # eVolv2k's convention for eruptions placed only by their ice-core signal: 45 N, 0 or 45 S (counts of places,
    # not of sizes).
    lat = [float(r["lat"]) for r in rows]
    evolv = {"file": "eVolv2k_v3_ds_1.nc (WDCC, CC BY 4.0), converted to CSV beside it", "eruptions": len(rows),
             "ice_core_only": {"45N": lat.count(45.0), "0": lat.count(0.0), "45S": lat.count(-45.0)},
             "ice_core_rule": "0 is tropical, felt everywhere; +-45 is felt in its own hemisphere",
             "not_used": "eVolv2k v2.1 (EVA repo; 'scientific use only') was fetched and is not read"}
    pairs = {f"{x}->{y}": cut(x, y, shared(x, y, cover, pt, regions), first)
             for x, y in itertools.permutations(KINDS, 2)}
    # Held out at the unit where each kind is observed: a Seshat region holds out nothing of a PAGES 2k or Brecke
    # series, which spans many Seshat regions. One draw per unit, each with seed 0, a quarter rounded down (at least
    # one).
    pools = {"nada_region": nada_regions(), "brecke_region": sorted(cover["war"]),
             "pages2k_region": sorted(cover["cold"]), "country": units(sorted(pt))}
    held = {u: sorted(random.Random(0).sample(v, max(1, len(v) // 4))) for u, v in pools.items()}
    tried = sum(p["tried"] for p in pairs.values())
    era = era_pairs(first)
    out = {
        "order": "0134", "step": "1i", "date": dt.date.today().isoformat(), "kinds": KINDS, "not_yet": NOT_YET,
        "first_year": first, "eVolv2k_header": header, "eVolv2k": evolv,
        "held_out": {"by_unit": held, "of": {u: len(v) for u, v in pools.items()}, "seed": 0,
                     "rule": "B is held out at the unit where it is observed (war: Brecke region; cold: PAGES 2k "
                             "region; Mitchell kinds, England's burials and prices, and Europe's drought: country "
                             "unit; North America's drought: its Seshat region); eruption as B (the "
                             "negative control) has no place to hold out and is cut in time only"},
        "pairs": pairs, "pairs_tried": tried, "era_pairs": era,
        "tests": {"short_and_long": 2 * tried, "era_to_era": sum(len(v) for v in era.values()), "bh_q": 0.1},
        "learn_floor": LEARN_FLOOR,
        "controls": {"positive": "eruption->cold, short window", "negative": "the links into eruption",
                     "negative_beside": "the links into earthquakes (NCEI), beside: recording bias",
                     "own_past": "B's own last 10 years and its era's base rate",
                     "shuffled": "A circularly shifted within its place, 100 draws",
                     "bootstrap": "block bootstrap over regions, 1,000, seed 0",
                     "spatial_noise": "era links: 100 fields with A's spatial correlation, seed 0"},
        "era_to_era": "transitions into eras before 1600 learned; into 1600-1799 and later scored",
    }
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, default=sorted), encoding="utf-8")
    print(json.dumps({"pairs_tried": tried, "held": held, "era_tests": out["tests"]["era_to_era"],
                      "first_year": first}, indent=1))


if __name__ == "__main__":
    main()
