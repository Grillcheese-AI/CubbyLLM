"""exp_0146_margins -- order 0146, arm B before it is built (the order's "Amended 2026-12-25"): a slot's confidence
is the cleanup's margin, the first item's score less the second's. From exact bundles (a perfect head) at the build's
pool size: the share handed and the wrong share of the handed at the 75th, 90th, 95th and 99th percentiles of the
wrong picks' margins. Both readings: **P** (the angle of the summed phasors, cleaned up by the sum of cosines) and
**D** (1/3 on each bound bin, by the mass).

**Why not enumerate:** a pool of 27M items scored for each query is 2.2G lookups a query. A random item's score is a
sum over the 80 blocks of a value drawn uniformly from that block's 128 (the codes are seeded, so uniform and
independent). Its distribution is the convolution of the 80 blocks' value tables:
- by FFT on a 0.001 grid for P (a sum's rounding stays under 0.003 in spread);
- exactly for D, whose values are thirds.

The top two of N-1 random scores are then drawn exactly from their order statistics, using survival functions so that
tails near 1/N keep their precision.

**What is drawn:** for each query, ``--draws`` draws given the pick is right and as many given it is wrong. Each is
weighted by that case's exact probability, so a wrong rate of 1e-9 still has its margins.
- A wrong pick's margin is the top random score less the larger of the second and the true score.
- A right pick's margin is the true score less the top random score.

The relation slot (35 properties) is scored in full.

``--check`` compares the drawn top-1 and margins with a full enumeration at a small pool, on the same bundles.

  python validation/exp_0146_margins.py --pool <the build's pool size> [--queries 300] [--draws 200] [--check]

Wired: STANDALONE (order 0146's arm B, before it is built).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import time

import numpy as np

__wiring__ = "STANDALONE"
K, L, RELS, GRID = 80, 128, 35, 1e-3
PCTS = (75, 90, 95, 99)
ANG = 2 * np.pi / L
LOGS = pathlib.Path(__file__).resolve().parent / "logs"


def tables(theta: np.ndarray, role: np.ndarray, dist: np.ndarray):
    """A slot's per-block value tables, (K, L) each: P's cos(phi - bin angle) and D's unbound mass."""
    phi = theta - role * ANG
    tp = np.cos(phi[:, None] - np.arange(L)[None, :] * ANG)
    td = dist[np.arange(K)[:, None], (np.arange(L)[None, :] + role[:, None]) % L]
    return tp, td


def score_dist(tab: np.ndarray, exact_thirds: bool):
    """(values, survival P(score >= value)) of a random item's score: the convolution of the blocks' tables."""
    if exact_thirds:
        pmf = np.ones(1)
        for row in np.rint(tab * 3).astype(int):
            pmf = np.convolve(pmf, np.bincount(row, minlength=4) / L)
        vals = np.arange(len(pmf)) / 3.0
    else:
        idx = np.rint((tab + 1) / GRID).astype(int)                      # 0 .. 2000 a block
        n = 1 << int(np.ceil(np.log2(K * 2000 + 1)))
        f = np.ones(n // 2 + 1, complex)
        for row in idx:
            f *= np.fft.rfft(np.bincount(row, minlength=2001) / L, n)
        pmf = np.clip(np.fft.irfft(f, n)[:K * 2000 + 1], 0, None)
        pmf /= pmf.sum()
        vals = np.arange(len(pmf)) * GRID - K
    surv = np.cumsum(pmf[::-1])[::-1]
    return vals, surv


def _at(vals, surv, s):
    """The largest value whose survival is at least ``s`` (inverse of the survival, on the support)."""
    i = np.searchsorted(-surv, -np.asarray(s), side="right") - 1
    return vals[np.clip(i, 0, len(vals) - 1)]


def draws(t: float, vals, surv, m: int, n: int, rng) -> tuple:
    """(p_wrong, wrong margins, right margins): ``n`` draws of the top two of ``m`` random scores in each case."""
    st = surv[min(np.searchsorted(vals, t - 1e-9), len(surv) - 1)]   # P(a random score >= t)
    lo = np.exp(m * np.log1p(-min(st, 1 - 1e-16)))                    # P(the top is under t): right
    pw = 1.0 - lo

    def top_two(u):
        s1 = -np.expm1(np.log(u) / m)
        top = _at(vals, surv, s1)
        st1 = surv[np.searchsorted(vals, top - 1e-9)]
        e = np.expm1(np.log(rng.random(len(u))) / max(m - 1, 1))
        return top, _at(vals, surv, st1 - (1 - st1) * e)
    u_w = lo + (1 - lo) * rng.random(n)
    top, second = top_two(np.clip(u_w, 1e-300, 1))
    wrong = top - np.maximum(second, t)
    top_r, _ = top_two(np.clip(lo * rng.random(n), 1e-300, 1))
    return pw, wrong, t - top_r


def summary(pw: np.ndarray, wrong: np.ndarray, right: np.ndarray) -> dict:
    """The percentiles of the wrong margins (weighted by each query's p_wrong) and what each threshold hands over."""
    q, n = len(pw), wrong.shape[1]
    ww, wr = np.repeat(pw / n, n), np.repeat((1 - pw) / n, n)
    wm, rm = wrong.ravel(), right.ravel()
    out = {"top1": round(float(1 - pw.mean()), 6), "p_wrong_mean": float(pw.mean())}
    if ww.sum() <= 0:
        return out | {"thresholds": None}
    order = np.argsort(wm)
    cum = np.cumsum(ww[order]) / ww.sum()
    rows = {}
    for p in PCTS:
        tau = float(wm[order][np.searchsorted(cum, p / 100)])
        hw, hr = ww[wm >= tau].sum(), wr[rm >= tau].sum()
        rows[str(p)] = {"margin": round(tau, 4), "handed": round(float((hw + hr) / q), 6),
                        "wrong_of_handed": float(hw / max(hw + hr, 1e-300))}
    return out | {"thresholds": rows}


def run(pool: int, queries: int, n: int, seed: int = 146, check_pool: int = 0) -> dict:
    rng = np.random.default_rng(seed)
    roles, rels = rng.integers(0, L, (3, K)), rng.integers(0, L, (RELS, K))
    small = rng.integers(0, L, (check_pool, K)) if check_pool else None
    acc = {(r, s): {"pw": [], "w": [], "r": []} for r in "PD" for s in ("subject", "object")}
    rel = {"P": [], "D": []}
    enum = {(r, s): [] for r in "PD" for s in ("subject", "object")}
    for _ in range(queries):
        ri = int(rng.integers(0, RELS))
        codes = [rng.integers(0, L, K), rels[ri], rng.integers(0, L, K)]
        bound = [(c + roles[i]) % L for i, c in enumerate(codes)]
        theta = np.angle(sum(np.exp(1j * b * ANG) for b in bound))
        dist = np.zeros((K, L))
        for b in bound:
            np.add.at(dist, (np.arange(K), b), 1 / 3)
        for i, slot in ((0, "subject"), (1, "relation"), (2, "object")):
            tp, td = tables(theta, roles[i], dist)
            for r, tab in (("P", tp), ("D", td)):
                t = float(tab[np.arange(K), codes[i]].sum())
                if slot == "relation":
                    sc = np.sort(tab[np.arange(K)[None, :], rels].sum(-1))
                    rel[r].append(float(sc[-1] - sc[-2]) if t >= sc[-1] else -1.0)   # -1: a wrong pick
                    continue
                vals, surv = score_dist(tab, r == "D")
                pw, w, rt = draws(t, vals, surv, pool - 1, n, rng)
                a = acc[(r, slot)]
                a["pw"].append(pw), a["w"].append(w), a["r"].append(rt)
                if small is not None:
                    others = tab[np.arange(K)[None, :], small].sum(-1)
                    s_t = surv[min(np.searchsorted(vals, t - 1e-9), len(surv) - 1)]
                    enum[(r, slot)].append((float(t > others.max()), (1 - s_t) ** check_pool))
    out = {}
    for (r, slot), a in acc.items():
        out[f"{r}/{slot}"] = summary(np.array(a["pw"]), np.stack(a["w"]), np.stack(a["r"]))
    for r, v in rel.items():
        v = np.array(v)
        out[f"{r}/relation"] = {"top1": round(float((v >= 0).mean()), 6), "margin_min_right": round(float(v[v >= 0].min()), 4)}
    if small is not None:                                             # the drawn top-1 against a full enumeration
        for (r, slot), rows in enum.items():
            got, pred = np.array(rows).T
            out[f"{r}/{slot}"]["check"] = {"pool": check_pool + 1, "enumerated_top1": round(float(got.mean()), 4),
                                           "predicted_top1": round(float(pred.mean()), 4)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", type=int, required=True, help="the items that appear in a fact of the build")
    ap.add_argument("--queries", type=int, default=300)
    ap.add_argument("--draws", type=int, default=200)
    ap.add_argument("--check", type=int, default=0, help="also enumerate a pool of this size (a test of the draws)")
    a = ap.parse_args(argv)
    t = time.time()
    res = run(a.pool, a.queries, a.draws, check_pool=a.check)
    rec = {"order": "0146", "what": "arm B: a slot's cleanup margin at the build's pool size, a perfect head",
           "pool": a.pool, "queries": a.queries, "draws": a.draws, "seed": 146, "blocks": K, "bins": L,
           "relations": RELS, "grid_P": GRID, "percentiles": list(PCTS), "slots": res,
           "seconds": round(time.time() - t), "date": time.strftime("%Y-%m-%d")}
    p = LOGS / f"exp_0146_margins_{rec['date']}.json"
    p.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1), "\n->", p.name, f"{rec['seconds']}s")
    return 0


__all__ = ["draws", "run", "score_dist", "summary", "tables"]

if __name__ == "__main__":
    raise SystemExit(main())
