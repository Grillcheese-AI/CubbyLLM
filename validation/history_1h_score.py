"""validation/history_1h_score.py -- order 0134, step 1h: the panel, the walk-forward scores, the line and the
controls, as written in the order before the read (Build 4l with Cowork's rulings; Acceptance, step 1h).

- **The panel**, one shock kind at a time: one row per polity-year t (from 900 to 1999, within the polity's years),
  for the polities that kind's read joins.
  - *x* = a shock of that kind in year t.
  - *y* = an onset (a crisis with decline or collapse present) in (t, t + W], cut at the polity's end. A year whose
    window holds no present onset but an unknown one is left out.
- **The forecast** for a shocked polity-year in era e is the share of shocked polity-years followed by an onset in
  the earlier eras only (no look-ahead). It is scored against era e's own base rate, the share of all its
  polity-years followed by one. The first era is learned from, never scored.
- **The line:** at least 20 shocked polity-years scored, pooled Brier skill of at least 0.05, and the 2.5th
  percentile of a block bootstrap above 0. The bootstrap draws 1,000 resamples of whole clusters (regions), seed 0,
  every resample counted; one whose base Brier score is 0 has no skill and is set aside, as in ``fresh.interval``.
  Then skill above 0 in at least 3 of the 4 eras scored. Kill: pooled skill at or below 0.
- **Shuffled:** each polity's x moved in time by a circular shift (seed 0, 100 draws) and read through the same
  line. Five or more passing draws: "timing not shown".
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__wiring__ = "STANDALONE"

ERAS = ((900, 1399), (1400, 1599), (1600, 1799), (1800, 1899), (1900, 1999))
W, MIN_N, SKILL, ERAS_NEEDED, BOOT, SHUFFLES, SEED = 20, 20, 0.05, 3, 1000, 100, 0


def era_of(t: int) -> int | None:
    for i, (a, b) in enumerate(ERAS):
        if a <= t <= b:
            return i
    return None


@dataclass
class Panel:
    polity: np.ndarray     # int index per row
    cluster: np.ndarray    # int index per row (the region the bootstrap resamples)
    year: np.ndarray
    era: np.ndarray
    x: np.ndarray          # 0/1 shock in year t
    y: np.ndarray          # 0/1 onset within (t, t + W]


def build(polities: dict[str, dict], onsets: dict[str, list[tuple[int, str]]],
          shocks: dict[str, set[int]], cluster_of: dict[str, str], w: int = W) -> tuple[Panel, dict]:
    """``polities``: id -> {start, end}; ``onsets``: id -> [(year, status)]; ``shocks``: id -> shock years for the
    polities this kind's read joins (a polity absent from it is not in the read); ``cluster_of``: id -> region."""
    cols = {k: [] for k in ("polity", "cluster", "year", "era", "x", "y")}
    names, clusters, left_unknown = sorted(shocks), sorted({cluster_of[p] for p in shocks}), 0
    for i, pid in enumerate(names):
        pol = polities[pid]
        on = onsets.get(pid, [])
        for t in range(max(pol["start"], ERAS[0][0]), min(pol["end"], ERAS[-1][1]) + 1):
            hi = min(t + w, pol["end"])
            inside = [s for (yr, s) in on if t < yr <= hi]
            if "present" in inside:
                y = 1
            elif "unknown" in inside:
                left_unknown += 1
                continue
            else:
                y = 0
            for k, v in (("polity", i), ("cluster", clusters.index(cluster_of[pid])), ("year", t),
                         ("era", era_of(t)), ("x", int(t in shocks[pid])), ("y", y)):
                cols[k].append(v)
    panel = Panel(**{k: np.array(v, dtype=int) for k, v in cols.items()})
    return panel, {"polities": len(names), "clusters": clusters, "left_unknown_years": left_unknown}


def firings(p: Panel) -> dict:
    """The scored shocked polity-years: forecast f, era base rate b, outcome o, era and cluster per firing."""
    f, b, o, e, c, pol = [], [], [], [], [], []
    for k in range(1, len(ERAS)):
        prior = (p.era < k) & (p.x == 1)
        here = p.era == k
        sel = here & (p.x == 1)
        if not prior.any() or not sel.any():
            continue
        fk, bk = p.y[prior].mean(), p.y[here].mean()
        n = int(sel.sum())
        f += [fk] * n
        b += [bk] * n
        o += list(p.y[sel])
        e += [k] * n
        c += list(p.cluster[sel])
        pol += list(p.polity[sel])
    a = lambda v, t=float: np.array(v, dtype=t)
    return {"f": a(f), "b": a(b), "o": a(o), "era": a(e, int), "cluster": a(c, int), "polity": a(pol, int)}


def skill(f: np.ndarray, b: np.ndarray, o: np.ndarray) -> float | None:
    if len(o) == 0:
        return None
    bs, bsb = float(((f - o) ** 2).sum()), float(((b - o) ** 2).sum())
    return None if bsb == 0 else 1.0 - bs / bsb


def block_low(fi: dict, by: str = "cluster", boot: int = BOOT, seed: int = SEED) -> float | None:
    """The 2.5th percentile of pooled skill over ``boot`` resamples of whole blocks (clusters or polities)."""
    if len(fi["o"]) == 0:
        return None
    ids = fi[by]
    blocks = np.unique(ids)
    rows = [np.flatnonzero(ids == u) for u in blocks]
    rng, vals = np.random.default_rng(seed), []
    for _ in range(boot):
        pick = np.concatenate([rows[j] for j in rng.integers(0, len(blocks), len(blocks))])
        s = skill(fi["f"][pick], fi["b"][pick], fi["o"][pick])
        if s is not None:
            vals.append(s)
    return float(np.percentile(vals, 2.5)) if vals else None


def read(p: Panel, boot: int = BOOT) -> dict:
    fi = firings(p)
    pooled = skill(fi["f"], fi["b"], fi["o"])
    by_era = {}
    for k in range(1, len(ERAS)):
        m = fi["era"] == k
        by_era[f"{ERAS[k][0]}-{ERAS[k][1]}"] = {"n": int(m.sum()), "skill": skill(fi["f"][m], fi["b"][m], fi["o"][m])}
    eras_up = sum(1 for v in by_era.values() if v["skill"] is not None and v["skill"] > 0)
    n = len(fi["o"])
    low = block_low(fi, "cluster", boot) if n >= MIN_N and pooled is not None else None
    passed = (n >= MIN_N and pooled is not None and pooled >= SKILL and low is not None and low > 0)
    if passed and eras_up >= ERAS_NEEDED:
        verdict = "passes"
    elif passed:
        verdict = "one era's"
    elif pooled is not None and pooled <= 0:
        verdict = "killed"
    elif n < MIN_N:
        verdict = "void (fewer than 20 shocked polity-years)"
    else:
        verdict = "neither"
    return {"n": n, "onsets": int(fi["o"].sum()), "pooled_skill": pooled, "low_regions": low,
            "eras": by_era, "eras_above_0": eras_up, "verdict": verdict}


def matched(p: Panel) -> dict:
    """Each era's onset rate among shocked and unshocked polity-years (beside, not a line)."""
    out = {}
    for k, (a, b) in enumerate(ERAS):
        m = p.era == k
        s, u = m & (p.x == 1), m & (p.x == 0)
        out[f"{a}-{b}"] = {"shocked": int(s.sum()), "rate_shocked": float(p.y[s].mean()) if s.any() else None,
                          "calm": int(u.sum()), "rate_calm": float(p.y[u].mean()) if u.any() else None}
    return out


def shuffled(p: Panel, draws: int = SHUFFLES, seed: int = SEED, boot: int = BOOT) -> dict:
    rng, passes, verdicts = np.random.default_rng(seed), 0, []
    for _ in range(draws):
        x = p.x.copy()
        for i in np.unique(p.polity):
            m = np.flatnonzero(p.polity == i)
            x[m] = np.roll(p.x[m], int(rng.integers(0, len(m))))
        v = read(Panel(p.polity, p.cluster, p.year, p.era, x, p.y), boot)["verdict"]
        verdicts.append(v)
        passes += v == "passes"
    return {"draws": draws, "passing": passes, "timing_shown": passes < 5}
