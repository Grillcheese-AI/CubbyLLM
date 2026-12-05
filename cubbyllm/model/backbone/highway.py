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
parameters: the gate adds d^2 + d and drops a norm's d, so ``mixer`` trims d/3 and ``both`` 2d/3 (rounded).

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
GATE_BIAS = -1.0


def check(mode: str) -> str:
    if mode not in MODES:
        raise ValueError(f"highway must be one of {MODES}, not {mode!r}")
    return mode


def ffn_hidden(d: int, mode: str, mult: int = 2) -> int:
    """SwiGLU's hidden width on a MinGRU layer, so the layer's parameters match today's (``off``: ``d * mult``)."""
    h = d * mult
    return {"off": h, "mixer": round(h - d / 3), "both": round(h - 2 * d / 3)}[check(mode)]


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
    """The MinGRU mixer with a highway gate; returns ``o * (mixer(x) - x)`` (its norm is the identity)."""

    def __init__(self, d: int):
        super().__init__()
        self.d = int(d)
        self.proj = nn.Linear(d, 4 * d)
        with torch.no_grad():
            self.proj.bias[2 * d:3 * d].fill_(1.0)     # the retention: ~0.73 at init, as today's proj_d
            self.proj.bias[3 * d:].fill_(GATE_BIAS)    # the gate: passes mostly the input at init

    def parts(self, x):
        """(g, v, retention, gate) pre-activations: the first three are what the scan reads."""
        return self.proj(x).split(self.d, dim=-1)

    def forward(self, x):
        g, v, r, o = self.parts(x)
        if _m.TRITON and x.is_cuda:
            from .mingru_triton import AVAILABLE, mingru_scan
            if AVAILABLE:
                y = mingru_scan(g, v, r)
                o = torch.sigmoid(o)
                return o * (y - x)
        y = _m._log_domain_scan(torch.sigmoid(g) * torch.tanh(v), 0.001 + 0.998 * torch.sigmoid(r))
        return torch.sigmoid(o) * (y - x)

    def step(self, x_t, h_prev=None):
        """One token: the recurrence exactly as ``_MinGRUMixer.step`` (the state one buffer, updated in place and
        returned), then the gate on the output. -> (o * (h - x_t), state)."""
        g, v, r, o = self.parts(x_t)
        h = self.init_state(x_t.shape[0], x_t.device, x_t.dtype) if h_prev is None else h_prev
        h.mul_(0.001 + 0.998 * torch.sigmoid(r)).add_(torch.sigmoid(g) * torch.tanh(v))
        return torch.sigmoid(o) * (h - x_t), h

    def init_state(self, batch: int, device=None, dtype=None):
        return torch.zeros(batch, self.d, device=device, dtype=dtype)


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


def layer(d: int, mode: str, mult: int = 2) -> tuple:
    """A MinGRU layer's (n1, mixer, n2, ffn) for ``mode``; ``"off"`` gives today's modules exactly."""
    if check(mode) == "off":
        return _m._RMSNorm(d), _m._MinGRUMixer(d), _m._RMSNorm(d), _m._SwiGLU(d, mult)
    h = ffn_hidden(d, mode, mult)
    if mode == "mixer":
        return nn.Identity(), HighwayMixer(d), _m._RMSNorm(d), SwiGLU(d, h)
    return nn.Identity(), HighwayMixer(d), nn.Identity(), HighwayFFN(d, h)


__all__ = ["HighwayFFN", "HighwayMixer", "MODES", "SwiGLU", "ffn_hidden", "layer"]
__wiring__ = Wiring.WIRED
