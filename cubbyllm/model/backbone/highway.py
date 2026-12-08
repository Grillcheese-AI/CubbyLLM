"""Highway gates in place of a MinGRU layer's norms (order 0107, H-D6): ``highway="off"|"mixer"|"both"``.

The claim under test: a highway connection is a residual with one more linear layer on the input. Here the gate
reads the layer's input only, ``o = sigmoid(W_o x + b_o)``, and mixes, ``y = o * f(x) + (1 - o) * x``, with no norm in
front of ``f``. It never enters the recurrence: the scan receives exactly the tensors it receives today, so the
parallel scan, ``step()`` and the fixed-size decode state are unchanged.

- ``"off"`` (the default): today's layer, RMSNorm -> mixer -> +x, RMSNorm -> SwiGLU -> +x. Nothing here is built.
- ``"mixer"``: on the MinGRU layers the mixer's norm and residual become the gate (``HighwayMixer``); SwiGLU keeps its
  norm and residual.
- ``"both"``: SwiGLU's too, with a gate of its own (``HighwayFFN``).
Attention layers are unchanged in every arm.

**How it fits the backbones unchanged.** Their layer is ``x = x + m(n1(x))`` then ``x = x + f(n2(x))``. A gated
module returns ``o * (f(x) - x)`` and its norm is ``nn.Identity``, so the backbone's own residual line gives
``x + o * (f(x) - x) = o * f(x) + (1 - o) * x``, in ``forward`` and in ``step`` alike.

**The gate's bias starts at -1**, as highway networks start (Srivastava et al., 2015): ``sigmoid(-1)`` is about
0.27, so a new layer passes mostly its input. **The mixer's projections are one (d, 4d) linear**: the gate, the value,
the retention and the highway gate, in that order. On CUDA with ``CB_MINGRU_TRITON=1`` the fused scan takes the first
three as today. Each block has the same initial distribution as four separate (d, d) linears (fan-in d).

**Matched size** (``ffn_hidden``): SwiGLU's hidden width on the MinGRU layers is trimmed so a layer has today's
parameters: the gate adds d^2 + d and drops a norm's d, so ``mixer`` trims d/3 and ``both`` 2d/3 (rounded); the
output gate's d^2 trims another d/3.

**Order 0108's two additions** (H-D7), on the MinGRU mixer:
- ``conv=4``: a causal depthwise conv of width 4 on the value path, before the ``tanh`` (``v' = conv4(W_v x)``). Its
  weight (d, 4) starts as the identity, the current token's tap (the last) at 1 and the others 0, so a new layer
  starts as without it. ``step()`` carries the three past values: the state becomes one (B, 4, d) buffer, row 0 the
  recurrence's h and rows 1-3 the past values, oldest first. Still fixed in size.
- ``out_gate="silu"``: ``m = h * SiLU(W_s x)`` before the highway mix. The projection becomes (d, 5d): g, v,
  retention, s, o, in that order (without it, 0107's (d, 4d) exactly).
The fused kernel takes g, v' and the retention as today.

**With ``highway`` off** (0108's arm 3): either addition gives today's layer, both norms and residuals, with an
ungated mixer (``gated=False``) in place of ``_MinGRUMixer``: one (d, 3d) projection (g, v, retention; (d, 4d) with
s), no highway gate, the output ``m`` itself. SwiGLU keeps the output gate's d/3 trim. With the conv at its identity
and no output gate it is today's mixer exactly (the same three linears, stacked).

Wired: WIRED (``HybridBackbone`` and ``MinGRUBackbone`` build their MinGRU layers through ``layer``; ``"off"`` by
default, so nothing served changes).
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from ...core.protocols import Wiring
from . import mingru as _m

MODES = ("off", "mixer", "both")
CONVS = (0, 4)
OUT_GATES = ("off", "silu")
GATE_BIAS = -1.0


def check(mode: str, conv: int = 0, out_gate: str = "off") -> str:
    if mode not in MODES:
        raise ValueError(f"highway must be one of {MODES}, not {mode!r}")
    if int(conv) not in CONVS or out_gate not in OUT_GATES:
        raise ValueError(f"conv must be one of {CONVS} and out_gate one of {OUT_GATES}, not {conv!r}, {out_gate!r}")
    return mode


def today(mode: str, conv: int = 0, out_gate: str = "off") -> bool:
    """True when the MinGRU layers are today's exactly (nothing of 0107 / 0108 is on)."""
    return check(mode, conv, out_gate) == "off" and not int(conv) and out_gate == "off"


def ffn_hidden(d: int, mode: str, mult: int = 2, out_gate: str = "off") -> int:
    """SwiGLU's hidden width on a MinGRU layer, so the layer's parameters match today's (``off``: ``d * mult``)."""
    thirds = {"off": 0, "mixer": 1, "both": 2}[check(mode, 0, out_gate)] + (out_gate == "silu")
    return round(d * mult - thirds * d / 3)


class SwiGLU(nn.Module):
    """``mingru._SwiGLU`` with an explicit hidden width (the trim); the same parameter names."""

    def __init__(self, d: int, hidden: int):
        super().__init__()
        self.g = nn.Linear(d, hidden, bias=False)
        self.u = nn.Linear(d, hidden, bias=False)
        self.o = nn.Linear(hidden, d, bias=False)

    def forward(self, x):
        return self.o(F.silu(self.g(x)) * self.u(x))


class HighwayMixer(nn.Module):
    """The MinGRU mixer with a highway gate; returns ``o * (mixer(x) - x)`` (its norm is the identity).
    ``gated=False`` (highway off, 0108's arm 3): no gate row, and it returns ``mixer(x)`` for today's residual."""

    def __init__(self, d: int, conv: int = 0, out_gate: str = "off", gated: bool = True):
        super().__init__()
        check("mixer", conv, out_gate)
        self.d, self.k, self.out_gate, self.gated = int(d), int(conv), out_gate, bool(gated)
        n = 3 + (out_gate == "silu") + self.gated
        self.proj = nn.Linear(d, n * d)
        with torch.no_grad():
            self.proj.bias[2 * d:3 * d].fill_(1.0)     # the retention: ~0.73 at init, as today's proj_d
            if self.gated:
                self.proj.bias[(n - 1) * d:].fill_(GATE_BIAS)    # the gate: passes mostly the input at init
        if self.k:
            w = torch.zeros(d, self.k)
            w[:, -1] = 1.0                             # the identity: the current token's tap
            self.conv = nn.Parameter(w)

    def parts(self, x):
        """(g, v, retention, s or None, gate or None) pre-activations; g, v (before the conv) and the retention feed
        the scan."""
        p = list(self.proj(x).split(self.d, dim=-1))
        s = p.pop(3) if self.out_gate == "silu" else None
        return (*p[:3], s, p[3] if self.gated else None)

    def _conv(self, v):
        """(B, S, d) -> the causal depthwise conv, the current token on the last tap."""
        x = F.pad(v.transpose(1, 2), (self.k - 1, 0))
        return F.conv1d(x, self.conv.unsqueeze(1), groups=self.d).transpose(1, 2)

    def _out(self, h, s, o, x):
        m = h if s is None else h * F.silu(s)
        return m if o is None else torch.sigmoid(o) * (m - x)

    def forward(self, x):
        g, v, r, s, o = self.parts(x)
        if self.k:
            v = self._conv(v)
        if _m.TRITON and x.is_cuda:
            from .mingru_triton import AVAILABLE, mingru_scan
            if AVAILABLE:
                return self._out(mingru_scan(g, v, r), s, o, x)
        y = _m._log_domain_scan(torch.sigmoid(g) * torch.tanh(v), 0.001 + 0.998 * torch.sigmoid(r))
        return self._out(y, s, o, x)

    def step(self, x_t, h_prev=None):
        """One token: the recurrence exactly as ``_MinGRUMixer.step`` (the state one buffer, updated in place and
        returned), then the output gate and the highway gate. -> (o * (m - x_t), state)."""
        g, v, r, s, o = self.parts(x_t)
        st = self.init_state(x_t.shape[0], x_t.device, x_t.dtype) if h_prev is None else h_prev
        h = st[:, 0] if self.k else st
        if self.k:
            past = st[:, 1:]                           # (B, k-1, d), oldest first
            v_in = v
            v = (past * self.conv[:, :-1].t()).sum(1) + v_in * self.conv[:, -1]
            past.copy_(torch.cat([past[:, 1:], v_in.unsqueeze(1)], 1))
        h.mul_(0.001 + 0.998 * torch.sigmoid(r)).add_(torch.sigmoid(g) * torch.tanh(v))
        return self._out(h, s, o, x_t), st

    def init_state(self, batch: int, device=None, dtype=None):
        shape = (batch, self.k, self.d) if self.k else (batch, self.d)
        return torch.zeros(shape, device=device, dtype=dtype)


class HighwayFFN(nn.Module):
    """SwiGLU with a highway gate of its own; returns ``o * (ffn(x) - x)`` (its norm is the identity)."""

    def __init__(self, d: int, hidden: int):
        super().__init__()
        self.ffn = SwiGLU(d, hidden)
        self.gate = nn.Linear(d, d)
        with torch.no_grad():
            self.gate.bias.fill_(GATE_BIAS)

    def forward(self, x):
        return torch.sigmoid(self.gate(x)) * (self.ffn(x) - x)


def layer(d: int, mode: str, mult: int = 2, conv: int = 0, out_gate: str = "off") -> tuple:
    """A MinGRU layer's (n1, mixer, n2, ffn) for ``mode``; ``"off"`` without the additions gives today's modules
    exactly, with them today's norms and residuals around an ungated mixer (0108's arm 3)."""
    if today(mode, conv, out_gate):
        return _m._RMSNorm(d), _m._MinGRUMixer(d), _m._RMSNorm(d), _m._SwiGLU(d, mult)
    h = ffn_hidden(d, mode, mult, out_gate)
    if mode == "off":
        return _m._RMSNorm(d), HighwayMixer(d, conv, out_gate, gated=False), _m._RMSNorm(d), SwiGLU(d, h)
    mix = HighwayMixer(d, conv, out_gate)
    if mode == "mixer":
        return nn.Identity(), mix, _m._RMSNorm(d), SwiGLU(d, h)
    return nn.Identity(), mix, nn.Identity(), HighwayFFN(d, h)


__all__ = ["HighwayFFN", "HighwayMixer", "MODES", "SwiGLU", "ffn_hidden", "layer", "today"]
__wiring__ = Wiring.WIRED
