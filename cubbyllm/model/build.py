"""cubbyllm/model/build.py -- the model a checkpoint's meta describes (``validation/train_base.py`` builds it to train,
the 450M's loci reader to read; order 0031 moved it here, verbatim but for the trainer's gradient checkpointing,
now an argument).

Wired: WIRED (the loci reader; the trainer imports it).
"""
from __future__ import annotations

import torch

from ..core.config import CubbyConfig
from ..core.context import FrozenSlotRouter
from ..core.device import move_model
from ..core.generation import BasisHyperGenerator, SnapshotHardener
from .assembly import CubbyModel
from .backbone import HybridBackbone
from .binding import BindingHead
from .memory import MemoryLayer
from .vocab import HybridEmbedding, TopKRetrievalHead

__wiring__ = "WIRED"


def build_model(meta: dict, dev, seed: int = 0, grad_checkpoint: bool = False) -> CubbyModel:
    """The model a checkpoint's ``meta`` describes, on ``dev``; ``grad_checkpoint``: the trainer's flag."""
    torch.manual_seed(seed)
    d, n_layers, v = meta["D"], meta["L"], meta["vocab"]
    cfg = CubbyConfig(d_model=d, n_layers=n_layers, ctx_dim=meta["ctx"], vocab_core=v)
    ctx_src = FrozenSlotRouter(input_dim=d, n_slots=meta["slots"],
                               ctx_dim=meta["ctx"]).freeze()
    bb = HybridBackbone(d, n_layers, attn_every=meta["attn_every"],
                        ffn_mult=meta.get("ffn_mult", 2),
                        window=meta["window"], heads=meta["heads"],
                        kv_heads=meta.get("kv_heads"),
                        anchor_every=int(meta.get("anchor_every", 0) or 0),
                        anchor_window=int(meta.get("anchor_window", 2048)),
                        mem_every=int(meta.get("mem_every", 0) or 0),
                        mem_topk=int(meta.get("mem_topk", 8)), mem_key=int(meta.get("mem_key", 64)),
                        highway=str(meta.get("highway", "off")),   # order 0107; absent = off
                        conv=int(meta.get("conv", 0)),              # order 0108; absent = none
                        out_gate=str(meta.get("out_gate", "off")),
                        grad_checkpoint=grad_checkpoint)
    mem = MemoryLayer(BasisHyperGenerator(ctx_dim=meta["ctx"], d_model=d,
                                          n_layers=n_layers, n_basis=meta["gen_basis"],
                                          rank=meta["gen_rank"]),
                      SnapshotHardener(), d_model=d)
    bind = BindingHead()
    emb = HybridEmbedding(v, d)
    tied = bool(meta.get("tie_embed", False))
    if tied:
        # Order 0144, guard 2a: the shared table starts at rows of norm 1, not sqrt(d). h carries the input token's
        # own row through the residual, so the tied head (1/sqrt(d)) scored that token at |e|^2/sqrt(d) = sqrt(d):
        # it was the top logit at every position and the first loss was sqrt(d) (22.6 at d 512, 39 at d 1,536), not
        # ln(V). Scaled, it scores 1/sqrt(d) and the first loss is ln(V) at every width (validation/logs/
        # first_loss_0144_2026-12-24.json); in place, so no random draw moves. A loaded checkpoint replaces it; the
        # separate-tables arm is untouched.
        with torch.no_grad():
            emb.core.weight.mul_(float(d) ** -0.5)
    head = (TopKRetrievalHead(emb.core.weight, learnable=True, tied_to=emb.core)
            if tied else TopKRetrievalHead(torch.randn(v, d) * 0.02, learnable=True))
    sp = spatial_link(meta)
    model = CubbyModel(
        config=cfg, context_source=ctx_src, backbone=bb, memory=mem,
        binding=bind, embedding=emb, head=head, retrieval_k=v, spatial=sp,
    )
    move_model(model, dev)
    return model


def spatial_link(meta: dict):
    """The spatial link the meta asks for, or None (``meta["spatial"] = {scale, seed}``)."""
    sp = meta.get("spatial")
    if not sp:
        return None
    from .spatial import SpatialLink
    return SpatialLink(meta["D"], scale=float(sp.get("scale", 2.0)), seed=int(sp.get("seed", 0)),
                       at=int(sp.get("at", meta["L"] // 2)), query=str(sp.get("query", "learned")),
                       bind=str(sp.get("bind", "placed")), copy=sp.get("copy"),   # copy: absent = no copy path
                       copy_tau=float(sp.get("copy_tau", 3.0)), copy_ring=int(sp.get("copy_ring", 256)),
                       copy_beta=sp.get("copy_beta"),                    # copy_beta: absent = the gate sees h alone
                       key=sp.get("key"), key_pieces=int(sp.get("key_pieces", 16)),   # key: absent = places (order 0006)
                       pointer_window=int(sp.get("pointer_window", 16)), pointer_dim=int(sp.get("pointer_dim", 64)),
                       copy_refuse=sp.get("copy_refuse"))                # copy_refuse: absent = the mix (order 0022)
