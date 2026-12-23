"""The cochlear nucleus (order 0131, step 1, item 2): bushy, octopus and chopper cells over the nerve's spikes.

All three run on the nerve's samples (16 kHz) and are deterministic given the nerve's spikes.
- **Bushy cells** (one a channel; the endbulb): the channel's fibres' spikes into a fast membrane (0.5 ms, after the
  low-threshold potassium current), firing when about two spikes coincide (threshold 1.5 spikes), with a 0.7 ms
  refractory period. Primary-like and precisely timed: they keep the fibres' phase locking.
- **Octopus cells** (``OCTOPUS`` of them, broadband): each pools every fibre of a wide span of channels (the whole,
  its lower three quarters and its upper three quarters), so it needs synchrony across many channels. A rise detector
  (step 1's redo, for speech's dense onsets): the pooled rate over ``FAST_MS`` (5 ms), starting at the pool's
  spontaneous rate, against the same rate ``LAG_MS`` (15 ms) earlier plus a floor of ``FLOOR`` (10) spikes a second
  a fibre. The cell fires when the ratio reaches ``RISE`` (1.12): the nerve compresses, so a 6 dB rise in the sound is
  a small rise in spikes. After a spike its threshold rises by ``JUMP`` (2) and relaxes over ``ADAPT_MS`` (10 ms),
  with a 5 ms refractory period: about one spike a transient, and the next syllable's onset, about 0.3 s on, finds it
  ready.
  - Step 1's cells (fast 2 ms against slow 20 ms, rise 1.5, a 100 ms adaptation) were set on onsets from silence and
    caught 42.9% of speech's onsets (that read stands). This design was chosen on ElevenLabs' readings, development
    material from 2026-12-12 (``validation/exp_0131_octopus_dev.py``): the most onsets with steady vowels at no more
    than 5 spikes a second (half the line) and at most 1.25 spikes an onset. Pooling only the low- and
    mid-spontaneous fibres caught fewer.
- **Choppers (T-stellate, one a channel):** narrowband. The channel's spikes above its spontaneous mean, minus
  ``SIDE`` times the same over the channels 2 to 4 away on each side (the inhibitory sidebands that sharpen spectral
  peaks), into a leaky integrator (5 ms, floored at 0) that fires at 1 and resets, with a 1 ms refractory period:
  regular firing whose rate follows the level.

The bushy and chopper parameters were set on synthetic sounds (a vowel at 120 Hz and one at 200 Hz, a noise burst, a
tone burst, silence) before any reading of the pangram was run through them; the octopus cells' as above.

Wired: STANDALONE (``cubbyllm.ear.cortex``).
"""
from __future__ import annotations

import numpy as np

from .cochlea import CLASSES, FIBRES, FS

__wiring__ = "STANDALONE"

RISE, JUMP, ADAPT_MS = 1.12, 2.0, 10.0
FAST_MS, LAG_MS, FLOOR = 5.0, 15.0, 10.0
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
            fast_ms: float = FAST_MS, lag_ms: float = LAG_MS, floor: float = FLOOR, refractory_ms: float = 5.0,
            spans=OCTOPUS) -> np.ndarray:
    """(channels, samples) -> (cells, samples) uint8 octopus spikes."""
    n = counts.shape[0]
    cut = [(int(a * n), max(int(a * n) + 1, int(b * n))) for a, b in spans]
    pool = np.stack([counts[a:b].sum(0) for a, b in cut]).astype(np.float64)
    rest = np.array([[(b - a) * spont_rate() / fs] for a, b in cut])
    least = np.array([[(b - a) * sum(FIBRES) * floor / fs] for a, b in cut])
    fast = _smooth(pool, fast_ms, fs, rest)
    lag = int(lag_ms * fs / 1000.0)
    before = np.concatenate([np.repeat(rest, lag, 1), fast[:, :-lag]], 1)
    ratio = (fast / (before + least)).astype(np.float32)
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
            refractory_ms: float = 1.0, divisive: float | None = None) -> np.ndarray:
    """(channels, samples) -> (channels, samples) uint8 chopper spikes: regular, rate after the level. With
    ``divisive`` (order 0131 section 18), the sidebands divide the drive (``ex / (1 + divisive × sidebands)``) in
    place of subtracting from it."""
    ex = counts - np.float32(spont_rate() / fs)
    if divisive is None:
        drive = (ex - side * sidebands(ex)) * np.float32(gain)
    else:
        drive = ex / (1.0 + np.float32(divisive) * np.maximum(sidebands(ex), 0.0)) * np.float32(gain)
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


def nucleus(nerve: dict, opts: dict | None = None) -> dict:
    """The cochlea's output -> {"bushy", "octopus", "chopper", "counts"}. ``opts`` (order 0131 section 18; None:
    today's cells): ``divisive`` (the choppers' sidebands divide), ``gains`` (one chopper a channel at each of these
    multiples of today's gain, rows channel-major), ``bushy_below_hz`` and ``bushy_threshold`` (bushy cells only in the
    channels under that frequency, at that threshold)."""
    counts = per_channel(nerve["spikes"], nerve["channel"], len(nerve["cf"]))
    if "scale" in nerve:                                    # a population nerve (order 0131, section 17): the mean
        counts = counts * np.float32(nerve["scale"])        # drive of 6 fibres, with less sampling noise
    if not opts:
        return {"counts": counts, "bushy": bushy(counts), "octopus": octopus(counts), "chopper": chopper(counts)}
    low = np.asarray(nerve["cf"]) < opts.get("bushy_below_hz", np.inf)
    b = np.zeros(counts.shape, np.uint8)
    b[low] = bushy(counts[low], threshold=opts.get("bushy_threshold", 1.5))
    ch = [chopper(counts, gain=0.75 * g, divisive=opts.get("divisive")) for g in opts.get("gains", (1.0,))]
    c = np.stack(ch, axis=1).reshape(-1, counts.shape[1]) if len(ch) > 1 else ch[0]
    return {"counts": counts, "bushy": b, "octopus": octopus(counts), "chopper": c, "bushy_rows": low}


__all__ = ["ADAPT_MS", "FAST_MS", "FLOOR", "JUMP", "LAG_MS", "OCTOPUS", "RISE", "bushy", "chopper", "nucleus", "octopus", "per_channel", "sidebands", "spont_rate"]
