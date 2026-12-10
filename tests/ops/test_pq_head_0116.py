"""Order 0116: the product-quantized head's logits equal the dense head's over the rebuilt matrix, on torch and on the
card (grilly2, skipped where it is not installed); and the k-means codes rebuild a matrix of few distinct rows exactly.
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))

from cubbyllm.ops.grilly_pq_head import PQHead  # noqa: E402
from exp_0116_pq_vocab import quantize, rebuild  # noqa: E402


def _random(V=1000, M=8, K=64, w=8, seed=0):
    rng = np.random.default_rng(seed)
    codes = rng.integers(0, K, size=(V, M)).astype(np.uint16)
    cents = rng.standard_normal((M, K, w)).astype(np.float32)
    return codes, cents


def test_pq_logits_equal_dense_over_rebuilt_matrix_torch():
    torch = pytest.importorskip("torch")
    codes, cents = _random()
    W = rebuild(codes, cents)
    h = np.random.default_rng(1).standard_normal((3, W.shape[1])).astype(np.float32)
    out = PQHead(codes, cents, lib=torch).logits(h).numpy()
    assert out.shape == (3, W.shape[0])
    assert np.allclose(out, h @ W.T, atol=1e-4)


def test_pq_logits_on_the_card():
    pytest.importorskip("grilly.snn.neuron", reason="grilly2 (the card) is not installed in this Python")
    codes, cents = _random(V=4096, M=16, K=256, w=4, seed=2)
    W = rebuild(codes, cents)
    h = np.random.default_rng(3).standard_normal((2, W.shape[1])).astype(np.float32)
    out = PQHead(codes, cents).logits(h).numpy()
    assert np.allclose(out, h @ W.T, atol=1e-3)


def test_kmeans_codes_rebuild_few_distinct_rows():
    rng = np.random.default_rng(4)
    base = rng.standard_normal((32, 16)).astype(np.float32)
    W = base[rng.integers(0, 32, size=600)]
    codes, cents, err = quantize(W, 4, 32, 20, 0)
    assert codes.shape == (600, 4) and cents.shape == (4, 32, 4)
    assert err < 0.05
