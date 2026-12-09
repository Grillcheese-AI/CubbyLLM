"""Order 0112: the tone readouts on the card (``cubbyllm/ops/grilly_readout.py``).

Run with grilly2's Python; skipped where grilly2 is not installed.
- On separable synthetic classes every readout reads held rows right (at least 95%).
- ``mean`` is the nearest class mean, as numpy computes it.
- ``logreg`` keeps the weights it had at each checkpoint, and more steps do not read the fit rows worse.
- torch 1:1: the same file on torch (``lib=torch``, where torch is installed) gives grilly2's scores.
"""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("grilly.snn.neuron", reason="grilly2 (the card) is not installed in this Python")

from cubbyllm.ops.grilly_readout import METHODS, Readout, accuracy, confusion, per_class  # noqa: E402

C, D = 4, 64


def _data(seed=0, n=400, sep=1.0):
    rng = np.random.default_rng(seed)
    centers = rng.standard_normal((C, D))
    y = rng.integers(0, C, n)
    X = centers[y] * sep + rng.standard_normal((n, D)) * 0.7
    X /= np.linalg.norm(X, axis=1, keepdims=True)
    return X.astype(np.float32), y


@pytest.mark.parametrize("method", METHODS)
def test_each_readout_reads_separable_classes(method):
    X2, y2 = _data(0, n=800)                                # one draw: 600 rows to fit, 200 held
    fit, held = slice(0, 600), slice(600, 800)
    r = Readout(method, C, steps=300).fit(X2[fit], y2[fit])
    assert accuracy(r.predict(X2[held]), y2[held]) >= 0.95


def test_mean_is_the_nearest_class_mean():
    X, y = _data(2)
    r = Readout("mean", C).fit(X, y)
    M = np.stack([X[y == c].mean(0) for c in range(C)])
    M /= np.linalg.norm(M, axis=1, keepdims=True)
    assert np.array_equal(r.predict(X), (X @ M.T).argmax(1))


def test_logreg_keeps_its_checkpoints():
    X, y = _data(3)
    r = Readout("logreg", C, steps=200).fit(X, y, checkpoints=(20, 200))
    early = accuracy(r.use(20).predict(X), y)
    late = accuracy(r.use(200).predict(X), y)
    assert set(r.kept) == {20, 200} and late >= early


def test_the_report_helpers():
    pred, y = np.array([0, 1, 1, 2]), np.array([0, 1, 2, 2])
    assert per_class(pred, y, 4) == [1.0, 1.0, 0.5, None]
    assert confusion(pred, y, 3) == [[1, 0, 0], [0, 1, 0], [0, 1, 1]]


@pytest.mark.parametrize("method", METHODS)
def test_the_same_code_on_torch_gives_what_grilly2_gives(method):
    torch = pytest.importorskip("torch")
    X, y = _data(4)
    a = Readout(method, C, steps=100, lib=torch).fit(X, y).scores(X)
    b = Readout(method, C, steps=100).fit(X, y).scores(X)
    assert np.allclose(a, b, atol=1e-3)
