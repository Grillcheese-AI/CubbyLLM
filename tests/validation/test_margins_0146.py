"""Order 0146's margin read for arm B (``validation/exp_0146_margins.py``): a random item's score distribution is the
blocks' convolution (against a sample), the order statistics' draws fall on the right side of the true score, the
predicted top-1 meets a full enumeration on the same bundles, and the thresholds hand over what their percentile
says."""
from __future__ import annotations

import pathlib
import sys

import numpy as np

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[2] / "validation")]
import exp_0146_margins as M  # noqa: E402


def _tab(seed=0):
    rng = np.random.default_rng(seed)
    return np.cos(rng.random(M.K)[:, None] * 6.283 - np.arange(M.L)[None, :] * M.ANG)


def test_a_random_score_follows_the_convolution_of_the_blocks():
    tab = _tab()
    vals, surv = M.score_dist(tab, False)
    rng = np.random.default_rng(1)
    sample = tab[np.arange(M.K)[None, :], rng.integers(0, M.L, (200_000, M.K))].sum(-1)
    for x in (-10.0, 0.0, 8.0, 15.0):
        drawn = (sample >= x).mean()
        assert abs(surv[np.searchsorted(vals, x - 1e-9)] - drawn) < 0.004, x
    thirds = np.zeros((M.K, M.L))
    thirds[np.arange(M.K), rng.integers(0, M.L, M.K)] = 1 / 3
    v, s = M.score_dist(thirds, True)
    assert abs(s[0] - 1.0) < 1e-12 and abs(s[np.searchsorted(v, 1 / 3 - 1e-9)] - (1 - (127 / 128) ** M.K)) < 1e-12


def test_the_draws_fall_on_each_side_of_the_true_score_and_tails_keep_their_precision():
    vals, surv = M.score_dist(_tab(), False)
    rng = np.random.default_rng(2)
    pw, wrong, right = M.draws(45.0, vals, surv, 27_000_000, 500, rng)   # 7 spreads up: rarely beaten
    assert 0 < pw < 1e-3 and (wrong >= 0).all() and (right > 0).all()
    pw2, *_ = M.draws(5.0, vals, surv, 27_000_000, 50, rng)
    assert pw2 > 0.999


def test_the_predicted_top1_meets_a_full_enumeration_and_the_thresholds_hand_what_they_say():
    out = M.run(pool=10**6, queries=40, n=200, check_pool=20_000)
    for key in ("P/subject", "P/object", "D/subject", "D/object"):
        c = out[key]["check"]
        assert abs(c["predicted_top1"] - c["enumerated_top1"]) < 0.06, (key, c)
    assert out["D/subject"]["top1"] > out["P/subject"]["top1"] > 0.8
    t = out["P/subject"]["thresholds"]
    margins = [t[str(p)]["margin"] for p in M.PCTS]
    assert margins == sorted(margins) and t["99"]["handed"] <= t["75"]["handed"]
    assert t["99"]["wrong_of_handed"] <= t["75"]["wrong_of_handed"]
    assert out["P/relation"]["top1"] == 1.0
