"""cubbyllm/cascades/mine.py -- learned links (order 0134, step 1): from the events reported before a cutoff (the end
of 2023), the pairs where B follows A within L days and D km more often than B's base rate in that place and season.

- **Candidates:** A is a root kind in a country (``cameo:14`` in ``UP``); B is a root kind in the same country, within
  ``KMS`` of A's place (``None``: anywhere in it) and ``LAGS`` days after it. Cross-border links are not mined here.
- **Data:** happenings with at least ``MIN_SOURCES`` sources (a link needs independent sources), reported before the
  cutoff, whose windows closed before it. At most ``SAMPLE`` A happenings a pattern, evenly spread over time.
- **The search** is the one ``Frame.outcome`` runs (1 <= lag <= L, within D km of A's place, B in A's country), from
  A's place and day and from the control windows ``record.control_shifts`` names, so a mined link's rate and base rate
  are read the way its record will be.
- **Kept** when, over the sampled A happenings: ``p - b >= MIN_GAP`` and ``z >= Z_MIN`` (one-sided, against the base
  rate b), at least ``MIN_EPISODES`` distinct episodes (followed A happenings, one per ISO week and region), and
  at least ``MIN_HOSTS`` source hosts on each side. Of a pair's (L, D) variants, the one with the largest z.
- **Past the burst baseline** (step 1b, ``burst=True``; off, step 1's links are unchanged): B's rate after a happening
  of *any* kind in A's country (``SAMPLE`` of them, evenly spread, windows closed before the cutoff), shrunk as the
  base rate is, (k + 1/2) / (n + 1). A link is kept only past it too, by the same rules (gap >= ``MIN_GAP``, z >=
  ``Z_MIN`` against it): A's kind must carry something "a happening was reported here" does not (news comes in
  bursts; ``validation/cascades_burst_check_0134.py`` found it explained half the gap of 70% of step 1's links).

No external model writes a link: counts, distances and days.

Wired: STANDALONE (``validation/exp_cascades_0134.py``).
"""
from __future__ import annotations

import datetime as dt
import math

import numpy as np

from .event import date_of, day_of
from .frame import Frame
from .link import Link, Pattern, Relation
from .record import control_shifts

__wiring__ = "STANDALONE"

LAGS = (7, 30)
KMS = (100.0, 500.0, None)
MIN_SOURCES = 2
MIN_A = 30
SAMPLE = 200
MIN_EPISODES = 10
MIN_GAP = 0.05
Z_MIN = 3.5
MIN_HOSTS = 2
FAR = 10 ** 6


def root_of(h) -> str:
    return h.levels[-1]


def _sample(ix: np.ndarray, n: int) -> np.ndarray:
    return ix if len(ix) <= n else ix[np.linspace(0, len(ix) - 1, n).round().astype(int)]


class Miner:
    def __init__(self, frame: Frame, cutoff: dt.datetime, burst: bool = False) -> None:
        self.f, self.cut_day, self.burst = frame, day_of(cutoff), burst
        self.kinds = frame.roots                                          # B kinds: the root kinds, by root id
        self.root = frame.root_id
        self.shifts = tuple(sorted({s for L in LAGS for s in control_shifts(L)}))
        self._any: dict[str, tuple] = {}

    def any_rate(self, country: str) -> tuple[np.ndarray, int]:
        """(B followed [nL, nD, nK], n) over ``SAMPLE`` happenings of any kind in ``country``, windows closed."""
        if country not in self._any:
            every = self.f.in_country(country, -(1 << 30), 1 << 30)
            every = _sample(every[self.f.day[every].astype(np.int64) + max(LAGS) < self.cut_day], SAMPLE)
            hit = np.zeros((len(LAGS), len(KMS), len(self.kinds)))
            for i in every:
                minlag = self.search(self.f.h[i], 0)[0]
                for li, L in enumerate(LAGS):
                    hit[li] += minlag <= L
            self._any[country] = (hit, len(every))
        return self._any[country]

    def search(self, a, shift: int) -> tuple[np.ndarray, np.ndarray]:
        """(min lag, the B at it) per (D, B kind) from ``a``'s place, ``shift`` days back; FAR / -1 when none."""
        start = a.day - shift
        js = self.f.in_country(a.country, start + 1, start + max(LAGS))
        js = js[js != a.idx]
        minlag = np.full((len(KMS), len(self.kinds)), FAR, dtype=np.int64)
        arg = np.full((len(KMS), len(self.kinds)), -1, dtype=np.int64)
        if not len(js):
            return minlag, arg
        lag, d, k = self.f.day[js] - start, self.f.km_from(a, js), self.root[js]
        order = np.argsort(lag, kind="stable")
        for di, D in enumerate(KMS):
            o = order if D is None else order[d[order] <= D]
            if not len(o):
                continue
            kk, first = np.unique(k[o], return_index=True)      # the first of each kind in lag order is its min lag
            minlag[di, kk], arg[di, kk] = lag[o][first], js[o][first]
        return minlag, arg

    def patterns(self) -> dict[tuple[str, str], np.ndarray]:
        f = self.f
        ok = (f.day.astype(np.int64) + max(LAGS) < self.cut_day) & (f.n_sources >= MIN_SOURCES)
        perm, _, seg = f.by_root_country
        out = {}
        for (r, c), (s, e) in sorted(seg.items()):
            country = f.names["country"][c]
            if not country or e - s < MIN_A:
                continue
            ix = perm[s:e]
            ix = np.sort(ix[ok[ix]])
            if len(ix) >= MIN_A:
                out[(self.kinds[r], country)] = ix
        return out

    def mine_pattern(self, ka: str, country: str, ix: np.ndarray) -> list[Link]:
        a_ix = _sample(ix, SAMPLE)
        nA, nD, nK = len(a_ix), len(KMS), len(self.kinds)
        main = np.empty((nA, nD, nK), dtype=np.int64); arg = np.empty_like(main)
        ctrl = np.empty((nA, len(self.shifts), nD, nK), dtype=np.int64)
        cov = np.zeros((nA, len(self.shifts)), dtype=bool)                  # windows inside the data
        for r, i in enumerate(a_ix):
            a = self.f.h[i]
            main[r], arg[r] = self.search(a, 0)
            for s, sh in enumerate(self.shifts):
                cov[r, s] = self.f.covered(a, sh)
                ctrl[r, s] = self.search(a, sh)[0] if cov[r, s] else FAR
        best: dict[str, tuple] = {}
        for L in LAGS:
            sidx = [self.shifts.index(s) for s in control_shifts(L)]
            hit = main <= L                                                    # (nA, nD, nK)
            chit = (ctrl[:, sidx] <= L).sum(axis=1)                            # (nA, nD, nK)
            n_ctrl = int(cov[:, sidx].sum())
            for di, D in enumerate(KMS):
                for kb in range(nK):
                    rows = np.nonzero(hit[:, di, kb])[0]
                    k, n = len(rows), nA
                    kc, nc = int(chit[:, di, kb].sum()), n_ctrl
                    p, b = k / n, (kc + 0.5) / (nc + 1.0)
                    z = (p - b) / math.sqrt(b * (1 - b) / n)
                    if p - b < MIN_GAP or z < Z_MIN:
                        continue
                    z_any = q_any = None
                    if self.burst:
                        ahit, an = self.any_rate(country)
                        q_any = (ahit[LAGS.index(L), di, kb] + 0.5) / (an + 1.0)
                        z_any = (p - q_any) / math.sqrt(q_any * (1 - q_any) / n)
                        if p - q_any < MIN_GAP or z_any < Z_MIN:
                            continue
                    hs = [self.f.h[a_ix[r]] for r in rows]
                    bs = [self.f.h[arg[r, di, kb]] for r in rows]
                    episodes = len({(date_of(h.day).isocalendar()[:2], h.region) for h in hs})
                    if episodes < MIN_EPISODES:
                        continue
                    if len(set().union(*[h.hosts for h in hs])) < MIN_HOSTS or \
                            len(set().union(*[h.hosts for h in bs])) < MIN_HOSTS:
                        continue
                    lags = main[rows, di, kb]
                    dists = np.array([self.f.km_from(h, np.array([bb.idx]))[0] for h, bb in zip(hs, bs)])
                    kb_name = self.kinds[kb]
                    if kb_name not in best or z > best[kb_name][0]:
                        best[kb_name] = (z, L, D, p, b, episodes, lags, dists, q_any, z_any)
        out = []
        for kb_name, (z, L, D, p, b, episodes, lags, dists, q_any, z_any) in sorted(best.items()):
            rec = {"z": round(z, 2), "sampled": nA}
            if q_any is not None:
                rec.update(p_any=round(float(q_any), 4), z_any=round(float(z_any), 2))
            q = lambda v: tuple(round(float(x), 1) for x in np.percentile(v, (25, 50, 75)))
            out.append(Link(id=f"learned:{ka}@{country}->{kb_name}:{L}d:{'any' if D is None else int(D)}km",
                            origin="learned", a=Pattern((ka,), place=country), b=Pattern((kb_name,)),
                            rel=Relation(same_place="country"), lag=L, km=D,
                            direction="harm" if kb_name.split(":")[1] >= "10" else "good",
                            whom=f"people in {country}", p=round(p, 4), base=round(b, 4), episodes=episodes,
                            lags=q(lags), dists=q(dists), record=rec))
        return out

    def mine(self, log=None) -> list[Link]:
        links = []
        pats = self.patterns()
        for n, ((ka, c), ix) in enumerate(sorted(pats.items())):
            links += self.mine_pattern(ka, c, ix)
            if log and n % 50 == 0:
                log(f"mine: {n}/{len(pats)} patterns, {len(links)} links")
        return links


def learn(store, cutoff: dt.datetime, first_day: int | None = None, log=None, burst: bool = False) -> list[Link]:
    """The links learned from what ``store`` holds reported before ``cutoff`` (nothing after it is read); ``burst``:
    step 1b's rule, kept only past the burst baseline too."""
    return Miner(Frame.from_store(store, cutoff, MIN_SOURCES, first_day), cutoff, burst).mine(log)
