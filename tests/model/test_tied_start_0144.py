"""Order 0144, guard 2a: the tied arm's first loss is ln(V), at every width.

Before, the shared table kept ``nn.Embedding``'s N(0, 1) rows (norm sqrt(d)); h carries the input token's own row
through the residual, so the tied head (1/sqrt(d)) scored that token at sqrt(d), it was the top logit at every
position, and the first loss was sqrt(d) (22.6 at d 512), not ln(V) (``validation/logs/first_loss_0144_2026-12-24.json``).
Pinned: the first loss on untrained weights within 0.5 of ln(V) at two widths, the input token no longer the top
logit, the table's rows of norm about 1, the head still sharing the table, and the separate-tables arm unchanged.
"""
from __future__ import annotations

import math

import pytest

torch = pytest.importorskip("torch")
F = torch.nn.functional

V = 4096


def _meta(d: int, tied: bool) -> dict:
    meta = {"D": d, "L": 3, "vocab": V, "vocab_real": V, "ctx": 16, "slots": 4, "attn_every": 3, "window": 32,
            "heads": 4, "gen_basis": 4, "gen_rank": 4, "kv_heads": 2, "anchor_every": 3, "anchor_window": 64,
            "conv": 4, "out_gate": "silu", "ffn_mult": 3}
    if tied:
        meta["tie_embed"] = True
    return meta


def _first(d: int, tied: bool):
    from cubbyllm.model.build import build_model
    model = build_model(_meta(d, tied), torch.device("cpu"), seed=0)
    ids = torch.randint(0, V, (1, 129), generator=torch.Generator().manual_seed(7))
    x, y = ids[:, :-1], ids[:, 1:]
    with torch.no_grad():
        logits = model.forward(x).float()[0]
    return model, float(F.cross_entropy(logits, y[0])), float((logits.argmax(1) == x[0]).float().mean())


@pytest.mark.parametrize("d", [128, 256])
def test_the_tied_arms_first_loss_is_ln_v_and_the_input_token_is_not_the_top_logit(d):
    model, loss, top_is_input = _first(d, tied=True)
    assert abs(loss - math.log(V)) <= 0.5, (d, loss)
    assert top_is_input < 0.5, (d, top_is_input)
    rows = model.embedding.core.weight.norm(dim=1).mean().item()
    assert 0.9 < rows < 1.1, rows                                    # rows of norm about 1, not sqrt(d)
    assert model.head._codes() is model.embedding.core.weight       # the head still shares the table


def test_the_unscaled_table_is_the_cause():
    """The same build with the table put back at N(0, 1): the input token tops every position and the loss is about
    sqrt(d) -- the defect this pins against, measured on the build itself."""
    model, _, _ = _first(256, tied=True)
    with torch.no_grad():
        model.embedding.core.weight.mul_(256 ** 0.5)
        ids = torch.randint(0, V, (1, 129), generator=torch.Generator().manual_seed(7))
        logits = model.forward(ids[:, :-1]).float()[0]
    assert float((logits.argmax(1) == ids[0, :-1]).float().mean()) > 0.95
    assert float(F.cross_entropy(logits, ids[0, 1:])) > math.log(V) + 3


def test_the_separate_tables_arm_is_untouched():
    """Weight for weight it is pinned by 0143's RNG-order test; here, its table keeps N(0, 1) rows of its own."""
    from cubbyllm.model.build import build_model
    a = build_model(_meta(128, tied=False), torch.device("cpu"), seed=0)
    assert a.embedding.core.weight.norm(dim=1).mean().item() > 10    # norm about sqrt(128) = 11.3
    assert a.head._codes() is not a.embedding.core.weight
