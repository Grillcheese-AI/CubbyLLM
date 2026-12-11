"""Pins for order 0124's read (validation/exp_0124_state_groups.py): the form rule keeps every planted turn and drops
the background's own count / superlative / comparative wordings; the noise control keeps each column's values; the
vectors are centred by the dev rows and unit length."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))
exp = pytest.importorskip("exp_0124_state_groups")


def test_form_rule_keeps_planted_and_drops_the_forms():
    rows = [{"q": "How many moons does Mars have?", "type": "count"},
            {"q": "How many moons does Mars have?", "type": None},
            {"q": "Which is the longest river?", "type": None},
            {"q": "Is Paris bigger than Rome?", "type": None},
            {"q": "Who wrote Dune?", "type": None}]
    kept = exp.filtered(rows)
    assert [r["q"] for r in kept] == ["How many moons does Mars have?", "Who wrote Dune?"]
    assert kept[0]["type"] == "count"


def test_permuted_keeps_each_column():
    X = np.random.default_rng(0).normal(size=(50, 7)).astype(np.float32)
    P = exp.permuted(X)
    assert P.shape == X.shape and not np.array_equal(P, X)
    for j in range(7):
        assert np.array_equal(np.sort(P[:, j]), np.sort(X[:, j]))


def test_prep_centres_on_dev_and_units():
    X = np.random.default_rng(1).normal(loc=5.0, size=(40, 6)).astype(np.float32)
    dev = np.arange(40) < 20
    for how in ("centre", "standardise"):
        Y = exp.prep(X, dev, how)
        assert np.allclose(np.linalg.norm(Y, axis=1), 1.0, atol=1e-5)
    Y = exp.prep(X, dev, "centre")
    raw = X - X[dev].mean(0)
    assert np.allclose(Y, raw / np.linalg.norm(raw, axis=1, keepdims=True), atol=1e-5)
