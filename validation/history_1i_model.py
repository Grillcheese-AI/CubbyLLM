"""validation/history_1i_model.py -- order 0134, step 1i: the forecasts, fixed before the read.

**Year links** (A in a lag window -> B in year t, at B's place):
- A row is a B place and a year t that B covers, with B's own past (its event rate over the covered years in
  t-10 .. t-1, at least 6 of them) and its era's base rate (B's rate at that place over the covered years of t's
  era before t; with fewer than 5 of them, the last 5-50 covered years before t, any era). Both use only years
  before t.
- A's window is covered when, in every lag year, at least one of A's places for B's place covers it. It holds an
  event when one of them has one. A row whose window is not covered is dropped.
- The baseline is a logistic model of B on (own past, era rate). The link adds A's window. Both are fitted on the
  learning rows only (B's place not held out, t before the pair's cut), with a ridge of 1e-4. The link's p is the
  likelihood-ratio test of A's term (1 df).
- Scored rows: held-out places (every year) and the years from the cut on. Brier skill = 1 - Brier(link) /
  Brier(baseline) there.

**Era links** (A's era rate at place p in era e -> B's era rate in era e + lag):
- An era rate needs at least 10 covered years in the era. The baseline is a least-squares fit of B's rate in
  e + lag on B's rate in e and the mean of B's rates over places in e. The link adds A's rate in e. Its p is the
  F test of A's term.
- Learning transitions: those into eras that start before 1600, at places not held out. At least 8 of them are
  needed to fit (four parameters and some left over), else the era pair is not tried.
- Skill = 1 - SSE(link) / SSE(baseline) on the scored transitions.
"""
from __future__ import annotations

import math

import numpy as np

__wiring__ = "STANDALONE"

ERAS = [(1, 899), (900, 1399), (1400, 1599), (1600, 1799), (1800, 1899), (1900, 1999)]      # the manifest's
RATE_ERAS = [(-10 ** 4, 0)] + ERAS + [(2000, 10 ** 4)]      # for the era base rate of a year link only
WINDOWS = {"short": (0, 1, 2), "long": tuple(range(3, 11))}
RIDGE, ERA_MIN_YEARS, ERA_MIN_LEARN = 1e-4, 10, 8


def era_start(t: int) -> int:
    return next(a for a, b in RATE_ERAS if a <= t <= b)


def a_window(src: list[tuple[set, set]], t: int, lags) -> int | None:
    ev = 0
    for lag in lags:
        y = t - lag
        if not any(y in c for _, c in src):
            return None
        ev |= any(y in e for e, _ in src)
    return int(ev)


def b_rows(ev_b: set, cov_b: set) -> list[tuple[int, float, float, int]]:
    """(t, own past, era rate, outcome) for every year B covers with enough past."""
    out, ys = [], sorted(cov_b)
    for i, t in enumerate(ys):
        past = [y for y in range(t - 10, t) if y in cov_b]
        if len(past) < 6:
            continue
        own = sum(y in ev_b for y in past) / len(past)
        lo = era_start(t)
        era = [y for y in ys[max(0, i - 400):i] if y >= lo]
        if len(era) < 5:
            era = ys[max(0, i - 50):i]
        if len(era) < 5:
            continue
        out.append((t, own, sum(y in ev_b for y in era) / len(era), int(t in ev_b)))
    return out


def fit_logit(x: np.ndarray, y: np.ndarray, ridge: float = RIDGE, it: int = 50) -> np.ndarray:
    w = np.zeros(x.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-np.clip(x @ w, -30, 30)))
        g = x.T @ (y - p) - ridge * w
        h = (x * (p * (1 - p))[:, None]).T @ x + ridge * np.eye(len(w))
        step = np.linalg.solve(h, g)
        w += step
        if np.abs(step).max() < 1e-8:
            break
    return w


def loglik(x, y, w) -> float:
    p = np.clip(1 / (1 + np.exp(-np.clip(x @ w, -30, 30))), 1e-12, 1 - 1e-12)
    return float((y * np.log(p) + (1 - y) * np.log(1 - p)).sum())


def chi2_1_sf(stat: float) -> float:
    return math.erfc(math.sqrt(max(stat, 0.0) / 2))


def skill(f, b, o) -> float | None:
    if len(o) == 0:
        return None
    sb = float(((b - o) ** 2).sum())
    return None if sb == 0 else 1.0 - float(((f - o) ** 2).sum()) / sb


def year_link(rows: dict) -> dict:
    """``rows``: arrays own, era, a, y, learn (bool), block. Returns the learned p, sign and the scored read."""
    own, era, a, y, learn = rows["own"], rows["era"], rows["a"], rows["y"], rows["learn"]
    x0 = np.column_stack([np.ones(len(y)), own, era])
    x1 = np.column_stack([x0, a])
    out = {"n_learn": int(learn.sum()), "n_scored": int((~learn).sum())}
    if out["n_learn"] < 10 or a[learn].min() == a[learn].max() or y[learn].min() == y[learn].max():
        return {**out, "p": 1.0, "sign": 0, "skill": None, "events_in_window": 0, "fit": False}
    w0, w1 = fit_logit(x0[learn], y[learn]), fit_logit(x1[learn], y[learn])
    stat = 2 * (loglik(x1[learn], y[learn], w1) - loglik(x0[learn], y[learn], w0))
    sc = ~learn
    f = 1 / (1 + np.exp(-np.clip(x1[sc] @ w1, -30, 30)))
    b = 1 / (1 + np.exp(-np.clip(x0[sc] @ w0, -30, 30)))
    hit = (a[sc] == 1)
    seen = float(np.mean(y[sc][hit] - b[hit])) if hit.any() else 0.0
    return {**out, "fit": True, "p": chi2_1_sf(stat), "sign": int(np.sign(w1[-1])), "coef": float(w1[-1]),
            "skill": skill(f, b, y[sc]), "events_in_window": int((hit & (y[sc] == 1)).sum()),
            "scored_sign": int(np.sign(seen)), "f": f, "b": b, "o": y[sc], "block": rows["block"][sc]}


def block_low(f, b, o, block, boot: int, seed: int = 0) -> float | None:
    if len(o) == 0:
        return None
    blocks = np.unique(block)
    idx = [np.flatnonzero(block == u) for u in blocks]
    rng, vals = np.random.default_rng(seed), []
    for _ in range(boot):
        pick = np.concatenate([idx[j] for j in rng.integers(0, len(blocks), len(blocks))])
        s = skill(f[pick], b[pick], o[pick])
        if s is not None:
            vals.append(s)
    return float(np.percentile(vals, 2.5)) if vals else None


def shift(src: list[tuple[set, set]], k: int) -> list[tuple[set, set]]:
    """Each A place's events and covered years moved k years round its own covered span."""
    out = []
    for e, c in src:
        if not c:
            out.append((e, c))
            continue
        lo, n = min(c), max(c) - min(c) + 1
        mv = lambda s: {lo + (y - lo + k) % n for y in s}  # noqa: E731
        out.append((mv(e), mv(c)))
    return out


def era_rate(ev: set, cov: set, e: int) -> float | None:
    a, b = ERAS[e]
    ys = [y for y in cov if a <= y <= b]
    return sum(y in ev for y in ys) / len(ys) if len(ys) >= ERA_MIN_YEARS else None


def ols_sse(x, y) -> tuple[float, np.ndarray]:
    w, *_ = np.linalg.lstsq(x, y, rcond=None)
    return float(((x @ w - y) ** 2).sum()), w


def f_sf(f: float, d1: int, d2: int) -> float:
    from scipy.stats import f as fdist
    return float(fdist.sf(max(f, 0.0), d1, d2))


def era_link(tr: dict) -> dict:
    """``tr``: arrays b0 (B in e), m (B's mean over places in e), a (A in e), y (B in e + lag), learn, block."""
    b0, m, a, y, learn = tr["b0"], tr["m"], tr["a"], tr["y"], tr["learn"]
    out = {"n_learn": int(learn.sum()), "n_scored": int((~learn).sum()),
           "scored_with_event": int(((~learn) & (y > 0)).sum())}
    if out["n_learn"] < ERA_MIN_LEARN:
        return {**out, "fit": False, "why": f"under {ERA_MIN_LEARN} learning transitions"}
    x0 = np.column_stack([np.ones(len(y)), b0, m])
    x1 = np.column_stack([x0, a])
    s0, w0 = ols_sse(x0[learn], y[learn])
    s1, w1 = ols_sse(x1[learn], y[learn])
    d2 = out["n_learn"] - 4
    p = 1.0 if d2 <= 0 or s1 <= 0 else f_sf((s0 - s1) / (s1 / d2), 1, d2)
    sc = ~learn
    f, b = x1[sc] @ w1, x0[sc] @ w0
    seen = float(np.mean((y[sc] - b) * np.sign(a[sc] - a[sc].mean()))) if sc.any() else 0.0
    return {**out, "fit": True, "p": p, "sign": int(np.sign(w1[-1])), "scored_sign": int(np.sign(seen)),
            "skill": skill(f, b, y[sc]), "f": f, "b": b, "o": y[sc], "block": tr["block"][sc]}
