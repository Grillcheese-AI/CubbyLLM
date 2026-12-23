"""validation/history_1l_prices.py -- order 0134, step 1l: leads 2 and 3 as continuous price changes (Build 4p,
approved by Cowork 2026-12-23, 12:25). "Leads on data read before" only: these records were read in 1k.

- B: a market's yearly price change, log(price / the median of the 10 years before, at least 6 with values), per
  grain series (Allen-Unger, Clark and Mitchell rows out); the market's value is the median over its series.
- A's window: 1j's rule (every lag year covered at the market's A place; in the window if A has an event in one).
- Statistic: for each market, the mean of B in A's window minus the mean outside it; averaged over the markets
  holding both, weighted by their rows. p: 1j's shared offset on A; interval: 25-year blocks pooled over markets.
"""
from __future__ import annotations

import math
import pathlib
import statistics
import sys
from collections import defaultdict

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1j_rate as R  # noqa: E402
import history_1k_records as K  # noqa: E402

__wiring__ = "STANDALONE"


def changes(base: pathlib.Path) -> tuple[dict[str, dict[int, float]], dict]:
    series, left_out = K.au_series(base)
    per: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    for (market, _, _), vals in series.items():
        for t, v in vals.items():
            prev = [vals[y] for y in range(t - 10, t) if y in vals]
            if len(prev) < 6 or v <= 0:
                continue
            med = statistics.median(prev)
            if med > 0:
                per[market][t].append(math.log(v / med))
    return {m: {t: statistics.median(v) for t, v in d.items()} for m, d in per.items()}, left_out


class Lead:
    def __init__(self, aplaces: dict[str, R.APlace], b: dict[str, dict[int, float]], markets: list[str], src, lags):
        self.aplaces, self.lags = aplaces, tuple(lags)
        cols = {c: [] for c in ("t", "b", "m", "tup")}
        tuples: dict[tuple, int] = {}
        self.markets = []
        for q in markets:
            s = tuple(p for p in src(q) if p in aplaces)
            if not s or not b.get(q):
                continue
            tid = tuples.setdefault(s, len(tuples))
            self.markets.append(q)
            ys = sorted(y for y in b[q] if R.Y0 <= y <= R.Y1)
            cols["t"] += [y - R.Y0 for y in ys]
            cols["b"] += [b[q][y] for y in ys]
            cols["m"] += [len(self.markets) - 1] * len(ys)
            cols["tup"] += [tid] * len(ys)
        self.t, self.b = np.array(cols["t"], int), np.array(cols["b"], float)
        self.m, self.tup = np.array(cols["m"], int), np.array(cols["tup"], int)
        self.tuples = list(tuples)
        self.rows_of = [np.flatnonzero(self.tup == i) for i in range(len(self.tuples))]

    def spans(self) -> list[int]:
        return [a.n for a in self.aplaces.values()]

    def state(self, k: int | None = None) -> tuple[np.ndarray, np.ndarray]:
        arrays = {p: ((a.ev, a.cov) if k is None else a.shifted(k)) for p, a in self.aplaces.items()}
        mask, x = np.zeros(len(self.t), bool), np.zeros(len(self.t), bool)
        for i, srcs in enumerate(self.tuples):
            wc, we = R.window([arrays[p] for p in srcs], self.lags)
            r = self.rows_of[i]
            mask[r], x[r] = wc[self.t[r]], we[self.t[r]]
        return mask, x

    def gap(self, mask: np.ndarray, x: np.ndarray, w: np.ndarray | None = None) -> float | None:
        w = np.ones(len(self.t)) if w is None else w
        nm = max(1, len(self.markets))
        ins, out = mask & x, mask & ~x
        s_in = np.bincount(self.m[ins], (w * self.b)[ins], nm)
        c_in = np.bincount(self.m[ins], w[ins], nm)
        s_out = np.bincount(self.m[out], (w * self.b)[out], nm)
        c_out = np.bincount(self.m[out], w[out], nm)
        ok = (c_in > 0) & (c_out > 0)
        if not ok.any():
            return None
        n = (c_in + c_out)[ok]
        return float((n * (s_in[ok] / c_in[ok] - s_out[ok] / c_out[ok])).sum() / n.sum())

    def counts(self, mask: np.ndarray, x: np.ndarray) -> dict:
        return {"markets": len(self.markets), "rows": int(mask.sum()), "rows_in_window": int((mask & x).sum()),
                "rows_outside": int((mask & ~x).sum())}

    def interval(self, mask, x, boot: int = 1000, seed: int = 0, block: int = 25):
        blk = self.t // block
        ub, inv = np.unique(blk, return_inverse=True)
        rng, vals = np.random.default_rng(seed), []
        for _ in range(boot):
            w = np.bincount(rng.integers(0, len(ub), len(ub)), minlength=len(ub))[inv].astype(float)
            g = self.gap(mask, x, w)
            if g is not None:
                vals.append(g)
        return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))) if vals else None
