"""Pins for order 0126: a refusal is keyed by its best probe only when that probe clears its own threshold; the keys
reach 0049's GapFinder in the ledger's shape, ``form:none`` left out; thresholds let through the asked share."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

from cubbyllm.selfimprove.forms import FormKeys
from cubbyllm.selfimprove.gaps import GapFinder, Rule

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "validation"))


def _fk():
    return FormKeys(["a", "b"], lambda X: np.asarray(X, float), {"a": 0.5, "b": 2.0})


def test_key_needs_its_own_threshold():
    assert _fk().key_of(np.array([[0.9, 0.1], [0.1, 1.5], [0.1, 2.5], [0.4, 0.3]])) == \
        ["form:a", "form:none", "form:b", "form:none"]


def test_gapfinder_takes_the_keys():
    fk = _fk()
    fk.add(np.array([[0.9, 0.0]] * 25 + [[0.0, 0.0]] * 30))
    assert fk.failures(min_size=20) == {"form:a": 25}
    assert GapFinder(Rule(min_failures=20)).candidates(type("L", (), {"failures": lambda self: fk.failures()})()) == \
        ["form:a"]


def test_thresholds_let_through_the_share():
    exp = pytest.importorskip("exp_0126_form_keys")
    rng = np.random.default_rng(0)
    S = rng.normal(size=(1000, 2))
    labels = ["a"] * 500 + ["b"] * 500
    th = exp.thresholds(S, labels, ["a", "b"], fpr=0.05)
    assert abs(float((S[500:, 0] > th["a"]).mean()) - 0.05) < 0.01
