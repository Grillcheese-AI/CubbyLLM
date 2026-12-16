"""The efferent reflex (order 0131, the second redo's section 3): the medial olivocochlear system turning a channel down
in steady noise, so the nerve keeps its range for what rises above the noise.

In each channel:
- **the floor:** the hair cell's envelope (its output over ``smooth_ms``) is taken every ``frame_ms``, and the floor is
  its minimum over the last ``window_s`` (looking back only: the reflex does not know the future);
- **the target attenuation:** ``slope`` dB for each dB the floor sits above ``ref_db`` (the floor of a quiet room, in
  dB of hair-cell units; one number, or one a channel), at most ``max_db``;
- **the gain** moves toward its target with ``attack_ms`` when it falls (noise arriving) and ``release_ms`` when it
  rises (noise leaving), and multiplies the hair cell's output, sample by sample, in that channel.

The constants are set on development material only (order 0131, section 3); ``DEFAULT`` is the starting point that
setting begins from, not a measured value. Off (``Cochlea(reflex=None)``, the default), the cochlea is unchanged bit
for bit.

Wired: STANDALONE (``cochlea.Cochlea`` calls ``apply`` when its ``reflex`` is set; order 0131's reads).
"""
from __future__ import annotations

import numpy as np

__wiring__ = "STANDALONE"

DEFAULT = {"smooth_ms": 20.0, "frame_ms": 10.0, "window_s": 1.0, "ref_db": -30.0, "slope": 1.0, "max_db": 20.0,
           "attack_ms": 150.0, "release_ms": 400.0}


def floor(ihc: np.ndarray, fs: int, smooth_ms: float, frame_ms: float, window_s: float) -> np.ndarray:
    """(channels, samples) -> (channels, frames): each frame's minimum envelope over the last ``window_s``."""
    from scipy.signal import lfilter
    a = np.exp(-1000.0 / (smooth_ms * fs))
    env = lfilter([1.0 - a], [1.0, -a], ihc, axis=-1)
    hop = max(1, int(round(frame_ms * fs / 1000.0)))
    frames = env[:, hop - 1::hop]
    n = max(1, int(round(window_s * 1000.0 / frame_ms)))
    pad = np.concatenate([np.repeat(frames[:, :1], n - 1, axis=1), frames], axis=1)
    return np.lib.stride_tricks.sliding_window_view(pad, n, axis=1).min(-1)


def gains(fl: np.ndarray, frame_ms: float, ref_db, slope: float, max_db: float, attack_ms: float,
          release_ms: float) -> np.ndarray:
    """(channels, frames) floors -> (channels, frames) linear gains <= 1, smoothed with the attack and the release."""
    db = 20.0 * np.log10(np.maximum(fl, 1e-9))
    ref = np.asarray(ref_db, np.float64)
    ref = ref[:, None] if ref.ndim == 1 else ref                         # one floor for all, or one a channel
    target = -np.clip(slope * (db - ref), 0.0, max_db)
    att, rel = np.exp(-frame_ms / attack_ms), np.exp(-frame_ms / release_ms)
    g = np.zeros_like(target)
    cur = np.zeros(target.shape[0])
    for t in range(target.shape[1]):
        k = np.where(target[:, t] < cur, att, rel)
        cur = k * cur + (1.0 - k) * target[:, t]
        g[:, t] = cur
    return 10.0 ** (g / 20.0)


def apply(ihc: np.ndarray, fs: int, **kw) -> np.ndarray:
    """The hair cell's output turned down by the reflex, channel by channel; the same shape and dtype."""
    p = {**DEFAULT, **kw}
    fl = floor(ihc, fs, p["smooth_ms"], p["frame_ms"], p["window_s"])
    g = gains(fl, p["frame_ms"], p["ref_db"], p["slope"], p["max_db"], p["attack_ms"], p["release_ms"])
    hop = max(1, int(round(p["frame_ms"] * fs / 1000.0)))
    per_sample = np.repeat(g, hop, axis=1)[:, :ihc.shape[1]]
    if per_sample.shape[1] < ihc.shape[1]:
        per_sample = np.concatenate([per_sample, np.repeat(per_sample[:, -1:], ihc.shape[1] - per_sample.shape[1], 1)], 1)
    return (ihc * per_sample).astype(ihc.dtype)


__all__ = ["DEFAULT", "apply", "floor", "gains"]
