"""Order 0111: the register bank on the card (``cubbyllm/ops/grilly_register.py``) against its numpy reference.

Run with grilly2's Python; skipped where grilly2 is not installed. The same seed and stream on both sides:
- the bank and k-means, learning: every chunk's activity, then the weights, thresholds and wins, agree within float32
  matmul rounding (1e-4);
- the spiking bank, not learning: at most 0.2% of the spike counts differ (a membrane landing exactly on the threshold
  can round either way), and the membrane carried through a text keeps firing after its input as the reference's does;
- torch 1:1: the same file run on torch (``lib=torch``, where torch is installed) gives what grilly2 gives.
"""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("grilly.snn.neuron", reason="grilly2 (the card) is not installed in this Python")

from cubbyllm.ops.grilly_register import GrillyBank  # noqa: E402
from cubbyllm.snn.register_bank import KMeansBank, RegisterBank  # noqa: E402

D, N, K = 256, 64, 4


def _stream(seed: int = 0, texts: int = 12, m: int = 40) -> list:
    rng = np.random.default_rng(seed)
    return [rng.standard_normal((m, D)).astype(np.float32) for _ in range(texts)]


@pytest.mark.parametrize("make", [lambda: RegisterBank(D, N, K, seed=1), lambda: KMeansBank(D, N, K, seed=1)],
                         ids=["bank", "kmeans"])
def test_card_matches_the_reference_while_learning(make):
    ref, card = make(), GrillyBank(make())
    for X in _stream():
        assert np.allclose(ref.read(X), card.read(X), atol=1e-4)
    back = card.to_ref()
    assert np.allclose(ref.W, back.W, atol=1e-4) and np.allclose(ref.theta, back.theta, atol=1e-4)
    assert np.array_equal(ref.wins, back.wins)


def test_card_spiking_matches_the_reference():
    ref = RegisterBank(D, N, K, spiking=True, gain=2.0, seed=1)
    card = GrillyBank(RegisterBank(D, N, K, spiking=True, gain=2.0, seed=1))
    diff = total = 0
    for X in _stream(1):
        a, b = ref.read(X, learn=False), card.read(X, learn=False)
        diff += int((a != b).sum())
        total += a.size
    assert diff <= 0.002 * total
    x = np.concatenate([_stream(2, 1, 1)[0], np.zeros((3, D), np.float32)])     # silence after one word
    slow = GrillyBank(RegisterBank(D, N, K, spiking=True, tau=40.0, gain=4.0, seed=4))
    fast = GrillyBank(RegisterBank(D, N, K, spiking=True, tau=1.0, gain=4.0, seed=4))
    assert slow.read(x, learn=False)[1:].sum() > fast.read(x, learn=False)[1:].sum()


@pytest.mark.parametrize("spiking", [False, True], ids=["bank", "spiking"])
def test_the_same_code_on_torch_gives_what_grilly2_gives(spiking):
    torch = pytest.importorskip("torch")
    make = lambda: RegisterBank(D, N, K, spiking=spiking, gain=2.0, seed=1)  # noqa: E731
    on_torch, on_card = GrillyBank(make(), lib=torch), GrillyBank(make())
    diff = total = 0
    for X in _stream(3, texts=6):
        a, b = on_torch.read(X, learn=not spiking), on_card.read(X, learn=not spiking)
        if spiking:
            diff += int((a != b).sum())
            total += a.size
        else:
            assert np.allclose(a, b, atol=1e-4)
    assert diff <= 0.002 * max(1, total)
