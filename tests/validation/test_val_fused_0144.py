"""Order 0144, guard 2a: the validation pass goes through the same fused loss as training (``CB_FUSED_CE=1``).

Unfused, the pilot's val held 8 x 2,048 x 128k logits and their fp32 copy: 18.0 GiB against 6.8 GiB in training.
Pinned: ``fused_ce.token_losses`` equals ``F.cross_entropy(..., reduction="none")`` position by position (chunks that
don't divide the positions, an ignored target); the trainer's ``tok_loss_fn`` gives the same per-token losses fused and
unfused, on a tied head (its 1/sqrt(d)) and on separate tables; and with the flag off it is the full path, as before.
"""
from __future__ import annotations

import os
import sys

import pytest
import torch
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VALIDATION = os.path.join(ROOT, "validation")
if VALIDATION not in sys.path:
    sys.path.insert(0, VALIDATION)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_base_hw_0108 as H  # noqa: E402  (today's meta, the tiny corpus and the run helper)

V2 = {"kv_heads": 1, "anchor_every": 1, "anchor_window": 8, "tie_embed": True}


def test_token_losses_equal_the_full_per_token_loss():
    from cubbyllm.model.vocab import fused_ce
    g = torch.Generator().manual_seed(0)
    h, w = torch.randn(3, 7, 16, generator=g), torch.randn(50, 16, generator=g)
    y = torch.randint(0, 50, (3, 7), generator=g)
    y[1, 2] = -100
    full = F.cross_entropy((h @ w.T).reshape(-1, 50), y.reshape(-1), reduction="none").reshape(y.shape)
    for chunk in (1, 4, 5, 64):
        got = fused_ce.token_losses(h, w, y, chunk=chunk)
        assert got.shape == y.shape and torch.allclose(got, full, atol=1e-5), chunk
    assert float(fused_ce.token_losses(h, w, y, chunk=4)[1, 2]) == 0.0
    keep = y != -100
    mean = fused_ce.chunked_cross_entropy(h, w, y, chunk=4)
    assert torch.allclose(fused_ce.token_losses(h, w, y)[keep].mean(), mean, atol=1e-5)


@pytest.mark.parametrize("extra", [V2, {}], ids=["tied", "separate"])
def test_the_trainers_val_loss_is_the_same_fused_and_unfused(monkeypatch, extra):
    tb = H._tb()
    m = tb.build_model(dict(H.TINY_META, **extra), torch.device("cpu"), 0)
    x = torch.randint(1, 40, (2, 12))
    y = torch.randint(1, 40, (2, 12))
    monkeypatch.delenv("CB_FUSED_CE", raising=False)
    full = tb.make_fns(m, H.TINY_META["vocab"], torch.device("cpu"))[1](x, y)
    monkeypatch.setenv("CB_FUSED_CE", "1")
    fused = tb.make_fns(m, H.TINY_META["vocab"], torch.device("cpu"))[1](x, y)
    assert fused.shape == full.shape == y.shape
    assert torch.allclose(fused, full, atol=1e-5)


def test_off_the_val_loss_is_the_full_path(monkeypatch):
    tb = H._tb()
    m = tb.build_model(dict(H.TINY_META, **V2), torch.device("cpu"), 0)
    x = torch.randint(1, 40, (2, 12))
    y = torch.randint(1, 40, (2, 12))
    monkeypatch.delenv("CB_FUSED_CE", raising=False)
    from cubbyllm.model.vocab import fused_ce
    called = []
    monkeypatch.setattr(fused_ce, "token_losses", lambda *a, **k: called.append(1))
    got = tb.make_fns(m, H.TINY_META["vocab"], torch.device("cpu"))[1](x, y)
    want = F.cross_entropy(tb.forward_batch(m, x).float().reshape(-1, H.TINY_META["vocab"]), y.reshape(-1),
                           reduction="none").reshape(y.shape)
    assert not called and torch.equal(got, want)
