"""Order 0113: the fast read's scores on the card (``Readout.from_weights``, grilly2) equal numpy's, the same weights.

Run with grilly2's Python; skipped where grilly2 is not installed.
"""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("grilly.snn.neuron", reason="grilly2 (the card) is not installed in this Python")

from cubbyllm.ops.grilly_readout import Readout  # noqa: E402


def test_card_scores_equal_numpy_and_weights_round_trip():
    rng = np.random.default_rng(0)
    W, b = rng.standard_normal((28, 300)).astype(np.float32), rng.standard_normal(28).astype(np.float32)
    X = rng.standard_normal((5, 300)).astype(np.float32)
    r = Readout.from_weights(W, b)
    assert np.allclose(r.scores(X), X @ W.T + b, atol=1e-4)
    assert np.allclose(r.scores(X[:1]), X[:1] @ W.T + b, atol=1e-4)
    W2, b2 = r.weights()
    assert np.array_equal(W2, W) and np.array_equal(b2, b)
