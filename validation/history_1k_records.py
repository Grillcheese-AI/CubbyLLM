"""validation/history_1k_records.py -- order 0134, step 1k: the records no run had read, as events and covered years
(Build 4o, approved by Cowork 2026-12-23, 12:04).

- ``cold_new``: 1h's cold rule (more than 1 sd below the mean of the 100 years before, at least 10 values) on
  Dobrovolny et al. 2010's summer (JJA) "SPLICED" column (place "Central Europe"), and on REACHES' annual
  temperature index, regions B, C and D (places "REACHES B/C/D"); and its mirror, a *late* harvest (more than 1 sd
  above the mean of the 100 years before), on the 27 grape-harvest composites (places "GHD <region>").
- ``price_au``: 1i's price spike (above 1.25 x the median of the 10 years before, at least 6 with values) on
  Allen-Unger's grain files, one series per market, grain and variety (the yearly median of `Standardized Value`);
  every row whose `Sources` names Clark or Mitchell is left out. A market-year is an event if any series spikes,
  covered if any can be tested. Places are markets; ``markets()`` reads their table (data/cascades/markets_1k.csv).

The grape file is fixed-width: three parts, each a "Year" column and nine region columns on a 21-character pitch
(token starts 0, 17, 38, ..., 185), blank where a region has no date.
"""
from __future__ import annotations

import csv
import io
import pathlib
import re
import statistics
import sys
import zipfile
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1i_events as E  # noqa: E402

__wiring__ = "STANDALONE"

DOBROVOLNY = "older_1i/europe_hist/dobrovolny2010temperature.txt"
GHD = "older_1i/europe_hist/europe2012ghd.txt"
REACHES = "older_1i/reaches/wang2023-reaches_annual_temp-2.txt"
ALLEN_UNGER = "iish/hpw_IPVXMW.zip"
MARKETS = ROOT / "data" / "cascades" / "markets_1k.csv"
GRAINS = ("Wheat", "Rye", "Barley", "Oats", "Rice", "Maize")
NOT_NEW = re.compile(r"clark|mitchell", re.I)
SPAN, MIN_BASE = 100, 10


def _num(s: str) -> float | None:
    try:
        v = float(s)
    except ValueError:
        return None
    return None if v != v else v


def extremes(series: dict[int, float], sign: int) -> tuple[set, set]:
    """sign -1: years more than 1 sd below the mean of the 100 years before (cold); +1: above it (late)."""
    ys, ev, cov = sorted(series), set(), set()
    for i, y in enumerate(ys):
        base = [series[k] for k in ys[max(0, i - SPAN):i] if y - SPAN <= k < y]
        if len(base) < MIN_BASE:
            continue
        cov.add(y)
        m, sd = statistics.fmean(base), statistics.pstdev(base)
        if (series[y] < m - sd) if sign < 0 else (series[y] > m + sd):
            ev.add(y)
    return ev, cov


def dobrovolny(base: pathlib.Path) -> dict[int, float]:
    lines = (base / DOBROVOLNY).read_text(encoding="latin-1").split("\n")
    i = next(k for k, ln in enumerate(lines) if ln.strip() == "15-summer (JJA)")
    out = {}
    for ln in lines[i + 2:]:
        t = ln.split()
        if not t or not re.fullmatch(r"\d{4}", t[0]):
            break
        v = _num(t[1])
        if v is not None:
            out[int(t[0])] = v
    return out


def reaches(base: pathlib.Path) -> dict[str, dict[int, float]]:
    rows = [ln.split("\t") for ln in (base / REACHES).read_text(encoding="utf-8").split("\n")
            if ln and not ln.startswith("#")]
    head = rows[0]
    out = {f"REACHES {r}": {} for r in ("B", "C", "D")}
    for r in rows[1:]:
        y = _num(r[0])
        for reg in ("B", "C", "D"):
            v = _num(r[head.index(reg)]) if head.index(reg) < len(r) else None
            if y is not None and v is not None:
                out[f"REACHES {reg}"][int(y)] = v
    return out


def ghd(base: pathlib.Path) -> dict[str, dict[int, float]]:
    lines = (base / GHD).read_text(encoding="latin-1").split("\n")
    heads = [k for k, ln in enumerate(lines) if ln.startswith("Year ")]
    out: dict[str, dict[int, float]] = {}
    for n, h in enumerate(heads):
        names = re.split(r"\s{2,}", lines[h].strip())[1:]
        stop = heads[n + 1] if n + 1 < len(heads) else len(lines)
        for ln in lines[h + 1:stop]:
            if not re.match(r"\s*-?\d{3,4}\b", ln):
                continue
            toks = [(m.start(), m.group(0)) for m in re.finditer(r"\S+", ln)]
            year = int(toks[0][1])
            for start, tok in toks[1:]:
                col = round((start - 17) / 21)
                v = _num(tok)
                if 0 <= col < len(names) and v is not None:
                    out.setdefault(f"GHD {names[col]}", {})[year] = v
    return out


def allen_unger(base: pathlib.Path) -> tuple[dict[str, tuple[set, set]], dict]:
    series, left_out = au_series(base)
    out: dict[str, tuple[set, set]] = {}
    for (market, _, _), vals in series.items():
        ev, cov = set(), set()
        for t in vals:
            f = E.fires("price", vals, t)
            if f is not None:
                cov.add(t)
                if f:
                    ev.add(t)
        e, c = out.setdefault(market, (set(), set()))
        e |= ev
        c |= cov
    return out, left_out


def au_series(base: pathlib.Path) -> tuple[dict[tuple, dict[int, float]], dict]:
    """(market, grain, variety) -> year -> the median of that year's `Standardized Value`; rows naming Clark or
    Mitchell in `Sources` left out (1k; also 1l's continuous price changes)."""
    z = zipfile.ZipFile(base / ALLEN_UNGER)
    series: dict[tuple, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    dropped = defaultdict(int)
    for name in z.namelist():
        stem = name[:-4] if name.endswith(".csv") else ""
        if not stem or stem.rsplit("_", 1)[-1] not in GRAINS:
            continue
        market, grain = stem.rsplit("_", 1)
        for r in csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8", errors="replace")):
            if NOT_NEW.search(r.get("Sources") or ""):
                dropped[name] += 1
                continue
            y, v = _num((r.get("Year") or "").strip()), _num((r.get("Standardized Value") or "").strip())
            if y is not None and v is not None and float(y).is_integer():
                series[(market, grain, (r.get("Variety") or "").strip())][int(y)].append(v)
    med = {k: {y: statistics.median(v) for y, v in by_year.items()} for k, by_year in series.items()}
    return med, {"files_with_rows_left_out": len(dropped), "rows_left_out": sum(dropped.values()),
                 "series": len(series)}


def markets() -> dict[str, dict[str, str]]:
    with open(MARKETS, encoding="utf-8", newline="") as f:
        return {r["market"]: r for r in csv.DictReader(f)}


def load(base: pathlib.Path) -> tuple[dict, dict]:
    cold = {"Central Europe": extremes(dobrovolny(base), -1)}
    cold.update({p: extremes(s, -1) for p, s in reaches(base).items()})
    cold.update({p: extremes(s, +1) for p, s in ghd(base).items()})
    price, left_out = allen_unger(base)
    return {"cold_new": cold, "price_au": price}, left_out
