"""exp_0146_bundle -- order 0146, arm B before it is built: how well a slot cleans up after unbinding, with a perfect
head, at 80 blocks of 128 bins. No training: the ceiling of each reading of a fact's bundle.

A fact is ``subject * role_s + relation * role_r + object * role_o``. The store binds by per-block circular convolution
(``cubbyllm/ops/vsa.py``): on one-hot blocks that adds the bins mod 128. Its bundle is the normalised sum. Codes are
T2-like (seeded, so uniform and independent); the roles are three more seeded codes; the subject and object come from
a pool of ``N`` items, the relation from 35 (0109's properties).

Two readings of the bundle, each read with exact bundles:
- **P, the paste's head:** one unit phasor a block, so the target is the angle of the sum of the three bound phasors.
  Unbinding subtracts the role's angle. Cleanup is the pool item with the largest sum over blocks of
  ``cos(angle - its bin's angle)``: a bundle's angle isn't one bin, so the cosine reads it.
- **D, a distribution a block** (arm C's head with a soft target): 1/3 at each slot's bound bin. Unbinding rolls the
  distribution back by the role. Cleanup is the item with the largest sum of its bins' mass, the store's own
  dot-product cleanup.

Reported for each: top-1 a slot on ``--queries`` facts, against pools of 10k and 100k searched in full. For 1M and the
build's 27M, the true item's score is set against the largest of N random items' scores: a normal tail with the
random scores' measured spread (``top1_est``).

  python validation/exp_0146_bundle.py [--queries 300]

Wired: STANDALONE (order 0146's arm B, before it is built).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import time

import numpy as np

__wiring__ = "STANDALONE"
K, L, RELS = 80, 128, 35
LOGS = pathlib.Path(__file__).resolve().parent / "logs"
TWO_PI = 2 * np.pi / L


def scores_p(phi: np.ndarray, pool: np.ndarray) -> np.ndarray:
    """(Q, N): sum over blocks of cos(phi - the item's bin angle), by cos(a - b) = cos a cos b + sin a sin b."""
    c, s = np.cos(pool * TWO_PI), np.sin(pool * TWO_PI)
    return np.cos(phi) @ c.T + np.sin(phi) @ s.T


def scores_d(dist: np.ndarray, pool: np.ndarray) -> np.ndarray:
    """(Q, N): the summed mass of each item's bins (``dist`` is (Q, K, L), already unbound)."""
    return np.stack([dist[q][np.arange(K)[None, :], pool].sum(-1) for q in range(len(dist))])


def tail_top1(true: np.ndarray, rand: np.ndarray, n: int) -> float:
    """P(the true score beats n random ones), the random scores taken as normal with their measured mean and spread."""
    from statistics import NormalDist
    mu, sd = float(rand.mean()), float(rand.std())
    nd = NormalDist(mu, sd)
    return float(np.mean([nd.cdf(t) ** n for t in true]))


def run(queries: int, seed: int = 146) -> dict:
    rng = np.random.default_rng(seed)
    roles = rng.integers(0, L, (3, K))
    rels = rng.integers(0, L, (RELS, K))
    out = {}
    for n in (10_000, 100_000):
        pool = rng.integers(0, L, (n, K))
        s, o, r = rng.integers(0, n, queries), rng.integers(0, n, queries), rng.integers(0, RELS, queries)
        codes = [pool[s], rels[r], pool[o]]
        bound = [(c + roles[i]) % L for i, c in enumerate(codes)]
        z = sum(np.exp(1j * b * TWO_PI) for b in bound)                      # (Q, K)
        theta = np.angle(z)
        dist = np.zeros((queries, K, L))
        for b in bound:
            np.add.at(dist, (np.arange(queries)[:, None], np.arange(K)[None, :], b), 1 / 3)
        res = {}
        for slot, (i, tab, want) in {"subject": (0, pool, s), "relation": (1, rels, r), "object": (2, pool, o)}.items():
            phi = theta - roles[i] * TWO_PI
            sp = scores_p(phi, tab)
            back = (np.arange(L)[None, :] + roles[i][:, None]) % L                # bin j after unbinding <- j + role
            sd = scores_d(dist[:, np.arange(K)[:, None], back], tab)
            row = {}
            for name, sc in (("P", sp), ("D", sd)):
                true = sc[np.arange(queries), want]
                masked = sc.copy()
                masked[np.arange(queries), want] = -np.inf
                top1 = float(np.mean(true > masked.max(1)))
                rand = masked[np.isfinite(masked)]
                row[name] = {"top1": round(top1, 4), "true_mean": round(float(true.mean()), 3),
                             "random_mean": round(float(rand.mean()), 3), "random_sd": round(float(rand.std()), 3)}
                if slot != "relation" and n == 100_000:
                    row[name]["top1_est"] = {str(m): round(tail_top1(true, rand, m), 4) for m in (10**6, 27_000_000)}
            res[slot] = row
        out[str(n)] = res
        print(n, json.dumps(res), flush=True)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", type=int, default=300)
    a = ap.parse_args(argv)
    t = time.time()
    res = run(a.queries)
    rec = {"order": "0146", "what": "arm B's ceiling: a slot's cleanup after unbinding, a perfect head", "blocks": K,
           "bins": L, "relations": RELS, "queries": a.queries, "seed": 146, "pools": res,
           "seconds": round(time.time() - t), "date": time.strftime("%Y-%m-%d"),
           "note": "P: the angle of the summed phasors, cleaned up by cosine; D: 1/3 on each bound bin, by the mass"}
    p = LOGS / f"exp_0146_bundle_{rec['date']}.json"
    p.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print("->", p.name, f"{rec['seconds']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
