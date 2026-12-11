"""Pins for order 0123's read (validation/exp_0123_state_probe.py): the AUROC against a brute count, the recall at a
false-positive rate, the gate's two categories drawn by seed, and the leak check's shuffle keeping each category's mix."""
from __future__ import annotations

import collections
import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))
exp = pytest.importorskip("exp_0123_state_probe")
pytest.importorskip("scipy")


def test_auroc_matches_a_brute_count():
    rng = np.random.default_rng(0)
    s = np.round(rng.normal(size=200), 1)                  # ties on purpose
    y = (rng.random(200) < 0.3).astype(int)
    pos, neg = s[y == 1], s[y == 0]
    brute = np.mean([(p > n) + 0.5 * (p == n) for p in pos for n in neg])
    assert exp.auroc(s, y) == pytest.approx(brute)


def test_auroc_extremes():
    y = np.array([0, 0, 1, 1])
    assert exp.auroc(np.array([0., 1., 2., 3.]), y) == 1.0
    assert exp.auroc(np.array([3., 2., 1., 0.]), y) == 0.0


def test_recall_at_fpr():
    y = np.array([0] * 100 + [1] * 10)
    s = np.concatenate([np.arange(100.0), np.full(10, 95.0)])
    r, th = exp.recall_at_fpr(s, y, 0.10)
    assert (s[:100] > th).mean() <= 0.10 and r == 1.0


def test_gate_cats_are_two_and_seeded():
    cats = [c for c in "abcdefgh" for _ in range(3)]
    g = exp.gate_cats(cats)
    assert len(g) == 2 and set(g) <= set("abcdefgh") and g == exp.gate_cats(list(reversed(cats)))


def test_shuffle_keeps_each_categorys_mix():
    rng = np.random.default_rng(1)
    cats = [str(c) for c in rng.integers(0, 4, 300)]
    types = [str(t) for t in rng.choice(["x", "y", "z"], 300)]
    sh = exp.shuffled_within(types, cats)
    for c in set(cats):
        a = collections.Counter(t for t, k in zip(types, cats) if k == c)
        b = collections.Counter(t for t, k in zip(sh, cats) if k == c)
        assert a == b
    assert sh != types
