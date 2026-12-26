"""validation/history_1m_shocks.py -- step 1m's shocks: five kinds nobody chose, by country and month (order 0134,
Build 4q; approved by Cowork, 2026-12-23, 15:17).

- **Earthquakes** (NOAA NCEI HazEL, ``older_1i/hazel``): magnitude 6.0 or more and 1 death or more; size: deaths
  (``deathsTotal``, else ``deaths``), the magnitude beside.
- **Eruptions** (HazEL, ``noaa_eruptions``): VEI 2 or more, or 1 death or more; size: deaths, the VEI beside.
- **Storms, floods, droughts** (EM-DAT, natural group; Nick's personal licence, results only): deaths 10 or more for
  storms and floods (size: deaths); 100,000 affected or more for droughts (size: affected).
- Not a shock: no start month, or no country the crosswalk knows (each left-out count by reason).

Places are GDELT's FIPS codes (the B1 history's). The crosswalk matches names folded to letters, through the alias
lists below (written by hand from the names each source spells; every name still unmatched goes in the manifest,
never guessed). A month is ``year * 12 + month - 1``.

**The clean baseline (the tie case made symmetric):** a shock counts only if no other shock of the five kinds, above
its floor, hit the same country in months m0-6 to m0, its own month included. Two shocks in one country's month are
both skipped, since their windows would be one window.

Wired: STANDALONE (``exp_history_0134_1m.py``).
"""
from __future__ import annotations

import glob
import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field

__wiring__ = "STANDALONE"

KINDS = ("earthquake", "eruption", "storm", "flood", "drought")
EMDAT_KIND = {"Storm": "storm", "Flood": "flood", "Drought": "drought"}
BANDS = {"deaths": ((1, "1-9"), (10, "10-99"), (100, "100-999"), (1000, "1000+")),
         "affected": ((10**5, "1e5-1e6"), (10**6, "1e6-1e7"), (10**7, "1e7+"))}
TOP2 = {"100-999", "1000+", "1e6-1e7", "1e7+"}        # the positive control's bands


def band_rank(name: str) -> int:
    order = ["none"] + [n for bands in BANDS.values() for _lo, n in bands]
    return order.index(name)
EMDAT_ALIAS = {
    "Azores Islands": "Portugal", "Bahamas": "Bahamas, The", "Bosnia and Herzegovina": "Bosnia-Herzegovina",
    "Bolivia (Plurinational State of)": "Bolivia", "Cabo Verde": "Cape Verde", "Czechia": "Czech Republic",
    "Micronesia (Federated States of)": "Micronesia", "Canary Islands": "Spain",
    "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
    "China, Hong Kong Special Administrative Region": "Hong Kong", "Iran (Islamic Republic of)": "Iran",
    "Republic of Korea": "South Korea", "Lao People's Democratic Republic": "Laos",
    "China, Macao Special Administrative Region": "Macau", "Saint Martin (French Part)": "Saint Martin",
    "Republic of Moldova": "Moldova", "North Macedonia": "Macedonia", "Netherlands (Kingdom of the)": "Netherlands",
    "Democratic People's Republic of Korea": "North Korea", "Russian Federation": "Russia",
    "Slovakia": "Slovak Republic", "Eswatini": "Swaziland", "Syrian Arab Republic": "Syria",
    "Timor-Leste": "East Timor", "Türkiye": "Turkey", "Taiwan (Province of China)": "Taiwan",
    "United Republic of Tanzania": "Tanzania", "United States of America": "United States",
    "Venezuela (Bolivarian Republic of)": "Venezuela", "United States Virgin Islands": "Virgin Islands",
    "Viet Nam": "Vietnam, Republic Of", "Côte d’Ivoire": "Cote D'ivoire", "Côte d'Ivoire": "Cote D'ivoire",
    "Democratic Republic of the Congo": "Democratic Republic Of The Congo", "Congo": "Congo",
    "Gambia": "Gambia", "Brunei Darussalam": "Brunei",
}
HAZEL_ALIAS = {
    "AZORES (PORTUGAL)": "Portugal", "Congo, DRC": "Democratic Republic Of The Congo", "MYANMAR (BURMA)": "Myanmar",
    "NORTH MACEDONIA": "Macedonia", "SLOVAKIA": "Slovak Republic", "St. Vincent & the Grenadines":
    "Saint Vincent And The Grenadines", "UK": "United Kingdom", "USA": "United States", "VIETNAM":
    "Vietnam, Republic Of", "Vietnam": "Vietnam, Republic Of", "KERMADEC ISLANDS (NEW ZEALAND)": "New Zealand",
    "TURKEY": "Turkey", "Solomon Is.": "Solomon Islands",
}


# Codes in GDELT's own FIPS table (gdeltproject.org/data/lookups/FIPS.country.txt, read 2026-12-23) that have no
# country-level place row in the store: added by that table's name, with no centroid (no wrong place for them).
# "State of Palestine" stays out: the table gives two codes for it (WE, West Bank; GZ, Gaza Strip).
FIPS_EXTRA = {"PU": "Guinea-Bissau"}


def fold(s: str) -> str:
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())


@dataclass(frozen=True)
class Shock:
    kind: str
    fips: str
    month: int
    day: int
    size: float
    size_of: str
    src: str
    beside: dict = field(default_factory=dict, hash=False, compare=False)

    @property
    def band(self) -> str:
        got = "none"
        for lo, name in BANDS[self.size_of]:
            if self.size >= lo:
                got = name
        return got


class Places:
    """GDELT's country-level places: folded name -> FIPS, FIPS -> (name, lat, lon), and ISO3 <-> FIPS from EM-DAT."""

    def __init__(self, db: str) -> None:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        self.by_name, self.at = {}, {}
        for name, fips, lat, lon in con.execute(
                "SELECT name, country, lat, lon FROM places WHERE precision = 'country'"):
            self.by_name[fold(name)] = fips
            self.at[fips] = (name, lat, lon)
        con.close()
        for fips, name in FIPS_EXTRA.items():
            if fips not in self.at:
                self.by_name[fold(name)] = fips
                self.at[fips] = (name, None, None)
        self.iso3: dict[str, str] = {}         # FIPS -> ISO3, filled as EM-DAT's names match
        self.unmatched: Counter = Counter()

    def find(self, name: str, alias: dict) -> str | None:
        f = self.by_name.get(fold(alias.get(name, name)))
        if f is None:
            self.unmatched[name] += 1
        return f

    def key(self, fips: str) -> str:
        return self.iso3.get(fips, "FIPS:" + fips)


def held_out(key: str) -> bool:
    """About a quarter of the countries: the first hex digit of sha256(ISO3) is 0-3 (the FIPS code when no ISO3)."""
    return hashlib.sha256(key.encode()).hexdigest()[0] in "0123"


def _int(x) -> int | None:
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return None


def emdat(path: str, places: Places, left: Counter) -> list[Shock]:
    from xlsx_rows import rows
    out = []
    for r in rows(path):
        if r.get("Disaster Group") != "Natural":
            continue
        f0 = places.by_name.get(fold(EMDAT_ALIAS.get(r.get("Country"), r.get("Country"))))
        if f0 is not None:
            places.iso3.setdefault(f0, r.get("ISO"))       # ISO3 -> FIPS from every natural row, for WFP's codes
        if r.get("Disaster Type") not in EMDAT_KIND:
            continue
        kind = EMDAT_KIND[r["Disaster Type"]]
        size_of = "affected" if kind == "drought" else "deaths"
        size = _int(r.get("Total Affected" if size_of == "affected" else "Total Deaths")) or 0
        if size < (10**5 if size_of == "affected" else 10):
            left[(kind, "below the floor")] += 1
            continue
        y, m = _int(r.get("Start Year")), _int(r.get("Start Month"))
        if y is None or m is None:
            left[(kind, "no start month")] += 1
            continue
        f = places.find(r.get("Country"), EMDAT_ALIAS)
        if f is None:
            left[(kind, "country not matched")] += 1
            continue
        out.append(Shock(kind, f, y * 12 + m - 1, _int(r.get("Start Day")) or 0, float(size), size_of, r["DisNo."]))
    return out


def hazel(base: str, places: Places, left: Counter) -> list[Shock]:
    out = []
    for kind, pat in (("earthquake", "older_1i/hazel/earthquakes_p*.json"), ("eruption", "noaa_eruptions/volcanoes_p*.json")):
        for f in sorted(glob.glob(f"{base}/{pat}")):
            for it in json.load(open(f, encoding="utf-8"))["items"]:
                deaths = _int(it.get("deathsTotal")) if it.get("deathsTotal") is not None else _int(it.get("deaths"))
                deaths = deaths or 0
                if kind == "earthquake":
                    mag = it.get("eqMagnitude")
                    ok, beside = mag is not None and float(mag) >= 6.0 and deaths >= 1, {"magnitude": mag}
                else:
                    vei = _int(it.get("vei"))
                    ok, beside = (vei is not None and vei >= 2) or deaths >= 1, {"vei": vei}
                if not ok:
                    left[(kind, "below the floor")] += 1
                    continue
                y, m = _int(it.get("year")), _int(it.get("month"))
                if y is None or m is None:
                    left[(kind, "no start month")] += 1
                    continue
                fips = places.find(it.get("country"), HAZEL_ALIAS)
                if fips is None:
                    left[(kind, "country not matched")] += 1
                    continue
                out.append(Shock(kind, fips, y * 12 + m - 1, _int(it.get("day")) or 0, float(deaths), "deaths",
                                 f"hazel:{it['id']}", beside))
    return out


def clean(shocks: list[Shock], lo: int, hi: int) -> tuple[list[Shock], list[Shock]]:
    """Kept and skipped by the symmetric clean-baseline rule, over shocks whose month lies in [lo, hi]."""
    by = defaultdict(list)
    for s in shocks:
        by[s.fips].append(s.month)
    kept, skipped = [], []
    for s in sorted(shocks, key=lambda s: (s.month, s.day, s.kind, s.src)):
        if not lo <= s.month <= hi:
            continue
        others = sum(1 for m in by[s.fips] if s.month - 6 <= m <= s.month) - 1
        (skipped if others else kept).append(s)
    return kept, skipped
