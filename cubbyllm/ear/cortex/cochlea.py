"""The cochlea (order 0131, step 1, item 1): a gammatone filterbank, the inner hair cell, Type I auditory-nerve fibres.

- **The basilar membrane:** 64 fourth-order gammatone filters (scipy's IIR, unity gain at the centre), centres evenly
  spaced on the ERB-rate scale (Glasberg and Moore, 1990) from 80 Hz to 7.5 kHz, on 16 kHz mono input (the order's
  8 kHz is the Nyquist frequency at 16 kHz, where a gammatone cannot sit; 7.5 kHz is the highest centre kept). The input is
  scaled to a fixed level first (its RMS over the samples above -40 dB of its peak set to ``LEVEL``), as a stand-in for
  the middle ear's gain; it is not a model of it.
- **The inner hair cell:** half-wave rectification, compression (a cube root), then a low-pass at 1 kHz (one
  second-order Butterworth section), which is what limits phase locking at high frequencies. The order was set on pure
  tones against the physiology's fall: vector strength 0.55 at 250-500 Hz, 0.41 at 1 kHz, 0.13 at 2 kHz, under 0.1
  from 3 kHz (four cascaded orders fell to 0.07 already at 1.5 kHz).
- **The nerve:** per channel, ``FIBRES`` fibres of three spontaneous-rate classes (low, mid, high): each a rate that
  rises from its spontaneous rate to its maximum through a saturating curve of the hair cell's level (its output over
  20 ms) above the class's threshold, modulated moment by moment by the output over its level (so the fibre keeps its
  timing when its mean rate saturates), turned into spikes by a seeded inhomogeneous Bernoulli draw a sample, with an absolute refractory period
  (0.75 ms) and a relative one (decaying over 1 ms). The same waveform and seed give the same spikes, bit for bit.

- **The fibres as a population** (``population``, order 0131 section 17; off by default): each class's fibres a channel
  drawn as one binomial count a sample, dead-time corrected, so a channel can hold tens of fibres at little cost; the
  output carries ``scale`` (6 / n) for the nucleus.
- **The efferent reflex** (``reflex.py``, order 0131's second redo): off by default (``reflex=None``); given its
  constants (a dict), it turns each channel's hair-cell output down in steady noise, before the nerve.

Wired: STANDALONE (``cubbyllm.ear.cortex``).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__wiring__ = "STANDALONE"

FS = 16000
LEVEL = 0.05                      # the input's RMS after scaling (about conversational level against full scale 1)


def erb_rate(f):
    return 21.4 * np.log10(1.0 + 0.00437 * np.asarray(f, float))


def erb_space(lo: float = 80.0, hi: float = 7500.0, n: int = 64) -> np.ndarray:
    e = np.linspace(erb_rate(lo), erb_rate(hi), n)
    return (10 ** (e / 21.4) - 1.0) / 0.00437


def scaled(x: np.ndarray, level: float = LEVEL) -> np.ndarray:
    x = np.asarray(x, np.float64).reshape(-1)
    if not len(x) or not np.any(x):
        return x
    act = np.abs(x) >= np.abs(x).max() * 10 ** (-40 / 20)
    rms = float(np.sqrt(np.mean(x[act] ** 2)))
    return x * (level / rms) if rms > 0 else x


def basilar(x: np.ndarray, cf: np.ndarray, fs: int = FS) -> np.ndarray:
    """(samples,) -> (channels, samples): each channel's gammatone output."""
    from scipy.signal import gammatone, lfilter
    out = np.empty((len(cf), len(x)), np.float64)
    for i, f in enumerate(cf):
        b, a = gammatone(float(f), "iir", fs=fs)
        out[i] = lfilter(b, a, x)
    return out


def hair_cell(bm: np.ndarray, fs: int = FS, cutoff: float = 1000.0) -> np.ndarray:
    """Half-wave rectification, a cube root, then a 1 kHz low-pass (second order) -> (channels, samples) >= 0."""
    from scipy.signal import butter, sosfilt
    y = np.cbrt(np.maximum(bm, 0.0))
    y = sosfilt(butter(2, cutoff, fs=fs, output="sos"), y, axis=-1)
    return np.maximum(y, 0.0)


@dataclass(frozen=True)
class FibreClass:
    name: str
    spont: float                  # spikes a second at rest
    peak: float                   # spikes a second when saturated
    threshold: float              # in hair-cell units (after the cube root)
    span: float                   # the hair-cell range from threshold to saturation


CLASSES = (FibreClass("low", 1.0, 150.0, 0.06, 0.25),       # staggered dynamic ranges: the high-spontaneous fibres
           FibreClass("mid", 10.0, 200.0, 0.02, 0.08),       # saturate in a formant's channel at speaking level, the
           FibreClass("high", 60.0, 250.0, 0.005, 0.03))     # low-spontaneous ones keep coding the level above it
FIBRES = (1, 2, 3)               # fibres a channel of each class: six a channel


def rates(ihc: np.ndarray, fs: int = FS, level_ms: float = 20.0, top: float = 1500.0) -> tuple[np.ndarray, list[str]]:
    """(channels, samples) -> (fibres, samples) spikes a second, fibre f of channel f // per; the fibres' classes.

    The saturation acts on the level (the hair cell's output over ``level_ms``), the timing on the moment: the driven
    rate is the level's saturated rate times the hair cell's output over its level, so a fibre saturated in its mean
    rate still phase-locks (as fibres do), its instantaneous rate capped at ``top``."""
    from scipy.signal import lfilter
    a = np.exp(-1000.0 / (level_ms * fs))
    level = lfilter([1.0 - a], [1.0, -a], ihc, axis=-1)
    mod = ihc / np.maximum(level, 1e-6)
    rows, names = [], []
    for ch in range(ihc.shape[0]):
        for c, k in zip(CLASSES, FIBRES):
            drive = np.clip((level[ch] - c.threshold) / c.span, 0.0, None)
            sat = (c.peak - c.spont) * (1.0 - np.exp(-drive))
            r = np.minimum(c.spont + sat * mod[ch], top)
            rows.extend([r] * k)
            names.extend([c.name] * k)
    return np.asarray(rows, np.float32), names


def spikes(rate: np.ndarray, fs: int = FS, seed: int = 131, abs_ms: float = 0.75, rel_ms: float = 1.0) -> np.ndarray:
    """(fibres, samples) rates -> (fibres, samples) uint8 spikes: a seeded Bernoulli draw a sample, the refractory
    periods applied as the draw goes."""
    n, T = rate.shape
    u = np.random.default_rng(seed).random((T, n), dtype=np.float32)
    p = (rate.T / fs).astype(np.float32)
    out = np.zeros((T, n), np.uint8)
    since = np.full(n, 1e9, np.float32)
    a, rel = abs_ms * fs / 1000.0, rel_ms * fs / 1000.0
    for t in range(T):
        rec = np.where(since < a, 0.0, 1.0 - np.exp(-(since - a) / rel)).astype(np.float32)
        s = u[t] < p[t] * rec
        out[t] = s
        since = np.where(s, 0.0, since + 1.0)
    return out.T


def population(rate: np.ndarray, channels: int, n: int, fs: int = FS, seed: int = 131, dead_ms: float = 1.75
               ) -> tuple[np.ndarray, list[str]]:
    """Order 0131, section 17: each channel's fibres as a population of ``n`` (the classes' shares 1:2:3, as
    ``FIBRES``), one binomial count a sample per class at the class's rate corrected for dead time
    (rate / (1 + rate × ``dead_ms``)). At the sample rate, so phase locking is kept. ``rate`` is ``rates``'s
    per-fibre output; -> (channels × 3, samples) uint8 counts, and each row's class."""
    per = sum(FIBRES)
    first = np.cumsum((0,) + FIBRES[:-1])                     # each class's first row in a channel's block
    rows = (np.arange(channels)[:, None] * per + first[None, :]).reshape(-1)
    r = rate[rows].astype(np.float64)
    p = np.clip(r / (1.0 + r * dead_ms / 1000.0) / fs, 0.0, 1.0)
    counts = np.tile([n * k // per for k in FIBRES], channels)[:, None]
    out = np.random.default_rng(seed).binomial(counts, p).astype(np.uint8)
    return out, [c.name for c in CLASSES] * channels


@dataclass
class Cochlea:
    channels: int = 64
    lo: float = 80.0
    hi: float = 7500.0
    fs: int = FS
    seed: int = 131
    reflex: dict | None = None        # the efferent reflex's constants; None (the default): off, the cochlea as before
    population: int | None = None     # section 17: fibres a channel drawn as a population; None: today's 6 fibres

    def __post_init__(self) -> None:
        self.cf = erb_space(self.lo, self.hi, self.channels)
        self.per = sum(FIBRES)

    def __call__(self, x: np.ndarray) -> dict:
        """A waveform at ``fs`` -> {"bm", "ihc", "rate", "spikes", "cf", "classes", "channel"}: the basilar membrane,
        the hair cells, the fibres' rates and spikes, each fibre's class and channel."""
        x = scaled(x)
        bm = basilar(x, self.cf, self.fs)
        ihc = hair_cell(bm, self.fs)
        if self.reflex is not None:
            from .reflex import apply
            ihc = apply(ihc, self.fs, **self.reflex)
        r, names = rates(ihc, self.fs)
        if self.population:                                     # the nucleus sees counts scaled by 6 / n
            sp, names = population(r, self.channels, self.population, self.fs, self.seed)
            return {"bm": bm.astype(np.float32), "ihc": ihc.astype(np.float32), "rate": r, "spikes": sp,
                    "cf": self.cf, "classes": names, "channel": np.repeat(np.arange(self.channels), len(CLASSES)),
                    "scale": self.per / self.population}
        return {"bm": bm.astype(np.float32), "ihc": ihc.astype(np.float32), "rate": r,
                "spikes": spikes(r, self.fs, self.seed), "cf": self.cf, "classes": names,
                "channel": np.repeat(np.arange(self.channels), self.per)}


__all__ = ["CLASSES", "Cochlea", "FIBRES", "FS", "basilar", "erb_space", "hair_cell", "population", "rates", "scaled",
           "spikes"]
