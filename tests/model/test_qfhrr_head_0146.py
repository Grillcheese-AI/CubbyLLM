"""Order 0146's qFHRR heads (``cubbyllm/model/heads/``): its four tests, then the two arms' and the cleanup's claims.

1. Off builds nothing (no head, no weight, no loss term), so the trainer's outputs cannot change.
2. Gradients stay finite with targets and predictions at the angle's seam (theta = +-pi, bin 64) and at a block whose
   two numbers are near zero.
3. Every one of the 128 bins goes to its angle and back to itself, at the wrap too (bin 127, bin 0 from just below 2 pi).
4. The calibration term cannot move the phase prediction: its gradient on each block's two numbers is radial (no
   turning part), and its target is detached.
Then: T2 is the count's code bit for bit; arm C starts at 1.0 and its confidence is the top probability; cleanup
picks the item agreeing on most blocks and calls a tie wrong."""
from __future__ import annotations

import math

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from cubbyllm.model.heads import qfhrr_codes as Q  # noqa: E402
from cubbyllm.model.heads import qfhrr_phase as P  # noqa: E402


def test_off_builds_no_head_and_no_loss(monkeypatch):
    for v in (None, "", "0", "off"):
        if v is None:
            monkeypatch.delenv("CB_QFHRR_HEAD", raising=False)
        else:
            monkeypatch.setenv("CB_QFHRR_HEAD", v)
        assert P.arm() == "" and P.head_from_env(64) == (None, 0.0, None)
    monkeypatch.setenv("CB_QFHRR_HEAD", "P")
    head, lam, loss = P.head_from_env(64)
    assert isinstance(head, P.PhaseHead) and lam == 0.3 and loss.uniformity_weight == 0.0
    monkeypatch.setenv("CB_QFHRR_HEAD", "C")
    assert isinstance(P.head_from_env(64)[0], P.BinHead)


def test_gradients_are_finite_at_the_seam_and_near_a_zero_block():
    torch.manual_seed(0)
    head, loss = P.PhaseHead(16), P.PhaseLoss(uniformity_weight=0.05, conf_weight=0.1)
    h = torch.randn(4, 16, requires_grad=True)
    phasor, _conf, mag = head(h)
    seam = torch.full((4, Q.K), 64, dtype=torch.long)                    # bin 64 is the angle pi
    total, _ = loss(phasor, seam, mag)
    total.backward()
    assert torch.isfinite(h.grad).all() and all(torch.isfinite(p.grad).all() for p in head.parameters())
    raw = torch.tensor([[[-1.0, 1e-7]], [[-1.0, -1e-7]], [[1e-8, 1e-8]]], requires_grad=True)   # at +-pi; near 0
    mag = torch.linalg.norm(raw, dim=-1).clamp_min(1e-6)
    total, _ = P.PhaseLoss(conf_weight=0.1, num_bins=Q.L)(raw / mag.unsqueeze(-1), torch.tensor([[64], [64], [0]]), mag)
    total.backward()
    assert torch.isfinite(raw.grad).all()


def test_every_bin_goes_to_its_angle_and_back_at_the_wrap_too():
    head = P.PhaseHead(8)
    bins = torch.arange(Q.L)
    a = head.bins_to_angle(bins)
    back = head.quantize_phase(torch.stack([torch.cos(a), torch.sin(a)], dim=-1))
    assert torch.equal(back, bins)
    just_below = torch.tensor(2 * math.pi - 1e-4)                        # rounds to bin 128, which is bin 0
    assert int(head.quantize_phase(torch.stack([torch.cos(just_below), torch.sin(just_below)]))) == 0
    noisy = a + (torch.rand(Q.L) - 0.5) * (2 * math.pi / Q.L) * 0.9      # within half a bin
    assert torch.equal(head.quantize_phase(torch.stack([torch.cos(noisy), torch.sin(noisy)], dim=-1)), bins)


def test_the_calibration_term_cannot_turn_a_predicted_angle():
    torch.manual_seed(1)
    raw = torch.randn(6, Q.K, 2, requires_grad=True)
    mag = torch.linalg.norm(raw, dim=-1).clamp_min(1e-6)
    phasor = raw / mag.unsqueeze(-1)
    target = torch.randint(0, Q.L, (6, Q.K))
    without, parts_only = P.PhaseLoss(conf_weight=0.0)(phasor, target, mag)
    total, parts = P.PhaseLoss(conf_weight=1.0)(phasor, target, mag)
    (total - without).backward()                                         # the calibration term alone
    g = raw.grad
    unit = raw.detach() / raw.detach().norm(dim=-1, keepdim=True)
    turning = g - (g * unit).sum(dim=-1, keepdim=True) * unit
    assert turning.abs().max() < 1e-6 and g.abs().max() > 0              # it moves the length, never the angle
    assert not parts["block_agreement"].requires_grad                    # the target is detached
    assert torch.equal(parts_only["block_agreement"], parts["block_agreement"])


def test_t2_is_the_counts_code_bit_for_bit_and_one_of_128_a_block():
    a, b = Q.entity_bins("Q90"), Q.entity_bins("Q142")
    assert a.shape == (Q.K,) and a.dtype == np.uint8 and a.max() < Q.L and not np.array_equal(a, b)
    assert np.array_equal(a, Q.entity_bins("Q90"))
    import hashlib
    seed = int.from_bytes(hashlib.blake2b(b"e:Q90", digest_size=8).digest(), "little") % (2**63)
    assert np.array_equal(a, np.random.default_rng(seed).integers(0, 128, size=80).astype(np.uint8))


def test_arm_c_starts_at_one_and_its_confidence_is_the_top_probability():
    head = P.BinHead(16)
    logits = torch.zeros(3, Q.K, Q.L)
    total, parts = head.loss(logits, torch.randint(0, Q.L, (3, Q.K)))
    assert abs(float(total) - 1.0) < 1e-6
    logits[0, :, 7] = 5.0
    bins, conf = head.predict(logits)
    p7 = math.exp(5.0) / (math.exp(5.0) + 127)
    assert int(bins[0, 0]) == 7 and abs(float(conf[0, 0]) - p7) < 1e-6
    assert abs(float(conf[1, 0]) - 1 / 128) < 1e-6


def test_cleanup_picks_the_most_agreeing_item_and_calls_a_tie_wrong():
    codes = Q.pool_codes([f"Q{i}" for i in range(1, 2001)])
    cl = Q.Cleanup(codes)
    assert cl.pick(codes[41]) == (41, 80)
    noisy = codes[7].copy()
    noisy[:30] = (noisy[:30].astype(int) + 1) % Q.L                     # 30 blocks wrong: still item 7
    assert cl.pick(noisy) == (7, 50)
    twins = np.stack([codes[0], codes[0]])                               # two items with one code
    assert Q.Cleanup(twins).pick(codes[0]) == (-1, 80)
    brute = (codes == noisy[None, :]).sum(axis=1)
    assert np.array_equal(cl.agreements(noisy), brute)
