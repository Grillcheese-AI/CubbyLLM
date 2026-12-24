"""Order 0143 tests: GQA, long-range anchor layers, tied output head, causality, and notebook validity."""
from __future__ import annotations

import json
import math
import pathlib

import pytest

torch = pytest.importorskip("torch")
import torch.nn.functional as F  # noqa: E402

from cubbyllm.core.config import CubbyConfig  # noqa: E402
from cubbyllm.core.context import FrozenSlotRouter  # noqa: E402
from cubbyllm.core.device import move_model  # noqa: E402
from cubbyllm.core.generation import BasisHyperGenerator, SnapshotHardener  # noqa: E402
from cubbyllm.model.assembly import CubbyModel  # noqa: E402
from cubbyllm.model.backbone import GQAAttnMixer, HybridBackbone  # noqa: E402
from cubbyllm.model.backbone.hybrid import _WindowedAttnMixer  # noqa: E402
from cubbyllm.model.binding import BindingHead  # noqa: E402
from cubbyllm.model.memory import MemoryLayer  # noqa: E402
from cubbyllm.model.vocab import HybridEmbedding, TopKRetrievalHead  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[3]


def _walk_tensors(v):
    if torch.is_tensor(v):
        return [v]
    if isinstance(v, (list, tuple)):
        return [t for x in v for t in _walk_tensors(x)]
    if isinstance(v, dict):
        return [t for k in sorted(v, key=str) for t in _walk_tensors(v[k])]
    return []


def _shapes(state):
    return [tuple(t.shape) for t in _walk_tensors(state)]


def test_flags_off_uses_windowed_attn_mixer():
    bb = HybridBackbone(32, n_layers=4, attn_every=2, window=8, heads=4)
    attn_layers = [m for m, a in zip(bb.mix, bb.is_attn) if a]
    assert attn_layers and all(isinstance(m, _WindowedAttnMixer) for m in attn_layers)


def test_gqa_anchor_step_matches_forward_and_wraps_rings():
    torch.manual_seed(0)
    bb = HybridBackbone(
        64, n_layers=8, attn_every=3, window=8, heads=8,
        kv_heads=2, anchor_every=3, anchor_window=24, conv=4, out_gate="silu",
    )
    assert isinstance(bb.mix[0], GQAAttnMixer) and bb.mix[0].window == 8
    assert isinstance(bb.mix[3], GQAAttnMixer) and bb.mix[3].window == 8
    assert isinstance(bb.mix[6], GQAAttnMixer) and bb.mix[6].window == 24

    S = 32
    x = torch.randn(2, S, 64)
    with torch.no_grad():
        parallel = bb.forward(x)
        state, outs = None, []
        for t in range(S):
            y, state = bb.step(x[:, t], state)
            outs.append(y)
        incremental = torch.stack(outs, dim=1)
    assert torch.allclose(parallel, incremental, atol=1e-4), (
        f"max |diff| = {(parallel - incremental).abs().max():.2e}"
    )


def test_gqa_anchor_capture_safety_contract():
    torch.manual_seed(0)
    bb = HybridBackbone(
        64, n_layers=8, attn_every=3, window=8, heads=8,
        kv_heads=2, anchor_every=3, anchor_window=24, conv=4, out_gate="silu",
    )
    with torch.no_grad():
        _, state = bb.step(torch.randn(1, 64), None)
        first_shapes = _shapes(state)
        first_ids = [id(t) for t in _walk_tensors(state)]
        for s in state:
            if isinstance(s, tuple):
                assert torch.is_tensor(s[2]) and s[2].dtype is torch.float32
                assert torch.is_tensor(s[3]) and s[3].dtype is torch.int64
                assert torch.is_tensor(s[5]) and s[5].dtype is torch.int64
        for _ in range(32):
            _, state = bb.step(torch.randn(1, 64), state)
            assert _shapes(state) == first_shapes
            assert [id(t) for t in _walk_tensors(state)] == first_ids


def test_gqa_anchor_reduces_qkv_params_and_kv_floats():
    d, L, heads, window = 64, 8, 8, 8
    ref = HybridBackbone(d, n_layers=L, attn_every=3, window=window, heads=heads)
    gqa = HybridBackbone(
        d, n_layers=L, attn_every=3, window=window, heads=heads,
        kv_heads=2, anchor_every=3, anchor_window=32,
    )
    ref_qkv = sum(m.qkv.weight.numel() for m, a in zip(ref.mix, ref.is_attn) if a)
    gqa_qkv = sum(m.qkv.weight.numel() for m, a in zip(gqa.mix, gqa.is_attn) if a)
    assert gqa_qkv * 2 == ref_qkv

    ref_k = sum(s[0].numel() for s in ref.init_state(1) if isinstance(s, tuple))
    gqa_k = sum(s[0].numel() for s in gqa.init_state(1) if isinstance(s, tuple))
    assert ref_k == 1536
    assert gqa_k == 768
    assert gqa_k * 2 == ref_k


def _tiny_tied_model(vocab: int = 256, d: int = 64):
    torch.manual_seed(0)
    cfg = CubbyConfig(d_model=d, n_layers=8, ctx_dim=16, vocab_core=vocab)
    emb = HybridEmbedding(vocab, d)
    head = TopKRetrievalHead(emb.core.weight, learnable=True, tied_to=emb.core)
    model = CubbyModel(
        config=cfg,
        context_source=FrozenSlotRouter(input_dim=d, n_slots=4, ctx_dim=16).freeze(),
        backbone=HybridBackbone(
            d, n_layers=8, attn_every=3, window=8, heads=8,
            kv_heads=2, anchor_every=3, anchor_window=24, conv=4, out_gate="silu",
        ),
        memory=MemoryLayer(BasisHyperGenerator(ctx_dim=16, d_model=d, n_layers=8, n_basis=4, rank=4),
                           SnapshotHardener(), d_model=d),
        binding=BindingHead(),
        embedding=emb,
        head=head,
        retrieval_k=vocab,
    )
    return move_model(model, torch.device("cpu"))


def test_whole_model_causality_with_gqa_anchor_and_tied_head():
    model = _tiny_tied_model()
    toks = torch.randint(0, 256, (2, 28))
    perturbed = toks.clone()
    perturbed[:, 15:] = (perturbed[:, 15:] + 7) % 256
    with torch.no_grad():
        a = model.forward(toks)
        b = model.forward(perturbed)
    assert torch.equal(a[:, :15], b[:, :15])


def test_tied_head_lifecycle_optimizer_ce_and_quantize(monkeypatch):
    V, d = 4096, 64
    model = _tiny_tied_model(vocab=V, d=d)
    assert model.head._codes() is model.embedding.core.weight
    params = list(model.parameters())
    assert len(params) == len({id(p) for p in params})
    assert list(model.head.parameters()) == []

    # Step-0 CE scale sanity check on random unit-norm queries
    with torch.no_grad():
        q = F.normalize(torch.randn(8, d), dim=-1) * math.sqrt(d)
        y = torch.randint(0, V, (8,))
        ce = float(F.cross_entropy(model.head.logits(q, V), y))
    assert abs(ce - math.log(V)) < 1.5, f"step-0 CE {ce:.3f} far from ln(V)={math.log(V):.3f}"

    # Optimizer step updates embedding.core.weight cleanly from both paths
    before = model.embedding.core.weight.detach().clone()
    opt = torch.optim.AdamW(params, lr=1e-3)
    x = torch.randint(0, V, (1, 8))
    t = torch.randint(0, V, (1, 8))
    loss = F.cross_entropy(model.forward(x).reshape(-1, V), t.reshape(-1))
    opt.zero_grad()
    loss.backward()
    opt.step()
    assert not torch.equal(model.embedding.core.weight, before)

    # quantize_() detaches cleanly without mutating emb.core.weight out of float32
    from cubbyllm import ops
    monkeypatch.setattr(ops, "int8_weight_only", lambda w: w.detach().clone() * 0.5)
    model.head.quantize_()
    assert model.head.tied is False
    assert model.embedding.core.weight.dtype is torch.float32
    assert model.head._codes() is not model.embedding.core.weight


def test_base_v2_0143_notebook_is_valid():
    nb_path = ROOT / "notebooks" / "base_v2_0143.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    assert len(nb["cells"]) >= 6
    text = "\n".join("".join(c.get("source", [])) for c in nb["cells"])
    for needle in ("off", "gqa_anchor", "v2_tied", "2048", "CB_TIE_EMBED", "CB_ANCHOR_EVERY", "CB_KV_HEADS"):
        assert needle in text, f"missing {needle!r} in notebook"


def test_build_model_rng_order_matches_reference_across_untied_and_tied():
    from cubbyllm.model.build import build_model

    base_meta = {
        "D": 32, "L": 8, "vocab": 128, "ctx": 16, "slots": 4,
        "attn_every": 3, "window": 8, "heads": 8, "gen_basis": 4, "gen_rank": 4,
    }
    tied_meta = {**base_meta, "kv_heads": 2, "anchor_every": 3, "anchor_window": 24,
                 "conv": 4, "out_gate": "silu", "tie_embed": True, "ffn_mult": 3}

    # Build reference directly in the original left-to-right order
    torch.manual_seed(0)
    ref_ctx = FrozenSlotRouter(input_dim=32, n_slots=4, ctx_dim=16).freeze()
    ref_bb = HybridBackbone(32, 8, attn_every=3, window=8, heads=8)
    ref_mem = MemoryLayer(BasisHyperGenerator(ctx_dim=16, d_model=32, n_layers=8, n_basis=4, rank=4),
                          SnapshotHardener(), d_model=32)
    ref_bind = BindingHead()
    ref_emb = HybridEmbedding(128, 32)
    ref_head = TopKRetrievalHead(torch.randn(128, 32) * 0.02, learnable=True)
    ref = CubbyModel(CubbyConfig(d_model=32, n_layers=8, ctx_dim=16, vocab_core=128),
                     ref_ctx, ref_bb, ref_mem, ref_bind, ref_emb, ref_head, retrieval_k=128)

    got = build_model(base_meta, torch.device("cpu"), seed=0)
    for p_ref, p_got in zip(ref.parameters(), got.parameters()):
        assert torch.equal(p_ref, p_got)

    tied = build_model(tied_meta, torch.device("cpu"), seed=0)
    assert tied.head._codes() is tied.embedding.core.weight
    k_shapes = [tuple(s[0].shape) for s in tied.backbone.init_state(1) if isinstance(s, tuple)]
    assert k_shapes == [(1, 2, 8, 4), (1, 2, 8, 4), (1, 2, 24, 4)]
