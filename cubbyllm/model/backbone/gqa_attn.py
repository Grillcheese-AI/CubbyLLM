"""Grouped-query attention (GQA) and long-range anchor layers (order 0143).

Wired: WIRED (``HybridBackbone`` builds its attention layers through ``make_attn``; when ``kv_heads is None``
and ``anchor_every <= 0``, it returns ``_WindowedAttnMixer`` unchanged).

Why:
- GQA (``kv_heads < heads``) cuts QKV parameters and KV-ring memory while preserving multi-head query capacity
  (e.g. ``heads=8, kv_heads=2`` at ``d=512`` or ``heads=16, kv_heads=4`` at ``d=1024``, ``head_dim=64``).
- Anchor layers (every ``anchor_every``-th attention layer, 1-indexed) use a larger preallocated ring window
  (``anchor_window``, e.g. ``2048``) so prompts longer than the local sliding window remain reachable, while
  still obeying the capture-safe fixed-buffer ``step()`` contract from token 1.
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from ...core.protocols import Wiring

__wiring__ = Wiring.WIRED


def _sdpa_gqa(q, k, v, attn_mask=None, is_causal: bool = False):
    if q.shape[1] == k.shape[1]:
        return F.scaled_dot_product_attention(q, k, v, attn_mask=attn_mask, is_causal=is_causal)
    try:
        return F.scaled_dot_product_attention(q, k, v, attn_mask=attn_mask, is_causal=is_causal, enable_gqa=True)
    except TypeError:
        g = q.shape[1] // k.shape[1]
        return F.scaled_dot_product_attention(
            q, k.repeat_interleave(g, dim=1), v.repeat_interleave(g, dim=1),
            attn_mask=attn_mask, is_causal=is_causal,
        )


def is_anchor(attn_rank: int, anchor_every: int) -> bool:
    """True for every ``anchor_every``-th attention layer (0-based ``attn_rank``: rank 2 for every 3)."""
    n = int(anchor_every)
    return n > 0 and (int(attn_rank) + 1) % n == 0


class GQAAttnMixer(nn.Module):
    """Causal grouped-query attention with a fixed-size capture-safe KV ring."""

    def __init__(self, d: int, heads: int = 8, kv_heads: int | None = None, window: int = 512):
        super().__init__()
        heads = int(heads)
        kv_h = heads if kv_heads is None else int(kv_heads)
        if d % heads:
            raise ValueError(f"d_model {d} not divisible by heads {heads}")
        dh = d // heads
        if dh % 2:
            raise ValueError(f"head dim {dh} must be even for RoPE")
        if kv_h < 1 or heads % kv_h:
            raise ValueError(f"heads {heads} must be a positive multiple of kv_heads {kv_h}")
        self.h = heads
        self.kv_h = kv_h
        self.group = heads // kv_h
        self.dh = dh
        self.window = int(window)
        self.q_dim = self.h * self.dh
        self.kv_dim = self.kv_h * self.dh
        self.qkv = nn.Linear(d, self.q_dim + 2 * self.kv_dim, bias=False)
        self.o = nn.Linear(d, d, bias=False)

    def forward(self, x):
        from . import hybrid as _hb

        B, S, d = x.shape
        q, k, v = self.qkv(x).split((self.q_dim, self.kv_dim, self.kv_dim), dim=-1)
        q = q.view(B, S, self.h, self.dh).transpose(1, 2)
        k = k.view(B, S, self.kv_h, self.dh).transpose(1, 2)
        v = v.view(B, S, self.kv_h, self.dh).transpose(1, 2)
        cos, sin = _hb._rope_tables(self.dh, torch.arange(S, device=x.device), x.device)
        cos, sin = cos.view(1, 1, S, self.dh), sin.view(1, 1, S, self.dh)
        q, k = _hb._apply_rope(q, cos, sin), _hb._apply_rope(k, cos, sin)

        if S <= self.window:
            o = _sdpa_gqa(q, k, v, is_causal=True)
        elif _hb._WindowedAttnMixer._use_flex(x):
            bm = _hb._window_block_mask(S, self.window, str(x.device))
            o = _hb.flex_attention(
                q, k, v, block_mask=bm,
                enable_gqa=(self.kv_h < self.h),
                kernel_options=_hb.FLEX_OPTS,
            )
        else:
            idx = torch.arange(S, device=x.device)
            mask = (idx[:, None] >= idx[None, :]) & (idx[:, None] - idx[None, :] < self.window)
            o = _sdpa_gqa(q, k, v, attn_mask=mask)
        return self.o(o.transpose(1, 2).reshape(B, S, d))

    def init_state(self, batch: int, device=None, dtype=None):
        """Preallocate fixed-shape decode ring buffers once (capture-safe from token 1)."""
        z = dict(device=device)
        k_ring = torch.zeros(batch, self.kv_h, self.window, self.dh, dtype=dtype, **z)
        return (
            k_ring,
            torch.zeros_like(k_ring),
            torch.zeros((), **z),
            torch.zeros(1, dtype=torch.int64, **z),
            torch.full((self.window,), float("-inf"), **z),
            torch.ones(1, dtype=torch.int64, **z),
        )

    def step(self, x_t, cache=None):
        """One token through the capture-safe KV ring (in-place updates, zero allocations)."""
        from . import hybrid as _hb

        B, d = x_t.shape
        W = self.window
        state = self.init_state(B, x_t.device, x_t.dtype) if cache is None else cache
        k_ring, v_ring, pos, slot, live, one = state
        q, k, v = self.qkv(x_t).split((self.q_dim, self.kv_dim, self.kv_dim), dim=-1)
        q = q.view(B, self.h, 1, self.dh)
        k = k.view(B, self.kv_h, 1, self.dh)
        v = v.view(B, self.kv_h, 1, self.dh)
        cos, sin = _hb._rope_tables(self.dh, pos.reshape(1), x_t.device)
        cos, sin = cos.view(1, 1, 1, self.dh), sin.view(1, 1, 1, self.dh)
        q, k = _hb._apply_rope(q, cos, sin), _hb._apply_rope(k, cos, sin)
        k_ring.index_copy_(2, slot, k)
        v_ring.index_copy_(2, slot, v)
        live.index_fill_(0, slot, 0.0)
        o = _sdpa_gqa(q, k_ring, v_ring, attn_mask=live.view(1, 1, 1, W))
        slot.copy_(torch.remainder(slot + one, W))
        pos.add_(1.0)
        return self.o(o.reshape(B, d)), state


def make_attn(
    d: int,
    heads: int,
    window: int,
    *,
    attn_rank: int = 0,
    kv_heads: int | None = None,
    anchor_every: int = 0,
    anchor_window: int = 2048,
):
    """Build today's ``_WindowedAttnMixer`` when flags are off, else ``GQAAttnMixer``."""
    from .hybrid import _WindowedAttnMixer

    if kv_heads is None and int(anchor_every) <= 0:
        return _WindowedAttnMixer(d, heads, window)
    w = int(anchor_window) if is_anchor(attn_rank, int(anchor_every)) else int(window)
    return GQAAttnMixer(d, heads=heads, kv_heads=kv_heads, window=w)


__all__ = ["GQAAttnMixer", "is_anchor", "make_attn"]
