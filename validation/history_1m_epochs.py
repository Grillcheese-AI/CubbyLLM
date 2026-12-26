"""validation/history_1m_epochs.py -- step 1m's method, 1l's in months (order 0134, Build 4q): each shock's effect,
the shared-offset permutation, country blocks, and the wrong place.

- **A shock's effect:** the mean of B' over its window minus its mean over the baseline, each needing enough months
  with values (window 2, baseline 4; the negative control's 3-month pre-window needs 2 of 3, its 6-month baseline 4).
- **The composite:** the mean over shocks, each once.
- **p:** every shock of the test moves by one shared offset k months, circularly within its part's valid start
  months (a part's span less its baseline and window). k is drawn from 12 to the shortest span less 12 and taken
  modulo each span. The clean-baseline rule is applied again to the moved shocks, against every other shock where
  it stands. 10,000 draws, seed 0, two-sided: (1 + the draws at least as far from 0) / 10,001.
- **Interval:** the shocks' countries resampled (1,000, seed 0); the 2.5th and 97.5th percentiles.
- **The wrong place:** for a shock in country c at month s, the country c' at least 3,000 km away (centroids), not
  hit in s-6 to s+6, whose mean raw B1 over s-12 to s-1 (at least 6 months) is nearest c's; its effect is read the
  same way. A shock with no such country, or no B1 before it, has none (counted).

Wired: STANDALONE (``exp_history_0134_1m.py``).
"""
from __future__ import annotations

import math

import numpy as np

from history_1m_series import M0

__wiring__ = "STANDALONE"

DRAWS, BLOCKS, SEED = 10_000, 1_000, 0


def effects(b: np.ndarray, ci: np.ndarray, s: np.ndarray, win: tuple[int, int], base: tuple[int, int],
            need: tuple[int, int]) -> np.ndarray:
    """Each shock's effect (NaN where its window or baseline lacks months). ``s`` are absolute months."""
    def mean(lo, hi, k):
        offs = np.arange(lo, hi + 1)
        t = s[:, None] - M0 + offs[None, :]
        ok = (t >= 0) & (t < b.shape[1])
        v = np.where(ok, b[ci[:, None], np.clip(t, 0, b.shape[1] - 1)], np.nan)
        n = np.isfinite(v).sum(axis=1)
        with np.errstate(all="ignore"):
            m = np.nansum(v, axis=1) / np.where(n > 0, n, 1)
        return np.where(n >= k, m, np.nan)
    return mean(*win, need[0]) - mean(*base, need[1])


def clean_mask(ci: np.ndarray, s: np.ndarray, others: np.ndarray, n_c: int, n_m: int, back: int) -> np.ndarray:
    """True where no other shock (the moved ones and ``others``, a [country, month] count) started in s-back..s."""
    p = others.copy()
    t = s - M0
    inside = (t >= 0) & (t < n_m)
    np.add.at(p, (ci[inside], t[inside]), 1)
    cs = np.concatenate([np.zeros((n_c, 1)), np.cumsum(p, axis=1)], axis=1)
    hi = np.clip(t + 1, 0, n_m)
    lo = np.clip(t - back, 0, n_m)
    return (cs[ci, hi] - cs[ci, lo]) == 1


def test(b, groups, win, base, need, others, back, n_c, rng_seed=SEED, draws=DRAWS):
    """``groups``: [(ci, s, lo, hi, idx)] with valid start months [lo, hi] each and the shocks' own indices. Returns
    the observed statistic, its per-shock effects, countries and indices, and the permutation p."""
    def stat(shift):
        es, cs, ix = [], [], []
        for ci, s, lo, hi, idx in groups:
            L = hi - lo + 1
            s2 = lo + (s - lo + shift) % L if shift else s
            ok = clean_mask(ci, s2, others, n_c, b.shape[1], back)
            es.append(effects(b, ci[ok], s2[ok], win, base, need))
            cs.append(ci[ok])
            ix.append(idx[ok])
        e, c, i = np.concatenate(es), np.concatenate(cs), np.concatenate(ix)
        f = np.isfinite(e)
        return (float(e[f].mean()) if f.any() else math.nan), e[f], c[f], i[f]
    obs, e, c, i = stat(0)
    if not math.isfinite(obs):
        return {"n": 0}
    shortest = min(hi - lo + 1 for _ci, _s, lo, hi, _i in groups)
    rng = np.random.default_rng(rng_seed)
    far = 0
    for k in rng.integers(12, max(13, shortest - 11), size=draws):
        v = stat(int(k))[0]
        far += math.isfinite(v) and abs(v) >= abs(obs)
    return {"effect": obs, "n": int(len(e)), "countries": int(len(set(c.tolist()))),
            "p": (1 + far) / (draws + 1), "interval": blocks(e, c), "_e": e, "_c": c, "_i": i}


def blocks(e: np.ndarray, c: np.ndarray, n: int = BLOCKS, seed: int = SEED) -> list[float]:
    rng = np.random.default_rng(seed)
    keys = np.unique(c)
    by = {k: e[c == k] for k in keys}
    vals = []
    for _ in range(n):
        pick = rng.choice(keys, size=len(keys), replace=True)
        vals.append(float(np.concatenate([by[k] for k in pick]).mean()))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def km(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(min(1.0, h)))


def wrong_place(ci, s, raw_b1, hit, has_b, at, min_km=3000.0):
    """The far country of similar size for each shock (index, or -1)."""
    out = np.full(len(ci), -1)
    n_m = raw_b1.shape[1]
    for i, (c, m) in enumerate(zip(ci.tolist(), s.tolist())):
        t = m - M0
        if t - 12 < 0 or at[c] is None:
            continue
        prior = raw_b1[:, max(0, t - 12):t]
        n_ok = np.isfinite(prior).sum(axis=1)
        if n_ok[c] < 6:
            continue
        with np.errstate(all="ignore"):
            size = np.nansum(prior, axis=1) / np.where(n_ok > 0, n_ok, 1)
        best, gap = -1, math.inf
        for j in range(len(at)):
            if j == c or at[j] is None or n_ok[j] < 6 or not has_b[j, max(0, t - 6):min(n_m, t + 7)].any():
                continue
            if hit[j, max(0, t - 6):min(n_m, t + 7)].any() or km(at[c], at[j]) < min_km:
                continue
            d = abs(size[j] - size[c])
            if d < gap:
                best, gap = j, d
        out[i] = best
    return out
