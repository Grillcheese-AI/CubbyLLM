"""validation/history_1j_tests.py -- order 0134, step 1j: the world the tests are read in (events with Mitchell's
spliced series, the place tables, the held-out units of 1i's manifest) and one test's rows (history_1j_rate's rules).

    cx = Context(base, manifest_1i)
    t = Test(cx, "eruption", "cold", (0, 1, 2), cut=1800)
    mask, x = t.state()          # A as observed; t.state(k) with A shifted by k years
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))

import history_1i_beside as Bs  # noqa: E402
import history_1i_events as E  # noqa: E402
import history_1i_manifest as M  # noqa: E402
import history_1j_rate as R  # noqa: E402
import history_1j_splice as S  # noqa: E402

__wiring__ = "STANDALONE"

WINDOWS = {"short": (0, 1, 2), "long": tuple(range(3, 11))}
N_ERA = len(R.ERA_EDGES) + 1


class Context:
    def __init__(self, base: pathlib.Path, man1i: dict):
        self.series, self.splices = S.series(base, M.SERIES)
        self.ev = E.load(base, self.series)
        self.ev["earthquake"] = Bs.earthquakes(base)
        self.P = E.Places()
        held = man1i["held_out"]["by_unit"]
        self.held = {"country": {n for g in held["country"] for n in g}, "brecke": set(held["brecke_region"]),
                     "pages": set(held["pages2k_region"]), "nada": set(held["nada_region"]), "world": set()}
        names = sorted(set(self.P.pt) | {p for k in E.COUNTRY_KINDS for p in self.ev[k]})
        self.group = {n: "+".join(g) for g in M.units(names) for n in g}
        self._a: dict = {}
        self._b: dict = {}

    def a_places(self, kind: str) -> dict[str, R.APlace]:
        if kind not in self._a:
            self._a[kind] = {p: R.APlace(*v) for p, v in self.ev[kind].items()}
        return self._a[kind]

    def b_rows(self, kind: str, q: str):
        if (kind, q) not in self._b:
            self._b[(kind, q)] = R.b_rows(*self.ev[kind][q])
        return self._b[(kind, q)]

    def is_held(self, kind: str, q: str) -> bool:
        return q in self.held[self.P.unit(kind, q)]


class Test:
    def __init__(self, cx: Context, ka: str, kb: str, lags, cut: int, sources=None, places=None):
        """``sources(q)``: A's places for B's place q (default the place tables, as 1i-1j); ``places``: B's places
        to read (default all of B's). 1k passes both, and a cut below every year, so nothing is learned."""
        self.cx, self.ka, self.lags = cx, ka, tuple(lags)
        sources = sources or (lambda q: cx.P.sources(ka, cx.ev[ka], kb, q))
        self.aplaces = cx.a_places(ka)
        tuples, cols = {}, {c: [] for c in ("t", "own", "y", "learn", "place", "tup")}
        wanted, places = (places if places is not None else cx.ev[kb]), []
        for q in sorted(wanted):
            srcs = tuple(sources(q))
            if not srcs:
                continue
            t, own, y = cx.b_rows(kb, q)
            if not len(t):
                continue
            tid = tuples.setdefault(srcs, len(tuples))
            held = cx.is_held(kb, q)
            places.append(q)
            for c, v in (("t", t), ("own", own), ("y", y), ("learn", (~np.full(len(t), held)) & (t + R.Y0 < cut)),
                         ("place", np.full(len(t), len(places) - 1)), ("tup", np.full(len(t), tid))):
                cols[c].append(v)
        self.places, self.tuples = places, list(tuples)
        cat = {c: (np.concatenate(v) if v else np.zeros(0, int)) for c, v in cols.items()}
        self.t, self.own, self.y = cat["t"].astype(int), cat["own"].astype(float), cat["y"].astype(float)
        self.learn, self.place, self.tup = cat["learn"].astype(bool), cat["place"].astype(int), cat["tup"].astype(int)
        self.era = R.era_code(self.t)
        self.rows_of = [np.flatnonzero(self.tup == i) for i in range(len(self.tuples))]
        self.m = max(1, len(places)) * N_ERA * 3

    def spans(self) -> list[int]:
        return [a.n for a in self.aplaces.values()]

    def state(self, k: int | None = None) -> tuple[np.ndarray, np.ndarray]:
        arrays = {p: ((a.ev, a.cov) if k is None else a.shifted(k)) for p, a in self.aplaces.items()}
        mask, x = np.zeros(len(self.t), bool), np.zeros(len(self.t), float)
        for i, srcs in enumerate(self.tuples):
            wc, we = R.window([arrays[p] for p in srcs], self.lags)
            r = self.rows_of[i]
            mask[r], x[r] = wc[self.t[r]], we[self.t[r]]
        return mask, x

    def strata(self, edges) -> np.ndarray:
        return (self.place * N_ERA + self.era) * 3 + R.bins(self.own, edges)

    def edges(self, mask: np.ndarray) -> tuple[float, float]:
        sel = self.learn & mask
        if not sel.any():
            return (0.0, 0.0)
        q1, q2 = np.quantile(self.own[sel], [1 / 3, 2 / 3])
        return float(q1), float(q2)

    def rr(self, sel: np.ndarray, x: np.ndarray, edges) -> float | None:
        if not sel.any():
            return None
        return R.mh(self.strata(edges)[sel], x[sel], self.y[sel], self.m)
