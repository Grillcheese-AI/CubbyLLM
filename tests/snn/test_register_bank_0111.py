"""Order 0111: the register bank (``cubbyllm/snn/register_bank.py``).

- Fixed (``learn=False``): nothing moves, each input has at most k winners, the same input gives the same answer.
- Oja's rule keeps the rows bounded over a long stream; homeostasis spreads the wins over the units.
- On two synthetic "registers" (words from two pools plus shared words) the learned bank separates held texts.
  Retention is not pinned here: on these random pools the learning banks drift when a second pair is learned (the
  old readout falls to 0.475-0.6 on the first pair, measured 2026-12-08), so it is a line of the read, not a test.
- Spiking: a slow membrane carries activity past its input (persistence), a fast one much less; ``read`` starts each
  text with a fresh membrane; the gain calibration reaches its share.
- k-means moves only its winners.
"""
from __future__ import annotations

import numpy as np

from cubbyllm.snn.register_bank import KMeansBank, RegisterBank, represent, unit_rows

D, N, K = 256, 64, 4


def _pools(rng, n_pools=4, size=40):
    return [rng.standard_normal((size, D)).astype(np.float32) for _ in range(n_pools)], rng.standard_normal((60, D))


def _text(rng, pool, shared, m=40, own=0.6):
    rows = [pool[rng.integers(len(pool))] if rng.random() < own else shared[rng.integers(len(shared))] for _ in range(m)]
    return np.stack(rows).astype(np.float32)


def _acc(bank, rng, pools, shared, classes, n_fit=20, n_test=20):
    def rep(c):
        return unit_rows(represent(bank.read(_text(rng, pools[c], shared), learn=False)))
    means = {c: unit_rows(np.mean([rep(c) for _ in range(n_fit)], 0)) for c in classes}
    right = sum(max(classes, key=lambda c: float(rep_t @ means[c])) == t
                for t in classes for rep_t in [rep(t) for _ in range(n_test)])
    return right / (n_test * len(classes))


def test_fixed_moves_nothing_and_has_k_winners():
    rng = np.random.default_rng(0)
    b = RegisterBank(D, N, K, seed=1)
    W, th = b.W.copy(), b.theta.copy()
    X = rng.standard_normal((50, D))
    Y = b.read(X, learn=False)
    assert np.array_equal(W, b.W) and np.array_equal(th, b.theta)
    assert ((Y > 0).sum(1) <= K).all()
    assert np.array_equal(Y, b.read(X, learn=False))


def test_oja_bounded_and_homeostasis_spreads_wins():
    rng = np.random.default_rng(1)
    skew = rng.standard_normal(D)                       # one direction in every input: a hub's temptation
    stream = [rng.standard_normal((64, D)) + 3 * skew for _ in range(150)]
    healthy, greedy = RegisterBank(D, N, K, seed=2), RegisterBank(D, N, K, homeo=0.0, seed=2)   # homeo 1.0 and 0
    for X in stream:
        healthy.read(X)
        greedy.read(X)
    norms = np.linalg.norm(healthy.W, axis=1)
    assert norms.max() < 3.0 and norms.min() > 0.2           # Oja on the row-max-scaled activity: bounded, not unit
    assert healthy.health()["units_used"] >= 0.85
    assert healthy.health()["top_unit_share"] < greedy.health()["top_unit_share"]


def test_learned_bank_separates_what_it_learned():
    rng = np.random.default_rng(2)
    pools, shared = _pools(rng)
    b = RegisterBank(D, N, K, lr=0.05, seed=3)
    for _ in range(60):
        for c in (0, 1):
            b.read(_text(rng, pools[c], shared))
    assert _acc(b, rng, pools, shared, (0, 1)) >= 0.9


def test_spiking_membrane_persists_and_resets():
    rng = np.random.default_rng(3)
    x = rng.standard_normal((1, D)).astype(np.float32)
    quiet = np.zeros((3, D), np.float32)                     # silent inputs after the word (rows are unit-normed:
                                                             # only an all-zero row carries no current)
    X = np.concatenate([x, quiet])
    slow = RegisterBank(D, N, K, spiking=True, tau=40.0, gain=4.0, seed=4)
    fast = RegisterBank(D, N, K, spiking=True, tau=1.0, gain=4.0, seed=4)     # tau 1: no memory at all
    after_slow = slow.read(X, learn=False)[1:].sum()
    after_fast = fast.read(X, learn=False)[1:].sum()
    assert after_slow > after_fast
    assert np.array_equal(slow.read(X, learn=False), slow.read(X, learn=False))   # each read: a fresh membrane


def test_calibration_reaches_its_share():
    rng = np.random.default_rng(4)
    b = RegisterBank(D, N, K, spiking=True, seed=5)
    share = b.calibrate([rng.standard_normal((30, D)) for _ in range(5)], target=0.1)
    assert abs(share - 0.1) < 0.03


def test_kmeans_moves_only_its_winners():
    rng = np.random.default_rng(5)
    b = KMeansBank(D, N, K, seed=6)
    W = b.W.copy()
    x = rng.standard_normal((1, D))
    y = b.read(x)
    moved = np.abs(b.W - W).sum(1) > 0
    won = np.zeros(N, bool)
    won[np.argsort(-(unit_rows(x) @ W.T)[0])[:K]] = True
    assert np.array_equal(moved, won) and (y > 0).sum() <= K
