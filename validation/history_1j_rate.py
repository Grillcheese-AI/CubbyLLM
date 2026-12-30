"""validation/history_1j_rate.py -- order 0134, step 1j: superposed epochs as a stratified rate ratio (Build 4n,
approved by Cowork 2026-12-23, 11:43).

- **Rows:** a B place and a year t with B's 10-year baseline (at least 6 of t-10 .. t-1 covered) and A's window
  covered (every lag year covered at one of A's places for B's place). In the window if A has an event in a lag
  year, outside if not.
- **Strata:** B's place x era (1-899, then 1h's eras; before 1 and after 1999 their own) x B's own past rate in 3
  bins. The bins' edges are the tertiles of the own past rate over the learning rows (fixed in the manifest):
  bin 0 <= e1 < bin 1 <= e2 < bin 2.
- **Measure:** the Mantel-Haenszel rate ratio, sum(a T0 / T) / sum(b T1 / T) over strata (a, b: B events in and
  outside the window; T1, T0: rows in and outside; T = T1 + T0).
- **p:** every A place's events and covered years shifted circularly within its own covered span by one offset k
  shared by all A places (k drawn from 11-999, redrawn until k mod n lies in [11, n - 11] at every A place whose span
  n is at least 22), 1,000 draws, seed 0; two-sided on log RR: (1 + draws with |log RR| >= |observed|) / 1,001.
- **Interval:** 25-year blocks of years, pooled over places, resampled 1,000 times (seed 0); 2.5th and 97.5th
  percentiles of the ratio.
"""
from __future__ import annotations

import numpy as np

__wiring__ = "STANDALONE"

Y0, Y1 = -600, 2030
N = Y1 - Y0 + 1
ERA_EDGES = [1, 900, 1400, 1600, 1800, 1900, 2000]   # era code = number of edges <= t
DRAWS, BOOT, BLOCK, SEED, MIN_K = 1000, 1000, 25, 0, 11


def arr(years) -> np.ndarray:
    a = np.zeros(N, bool)
    idx = [y - Y0 for y in years if Y0 <= y <= Y1]
    a[idx] = True
    return a


class APlace:
    def __init__(self, ev: set, cov: set):
        self.ev, self.cov = arr(ev), arr(cov)
        c = np.flatnonzero(self.cov)
        self.lo, self.n = (int(c[0]), int(c[-1] - c[0] + 1)) if len(c) else (0, 0)

    def shifted(self, k: int) -> tuple[np.ndarray, np.ndarray]:
        if not self.n:
            return self.ev, self.cov
        ev, cov = self.ev.copy(), self.cov.copy()
        s = slice(self.lo, self.lo + self.n)
        ev[s], cov[s] = np.roll(self.ev[s], k), np.roll(self.cov[s], k)
        return ev, cov


def window(srcs: list[tuple[np.ndarray, np.ndarray]], lags) -> tuple[np.ndarray, np.ndarray]:
    cov = np.logical_or.reduce([c for _, c in srcs])
    ev = np.logical_or.reduce([e for e, _ in srcs])
    wc, we = np.ones(N, bool), np.zeros(N, bool)
    for lag in lags:
        c, e = np.zeros(N, bool), np.zeros(N, bool)
        c[lag:], e[lag:] = cov[:N - lag], ev[:N - lag]
        wc &= c
        we |= e
    return wc, we


def b_rows(ev: set, cov: set) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(t index, own past rate, outcome) for the years B covers with at least 6 of the 10 before covered."""
    e, c = arr(ev).astype(int), arr(cov).astype(int)
    ce, cc = np.concatenate([[0], np.cumsum(e)]), np.concatenate([[0], np.cumsum(c)])
    t = np.flatnonzero(c)
    t = t[t >= 10]
    past_c, past_e = cc[t] - cc[t - 10], ce[t] - ce[t - 10]
    keep = past_c >= 6
    t = t[keep]
    return t, past_e[keep] / past_c[keep], e[t]


def era_code(t_idx: np.ndarray) -> np.ndarray:
    return np.searchsorted(np.array(ERA_EDGES) - Y0, t_idx, side="right")


def bins(own: np.ndarray, edges: tuple[float, float]) -> np.ndarray:
    return (own > edges[0]).astype(int) + (own > edges[1]).astype(int)


def mh(strata: np.ndarray, x: np.ndarray, y: np.ndarray, m: int, w: np.ndarray | None = None) -> float | None:
    """The MH rate ratio over rows (x: in window, y: B event), strata coded 0..m-1, rows weighted by w."""
    w = np.ones(len(y)) if w is None else w
    a = np.bincount(strata, w * x * y, m)
    t1 = np.bincount(strata, w * x, m)
    b = np.bincount(strata, w * (1 - x) * y, m)
    t0 = np.bincount(strata, w * (1 - x), m)
    t = t1 + t0
    ok = t > 0
    num, den = float((a[ok] * t0[ok] / t[ok]).sum()), float((b[ok] * t1[ok] / t[ok]).sum())
    if den == 0:
        return None if num == 0 else float("inf")
    return num / den


def draw_offsets(spans: list[int], draws: int = DRAWS, seed: int = SEED) -> list[int]:
    rng, out = np.random.default_rng(seed), []
    while len(out) < draws:
        for _ in range(100):
            k = int(rng.integers(MIN_K, 1000))
            if all(MIN_K <= k % n <= n - MIN_K for n in spans if n >= 2 * MIN_K):
                break
        out.append(k)
    return out


def p_two_sided(obs: float | None, null: list[float | None]) -> float:
    if obs is None or obs in (0.0, float("inf")):
        return 1.0
    lo = abs(np.log(obs))
    hits = sum(1 for r in null if r is not None and (r in (0.0, float("inf")) or abs(np.log(r)) >= lo))
    return (1 + hits) / (1 + len(null))


def interval(strata, x, y, t_idx, m, boot: int = BOOT, seed: int = SEED) -> tuple[float, float] | None:
    blocks = (t_idx // BLOCK).astype(int)
    ub, inv = np.unique(blocks, return_inverse=True)
    rng, vals = np.random.default_rng(seed), []
    for _ in range(boot):
        mult = np.bincount(rng.integers(0, len(ub), len(ub)), minlength=len(ub))
        r = mh(strata, x, y, m, mult[inv].astype(float))
        if r is not None:
            vals.append(min(r, 1e9))      # an infinite ratio (no B outside) counts as very large
    if not vals:
        return None
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))
