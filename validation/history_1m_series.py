"""validation/history_1m_series.py -- step 1m's outcomes as amounts, by country (FIPS) and month (order 0134, Build
4q; Cowork, 2026-12-23, 15:17).

- **B1, news attention** (GDELT 1.0's events, one source over 1979-2023: ``gdelt1/counts1.sqlite``, every event by
  event day, root and the action's country, built by ``builders/gdelt1_counts_0134.py``; Cowork, 2026-12-23, 15:40
  and 15:47, amended before the read, for power seen from counts alone): log((the country's events in the month +
  0.5) / the month's events), from 1979-01 to 2023-12. Nothing from 2024 on is read. 1.0's early decades are thin
  (its coverage grows many times over); the share of the month and the common movement take out that growth.
- **B2, local food prices** (WFP via HDX, CC BY-IGO; the yearly files 1990-2023 only): retail prices flagged
  "actual"; a series is (market, commodity, unit, currency) with at least 24 months. Its value in month t is
  log(p_t / p_(t-12)), year on year, so the seasons cancel. The country's value is the median over its series that
  month. A country-month whose median is above log 2 (prices doubled in a year) is not read.
- **The common movement taken out** (Cowork's addition 1): B'(c, t) = B(c, t) - the median of B(c', t) over the
  countries c' not hit at t. A country is "hit at t" when a shock of the five kinds, above its floor, started there
  in months t-6 to t: the months whose values could carry a shock's effect. It is fixed before the read.

Arrays are ``[country, month]`` float64 with NaN where there is no value; ``M0`` is the first month of the axis.

Wired: STANDALONE (``exp_history_0134_1m.py``).
"""
from __future__ import annotations

import csv
import datetime as dt
import math
import sqlite3
from collections import defaultdict

import numpy as np

__wiring__ = "STANDALONE"

M0 = 1979 * 12            # the month axis starts 1979-01 (GDELT 1.0's first year)
M1 = 2023 * 12 + 11       # and ends 2023-12: nothing after it is read
B1_FIRST = 1979 * 12      # 1979-01, GDELT 1.0's first month
EPOCH = dt.date(1970, 1, 1)


def month_of(y: int, m: int) -> int:
    return y * 12 + m - 1


def label(month: int) -> str:
    return f"{month // 12}-{month % 12 + 1:02d}"


class Grid:
    """Countries (FIPS) by months M0..M1."""

    def __init__(self, countries) -> None:
        self.countries = sorted(countries)
        self.ix = {c: i for i, c in enumerate(self.countries)}
        self.n_months = M1 - M0 + 1

    def empty(self) -> np.ndarray:
        return np.full((len(self.countries), self.n_months), np.nan)


def b1(db: str, grid: Grid) -> tuple[np.ndarray, dict]:
    lo = (dt.date(B1_FIRST // 12, B1_FIRST % 12 + 1, 1) - EPOCH).days
    hi = (dt.date(2024, 1, 1) - EPOCH).days
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    per = defaultdict(float)
    for day, country, n in con.execute(
            "SELECT day, country, SUM(n) FROM counts WHERE day >= ? AND day < ? GROUP BY day, country", (lo, hi)):
        d = EPOCH + dt.timedelta(days=day)
        per[(country, month_of(d.year, d.month))] += n
    con.close()
    total = defaultdict(float)
    for (c, m), n in per.items():
        total[m] += n
    a = grid.empty()
    for c in grid.countries:
        for m in range(B1_FIRST, M1 + 1):
            if total.get(m):
                a[grid.ix[c], m - M0] = math.log((per.get((c, m), 0.0) + 0.5) / total[m])
    return a, {"months": [label(B1_FIRST), label(M1)], "events": int(sum(total.values()))}


def b2(files: list[str], iso3_to_fips: dict, grid: Grid) -> tuple[np.ndarray, dict]:
    series = defaultdict(dict)
    rows = unmapped = 0
    for f in files:
        for r in csv.DictReader(open(f, encoding="utf-8")):
            if r["pricetype"] != "Retail" or r["priceflag"] != "actual":
                continue
            fips = iso3_to_fips.get(r["countryiso3"])
            if fips is None or fips not in grid.ix:
                unmapped += 1
                continue
            y, m = int(r["date"][:4]), int(r["date"][5:7])
            mo = month_of(y, m)
            if not M0 <= mo <= M1:
                continue
            try:
                p = float(r["price"])
            except ValueError:
                continue
            if p > 0:
                series[(fips, r["market_id"], r["commodity_id"], r["unit"], r["currency"])][mo] = p
                rows += 1
    by = defaultdict(list)
    kept = 0
    for key, s in series.items():
        if len(s) < 24:
            continue
        kept += 1
        for mo, p in s.items():
            q = s.get(mo - 12)
            if q:
                by[(key[0], mo)].append(math.log(p / q))
    a = grid.empty()
    high = 0
    for (c, mo), v in by.items():
        med = float(np.median(v))
        if med > math.log(2):
            high += 1
            continue
        a[grid.ix[c], mo - M0] = med
    return a, {"rows_read": rows, "rows_unmapped": unmapped, "series": len(series), "series_24m": kept,
               "country_months": int(np.isfinite(a).sum()), "high_inflation_left_out": high}


def hit(grid: Grid, shocks) -> np.ndarray:
    """[country, month] True where a shock (any of the five kinds, above its floor) started there in t-6..t."""
    h = np.zeros((len(grid.countries), grid.n_months), dtype=bool)
    for s in shocks:
        if s.fips in grid.ix:
            for t in range(s.month, s.month + 7):
                if M0 <= t <= M1:
                    h[grid.ix[s.fips], t - M0] = True
    return h


def common_out(a: np.ndarray, h: np.ndarray) -> np.ndarray:
    """B' = B minus each month's median over the countries not hit at that month (NaN where none is left)."""
    b = np.where(h, np.nan, a)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            med = np.nanmedian(b, axis=0)
    return a - med[None, :]
