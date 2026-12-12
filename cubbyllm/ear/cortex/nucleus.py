"""The cochlear nucleus (order 0131, step 1, item 2): bushy, octopus and chopper cells over the nerve's spikes.

All three run on the nerve's samples (16 kHz) and are deterministic given the nerve's spikes.
- **Bushy cells** (one a channel; the endbulb): the channel's fibres' spikes into a fast membrane (0.5 ms, after the
  low-threshold potassium current), firing when about two spikes coincide (threshold 1.5 spikes), with a 0.7 ms
  refractory period. Primary-like and precisely timed: they keep the fibres' phase locking.
- **Octopus cells** (``OCTOPUS`` of them, broadband): each pools the fibres of a wide span of channels (the whole, its
  lower three quarters and its upper three quarters), so it needs synchrony across many channels. The pooled spikes give a fast rate (2 ms) and a
  slow one (20 ms), both starting at the pool's spontaneous rate; the cell fires when the fast rate exceeds ``RISE``
  times the slow one. After a spike its threshold rises by ``JUMP`` and relaxes over 100 ms, with a 5 ms refractory
  period, so it fires once at a transient and not at each glottal pulse.
- **Choppers (T-stellate, one a channel):** narrowband. The channel's spikes above its spontaneous mean, minus
  ``SIDE`` times the same over the channels 2 to 4 away on each side (the inhibitory sidebands that sharpen spectral
  peaks), into a leaky integrator (5 ms, floored at 0) that fires at 1 and resets, with a 1 ms refractory period:
  regular firing whose rate follows the level.

The parameters were set on synthetic sounds (a vowel at 120 Hz and one at 200 Hz, a noise burst, a tone burst, silence)
before any reading of the pangram was run through them (``validation/exp_0131_hearing.py --synthetic``).

Wired: STANDALONE (``cubbyllm.ear.cortex``).
"""
from __future__ import annotations

import numpy as np

from .cochlea import CLASSES, FIBRES, FS

__wiring__ = "STANDALONE"

RISE, JUMP, ADAPT_MS = 1.5, 1.0, 100.0
SIDE = 0.5
OCTOPUS = ((0.0, 1.0), (0.0, 0.75), (0.25, 1.0))    # the channel span each octopus cell pools (fractions)


def per_channel(spk: np.ndarray, channel: np.ndarray, channels: int) -> np.ndarray:
    """(fibres, samples) spikes -> (channels, samples) spike counts summed over each channel's fibres."""
    out = np.zeros((channels, spk.shape[1]), np.float32)
    np.add.at(out, channel, spk.astype(np.float32))
    return out


def _smooth(x: np.ndarray, ms: float, fs: int = FS, start: float | None = None) -> np.ndarray:
    """A first-order low-pass along time (unit DC gain), its state starting at ``start`` (else 0)."""
    from scipy.signal import lfilter
    a = np.exp(-1000.0 / (ms * fs))
    zi = None if start is None else np.full(x.shape[:-1] + (1,), a * start)
    if zi is None:
        return lfilter([1.0 - a], [1.0, -a], x, axis=-1).astype(np.float32)
    return lfilter([1.0 - a], [1.0, -a], x, axis=-1, zi=zi)[0].astype(np.float32)


def spont_rate() -> float:
    """A channel's summed spontaneous rate (spikes a second over its fibres)."""
    return float(sum(c.spont * k for c, k in zip(CLASSES, FIBRES)))


def bushy(counts: np.ndarray, fs: int = FS, tau_ms: float = 0.5, threshold: float = 1.5,
          refractory_ms: float = 0.7) -> np.ndarray:
    """(channels, samples) fibre spike counts -> (channels, samples) uint8 bushy spikes."""
    d = np.float32(np.exp(-1000.0 / (tau_ms * fs)))
    ref = refractory_ms * fs / 1000.0
    v = np.zeros(counts.shape[0], np.float32)
    since = np.full(counts.shape[0], 1e9, np.float32)
    out = np.zeros(counts.shape, np.uint8)
    for t in range(counts.shape[1]):
        v = v * d + counts[:, t]
        s = (v >= threshold) & (since >= ref)
        out[:, t] = s
        v = np.where(s, 0.0, v)
        since = np.where(s, 0.0, since + 1.0)
    return out


def octopus(counts: np.ndarray, fs: int = FS, rise: float = RISE, jump: float = JUMP, adapt_ms: float = ADAPT_MS,
            fast_ms: float = 2.0, slow_ms: float = 20.0, refractory_ms: float = 5.0, spans=OCTOPUS) -> np.ndarray:
    """(channels, samples) -> (cells, samples) uint8 octopus spikes."""
    n = counts.shape[0]
    cut = [(int(a * n), max(int(a * n) + 1, int(b * n))) for a, b in spans]
    pool = np.stack([counts[a:b].sum(0) for a, b in cut])
    rest = np.array([[(b - a) * spont_rate() / fs] for a, b in cut])
    ratio = _smooth(pool, fast_ms, fs, rest) / np.maximum(_smooth(pool, slow_ms, fs, rest), 1e-6)
    d = np.exp(-1000.0 / (adapt_ms * fs))
    ref = refractory_ms * fs / 1000.0
    extra = np.zeros(len(spans))
    since = np.full(len(spans), 1e9)
    out = np.zeros(ratio.shape, np.uint8)
    for t in range(ratio.shape[1]):
        extra *= d
        s = (ratio[:, t] >= rise + extra) & (since >= ref)
        out[:, t] = s
        extra = np.where(s, extra + jump, extra)
        since = np.where(s, 0.0, since + 1.0)
    return out


def sidebands(level: np.ndarray, near: int = 2, far: int = 4) -> np.ndarray:
    """(channels, samples) -> each channel's mean of the channels ``near`` to ``far`` away on either side."""
    n = level.shape[0]
    out = np.zeros_like(level)
    for c in range(n):
        idx = [c + k for k in range(-far, far + 1) if abs(k) >= near and 0 <= c + k < n]
        out[c] = level[idx].mean(0)
    return out


def chopper(counts: np.ndarray, fs: int = FS, tau_ms: float = 5.0, gain: float = 0.75, side: float = SIDE,
            refractory_ms: float = 1.0) -> np.ndarray:
    """(channels, samples) -> (channels, samples) uint8 chopper spikes: regular, rate after the level."""
    ex = counts - np.float32(spont_rate() / fs)
    drive = (ex - side * sidebands(ex)) * np.float32(gain)
    d = np.float32(np.exp(-1000.0 / (tau_ms * fs)))
    ref = refractory_ms * fs / 1000.0
    v = np.zeros(counts.shape[0], np.float32)
    since = np.full(counts.shape[0], 1e9, np.float32)
    out = np.zeros(counts.shape, np.uint8)
    for t in range(counts.shape[1]):
        v = np.where(since >= ref, np.maximum(v * d + drive[:, t], 0.0), 0.0)
        s = v >= 1.0
        out[:, t] = s
        v = np.where(s, 0.0, v)
        since = np.where(s, 0.0, since + 1.0)
    return out


def nucleus(nerve: dict) -> dict:
    """The cochlea's output -> {"bushy", "octopus", "chopper", "counts"}."""
    counts = per_channel(nerve["spikes"], nerve["channel"], len(nerve["cf"]))
    return {"counts": counts, "bushy": bushy(counts), "octopus": octopus(counts), "chopper": chopper(counts)}


__all__ = ["OCTOPUS", "bushy", "chopper", "nucleus", "octopus", "per_channel", "sidebands", "spont_rate"]
