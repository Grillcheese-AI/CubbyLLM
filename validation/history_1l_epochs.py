"""validation/history_1l_epochs.py -- order 0134, step 1l: eruption cooling as superposed epochs of the temperature
itself (Build 4p, approved by Cowork 2026-12-23, 12:25).

- Key years: eVolv2k v3 eruptions of at least 3 Tg S, by hemisphere (1i's band rule); in time order, a year is kept
  only if no kept key year of its hemisphere lies in the 5 years before it.
- Records: PAGES 2k (7 regions), Dobrovolny JJA, REACHES B-D, the 27 grape composites (sign turned: later = colder).
  Each place's series is divided by its own sd over its record (``scaled``); ``native`` keeps the units.
- Anomaly at a place and key year e: mean of e .. e+2 (at least 2 values) minus mean of e-5 .. e-1 (at least 3).
- Composite: per key year, each record's mean over its places, then the mean over records holding the year; the
  statistic is the mean over key years. Pseudo-eruption years: the raw eruption years shifted circularly within
  eVolv2k's span by one offset, then the same 5-year rule.
"""
from __future__ import annotations

import pathlib
import sys
import warnings

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1h_data as D  # noqa: E402
import history_1i_events as E  # noqa: E402
import history_1k_records as K  # noqa: E402

__wiring__ = "STANDALONE"

Y0, Y1 = -600, 2030
N = Y1 - Y0 + 1
BASE, MIN_W, MIN_B, GAP = 5, 2, 3, 5


def records(base: pathlib.Path) -> dict[str, dict[str, tuple[str, dict[int, float]]]]:
    """record -> place -> (hemisphere, year -> value, colder = lower)."""
    pages = {r: ("S" if r in E.SOUTH_PAGES else "N", s) for r, s in D.climate(base).items()}
    return {"PAGES 2k": pages,
            "Dobrovolny": {"Central Europe": ("N", K.dobrovolny(base))},
            "REACHES": {p: ("N", s) for p, s in K.reaches(base).items()},
            "grape harvests": {p: ("N", {y: -v for y, v in s.items()}) for p, s in K.ghd(base).items()}}


def eruption_years(base: pathlib.Path) -> tuple[dict[str, list[int]], tuple[int, int]]:
    e = E.eruptions(base)
    cov = e["world"][1]
    return {"N": sorted(e["N"][0]), "S": sorted(e["S"][0])}, (min(cov), max(cov))


def keep(years, gap: int = GAP) -> list[int]:
    out = []
    for y in sorted(years):
        if not out or y - out[-1] > gap:
            out.append(y)
    return out


def shifted(years: list[int], span: tuple[int, int], k: int) -> list[int]:
    lo, n = span[0], span[1] - span[0] + 1
    return [lo + (y - lo + k) % n for y in years]


class Place:
    def __init__(self, series: dict[int, float], scale: bool):
        v = np.full(N, np.nan)
        for y, x in series.items():
            if Y0 <= y <= Y1:
                v[y - Y0] = x
        if scale:
            sd = np.nanstd(v)
            v = v / sd if sd > 0 else v
        self.sd = float(np.nanstd(v))
        ok = ~np.isnan(v)
        self.cs = np.concatenate([[0.0], np.cumsum(np.where(ok, v, 0.0))])
        self.cn = np.concatenate([[0], np.cumsum(ok.astype(int))])

    def _mean(self, a: np.ndarray, b: np.ndarray, need: int) -> np.ndarray:
        a, b = np.clip(a, 0, N), np.clip(b, 0, N)
        n = self.cn[b] - self.cn[a]
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(n >= need, (self.cs[b] - self.cs[a]) / np.maximum(n, 1), np.nan)

    def anomaly(self, keys: np.ndarray, lag0: int = 0, lag1: int = 2) -> np.ndarray:
        i = keys - Y0
        return self._mean(i + lag0, i + lag1 + 1, MIN_W) - self._mean(i - BASE, i, MIN_B)


def build(recs: dict, scale: bool) -> dict[str, list[tuple[str, Place]]]:
    return {r: [(h, Place(s, scale)) for _, (h, s) in sorted(places.items())] for r, places in recs.items()}


def composite(built: dict, keys: dict[str, list[int]], lags=(0, 2)) -> tuple[np.ndarray, np.ndarray]:
    """(key years, their anomalies): per record the mean over its places, then the mean over records."""
    allk = np.array(sorted(set(keys["N"]) | set(keys["S"])), int)
    if not len(allk):
        return allk, np.zeros(0)
    per_rec = []
    for places in built.values():
        rows = []
        for h, p in places:
            a = p.anomaly(allk, *lags)
            a[~np.isin(allk, keys[h])] = np.nan
            rows.append(a)
        with warnings.catch_warnings():           # a key year no place holds is a mean of nothing: NaN, kept out
            warnings.simplefilter("ignore", RuntimeWarning)
            per_rec.append(np.nanmean(np.vstack(rows), axis=0) if rows else np.full(len(allk), np.nan))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        a = np.nanmean(np.vstack(per_rec), axis=0)
    ok = ~np.isnan(a)
    return allk[ok], a[ok]


def stat(built, raw: dict[str, list[int]], span, k: int | None = None, lags=(0, 2)) -> tuple[np.ndarray, np.ndarray]:
    yrs = raw if k is None else {h: shifted(v, span, k) for h, v in raw.items()}
    return composite(built, {h: keep(v) for h, v in yrs.items()}, lags)


def block_interval(keys: np.ndarray, a: np.ndarray, boot: int = 1000, seed: int = 0, block: int = 25):
    if not len(a):
        return None
    blk = (keys - Y0) // block
    ub, inv = np.unique(blk, return_inverse=True)
    rng, vals = np.random.default_rng(seed), []
    for _ in range(boot):
        w = np.bincount(rng.integers(0, len(ub), len(ub)), minlength=len(ub))[inv]
        if w.sum():
            vals.append(float((w * a).sum() / w.sum()))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def offsets(span, draws: int, seed: int = 0, gap: int = 11) -> list[int]:
    n = span[1] - span[0] + 1
    return [int(k) for k in np.random.default_rng(seed).integers(gap, n - gap, draws)]


def p_two_sided(obs: float, null: list[float]) -> float:
    return (1 + sum(1 for v in null if abs(v) >= abs(obs))) / (1 + len(null))
