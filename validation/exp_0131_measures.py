"""Order 0131, step 1: the measures the read uses (numbers from waveforms and spikes; no audio kept).

- ``decode``: an audio file -> 16 kHz mono float32, through ffmpeg (on PATH).
- ``pitch``: 40 ms frames every 10 ms; the autocorrelation's peak between 70 and 400 Hz; voiced when its normalised
  peak is at least 0.5 and the frame is within 30 dB of the loudest.
- ``vector_strength``: by channel, in voiced frames, against the frame's pitch (the line) and against the harmonic of
  the pitch nearest the channel's centre (the fine structure, reported). Each channel's fibres are pooled within a
  frame (they share the channel's delay); the estimate is bias-free (pairwise phase consistency, the square root of
  (|R|^2 - n) / (n (n - 1)) summed over frames), so few spikes do not inflate it.
- ``onsets``: the acoustic onsets the order defines: the waveform's energy (20 ms windows, every 1 ms, longer than a
  pitch period: with 5 ms windows each glottal pulse read as an onset) rising 6 dB or more within 10 ms, within 40 dB of the loudest window, the first time of each rise, at least 50 ms apart.
- ``steady``: the stretches where every 40 ms frame over them is voiced and within 6 dB of its run's median, at least
  80 ms long, less their first 20 ms.
- ``bursts``: 0110's floored rule on a population's share in 10 ms bins (over 3 times the running median of the last
  10 bins, the median floored at the rest share).

Wired: STANDALONE (order 0131's read).
"""
from __future__ import annotations

import subprocess

import numpy as np

__wiring__ = "STANDALONE"
FS = 16000


def decode(path: str, fs: int = FS) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(fs), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def pitch(x: np.ndarray, fs: int = FS, win: float = 0.04, hop: float = 0.01, lo: float = 70.0, hi: float = 400.0):
    """-> (frame starts in s, f0 in Hz or 0 when unvoiced)."""
    n, h = int(win * fs), int(hop * fs)
    starts = np.arange(0, max(1, len(x) - n), h)
    e = np.array([float(np.sum(x[s:s + n] ** 2)) for s in starts]) + 1e-12
    loud = 10 * np.log10(e) >= 10 * np.log10(e.max()) - 30
    a, b = int(fs / hi), int(fs / lo)
    f0 = np.zeros(len(starts))
    for k, s in enumerate(starts):
        if not loud[k]:
            continue
        fr = x[s:s + n] - x[s:s + n].mean()
        ac = np.correlate(fr, fr, "full")[n - 1:]
        if ac[0] <= 0:
            continue
        seg = ac[a:b] / ac[0]
        j = int(np.argmax(seg))
        if seg[j] >= 0.5:
            f0[k] = fs / (a + j)
    return starts / fs, f0


def vector_strength(spikes: np.ndarray, channel: np.ndarray, cf: np.ndarray, times: np.ndarray, f0: np.ndarray,
                    hop: float = 0.01, fs: int = FS) -> dict:
    """-> {"pitch": (channels,), "fine": (channels,), "spikes": (channels,)}: each channel's vector strength in the
    voiced frames against the pitch and against its nearest harmonic."""
    nch = len(cf)
    num = {"pitch": np.zeros(nch), "fine": np.zeros(nch)}
    den = np.zeros(nch)
    cnt = np.zeros(nch)
    fib = [np.flatnonzero(channel == c) for c in range(nch)]
    for t0, f in zip(times, f0):
        if f <= 0:
            continue
        a, b = int(t0 * fs), int((t0 + hop) * fs)
        blk = spikes[:, a:b]
        for c in range(nch):
            cs = blk[fib[c]].sum(0)
            idx = np.flatnonzero(cs)
            k = np.repeat((a + idx) / fs, cs[idx].astype(int))   # each spike's time, the channel's fibres pooled
            n = len(k)
            if n < 2:
                continue
            harm = max(1, round(cf[c] / f))
            for key, freq in (("pitch", f), ("fine", harm * f)):
                R = np.exp(2j * np.pi * freq * k).sum()
                num[key][c] += abs(R) ** 2 - n
            den[c] += n * (n - 1)
            cnt[c] += n
    out = {key: np.sqrt(np.clip(num[key] / np.maximum(den, 1), 0, None)) for key in num}
    out["spikes"] = cnt
    return out


def energy_db(x: np.ndarray, fs: int = FS, win: float = 0.020, hop: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    n, h = int(win * fs), int(hop * fs)
    starts = np.arange(0, max(1, len(x) - n), h)
    c = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    e = (c[starts + n] - c[starts]) / n + 1e-12
    return (starts + n) / fs, 10 * np.log10(e)


def onsets(x: np.ndarray, fs: int = FS, rise: float = 6.0, within: float = 0.010, floor: float = 40.0,
           apart: float = 0.050) -> list[float]:
    t, db = energy_db(x, fs)
    lag = int(within / 0.001)
    up = np.zeros(len(db), bool)
    up[lag:] = (db[lag:] - db[:-lag] >= rise) & (db[lag:] >= db.max() - floor)
    out: list[float] = []
    for i in np.flatnonzero(up & ~np.roll(up, 1)):
        if not out or t[i] - out[-1] >= apart:
            out.append(float(t[i]))
    return out


def steady(x: np.ndarray, times: np.ndarray, f0: np.ndarray, fs: int = FS, hop: float = 0.01, least: float = 0.08,
           skip: float = 0.02, band: float = 6.0) -> list[tuple[float, float]]:
    n = int(0.04 * fs)
    db = np.array([10 * np.log10(float(np.sum(x[int(s * fs):int(s * fs) + n] ** 2)) + 1e-12) for s in times])
    out, k = [], 0
    while k < len(f0):
        if f0[k] <= 0:
            k += 1
            continue
        j = k
        while j < len(f0) and f0[j] > 0:
            j += 1
        run = db[k:j]
        ok = np.abs(run - np.median(run)) <= band
        a = k
        for i in range(k, j + 1):
            if i == j or not ok[i - k]:
                lo, hi = float(times[a] + 0.04), float(times[i - 1])   # where every overlapping frame is voiced
                if hi - lo >= least:
                    out.append((lo + skip, hi))
                a = i + 1
        k = j
    return out


def bursts(share: np.ndarray, rest: float, win: int = 10, k: float = 3.0) -> list[int]:
    return [i for i in range(1, len(share)) if share[i] > 0 and share[i] > k * max(float(np.median(share[max(0, i - win):i])), rest)]


def phones(words: list[dict], fixture: list[dict], manner: dict) -> list[dict]:
    """The readings' word times and the fixture's phones -> each phone's span (the word split evenly; approximate)."""
    out = []
    for w, fx in zip(words, fixture):
        ph = fx["phones"]
        step = (w["end"] - w["start"]) / len(ph)
        for i, p in enumerate(ph):
            base = "".join(ch for ch in p if not ch.isdigit())
            out.append({"word": fx["word"], "phone": p, "manner": manner[base], "voiced": base not in VOICELESS,
                        "start": w["start"] + i * step, "end": w["start"] + (i + 1) * step})
    return out


VOICELESS = {"P", "T", "K", "F", "TH", "S", "SH", "HH", "CH"}

# Step 1's redo: each of the pangram's phones (the fixture's, in order) as a span of its word's letters, trailing
# punctuation dropped ("he's" keeps its apostrophe). Fixed by hand from the spelling before any decoding; a fractional
# end splits a letter's time (x = K S).
LETTERS = {
    "That": [(0, 2), (2, 3), (3, 4)], "quick": [(0, 1), (1, 2), (2, 3), (3, 5)], "beige": [(0, 1), (1, 3), (3, 5)],
    "fox": [(0, 1), (1, 2), (2, 2.5), (2.5, 3)], "jumped": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 6)],
    "in": [(0, 1), (1, 2)], "the": [(0, 2), (2, 3)], "air": [(0, 2), (2, 3)], "over": [(0, 1), (1, 2), (2, 4)],
    "each": [(0, 2), (2, 4)], "thin": [(0, 2), (2, 3), (3, 4)], "dog": [(0, 1), (1, 2), (2, 3)],
    "Look": [(0, 1), (1, 3), (3, 4)], "out": [(0, 2), (2, 3)], "I": [(0, 1)], "shout": [(0, 2), (2, 4), (4, 5)],
    "for": [(0, 1), (1, 2), (2, 3)], "he's": [(0, 1), (1, 2), (2, 4)], "foiled": [(0, 1), (1, 3), (3, 4), (4, 6)],
    "you": [(0, 1), (1, 3)], "again": [(0, 1), (1, 2), (2, 4), (4, 5)],
    "creating": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 8)], "chaos": [(0, 2), (2, 3), (3, 4), (4, 5)]}


def word_chars(chars: list[str], start: list[float], end: list[float]) -> list[list[tuple[float, float]]]:
    """An alignment's characters -> each word's letters' (start, end), trailing punctuation dropped."""
    words, cur = [], []
    for c, a, b in zip(chars, start, end):
        if c.isspace():
            if cur:
                words.append(cur)
            cur = []
        else:
            if b < a:                                    # a duration read as an end (0131's first fetch) is refused
                raise ValueError(f"character {c!r} ends at {b} before it starts at {a}")
            cur.append((c, float(a), float(b)))
    if cur:
        words.append(cur)
    out = []
    for w in words:
        while w and w[-1][0] in ".,;:!?":
            w = w[:-1]
        out.append([(a, b) for _, a, b in w])
    return out


def _at(times: list[tuple[float, float]], x: float, edge: str) -> float:
    i = int(x)
    if x == i:
        return times[i][0] if edge == "start" else times[i - 1][1]
    a, b = times[i]
    return a + (x - i) * (b - a)


def words_by_chars(alignment: dict, fixture: list[dict]) -> list[dict]:
    """ElevenLabs' character times -> each of the fixture's words as {"text", "start", "end"} (its letters' span)."""
    words = word_chars(alignment["characters"], alignment["start"], alignment["end"])
    if len(words) != len(fixture):
        raise ValueError(f"the alignment has {len(words)} words, the fixture {len(fixture)}")
    return [{"text": fx["word"], "start": t[0][0], "end": t[-1][1]} for t, fx in zip(words, fixture)]


def phones_by_chars(alignment: dict, fixture: list[dict], manner: dict) -> list[dict]:
    """ElevenLabs' character times (``<file>.chars.json``) and the fixture's phones -> each phone's span, placed by
    its letters (``LETTERS``)."""
    words = word_chars(alignment["characters"], alignment["start"], alignment["end"])
    if len(words) != len(fixture):
        raise ValueError(f"the alignment has {len(words)} words, the fixture {len(fixture)}")
    out = []
    for times, fx in zip(words, fixture):
        spans = LETTERS[fx["word"]]
        if len(spans) != len(fx["phones"]) or spans[-1][1] != len(times):
            raise ValueError(f"the letters of {fx['word']!r} do not match the fixture or the alignment")
        for (a, b), p in zip(spans, fx["phones"]):
            base = "".join(ch for ch in p if not ch.isdigit())
            out.append({"word": fx["word"], "phone": p, "manner": manner[base], "voiced": base not in VOICELESS,
                        "start": _at(times, a, "start"), "end": _at(times, b, "end")})
    return out


def synthetic(fs: int = FS) -> tuple[np.ndarray, list[float], list[tuple[float, float]]]:
    """The sounds the nucleus's parameters were set on: silence, a vowel at 120 Hz, a noise burst, a 500 Hz tone, a
    vowel at 200 Hz, with gaps -> (waveform, onsets, steady spans)."""
    from scipy.signal import lfilter

    def vowel(dur, f0, formants):
        n = int(dur * fs)
        v = np.zeros(n)
        v[(np.arange(0, n, fs / f0)).astype(int)] = 1.0
        for f, bw in formants:
            r, th = np.exp(-np.pi * bw / fs), 2 * np.pi * f / fs
            v = lfilter([1 - r], [1, -2 * r * np.cos(th), r * r], v)
        return v / np.abs(v).max()

    gap = lambda d: np.zeros(int(d * fs))                                    # noqa: E731
    noise = np.random.default_rng(0).standard_normal(int(0.15 * fs)) * 0.3
    tone = np.sin(2 * np.pi * 500 * np.arange(int(0.3 * fs)) / fs) * 0.5
    parts = [(gap(0.3), None), (vowel(0.6, 120, ((700, 80), (1200, 90), (2600, 120))), (0.08, 0.6)), (gap(0.2), None),
             (noise, (None,)), (gap(0.2), None), (tone, (0.08, 0.3)), (gap(0.15), None),
             (vowel(0.5, 200, ((400, 60), (2200, 100), (3000, 150))), (0.08, 0.5)), (gap(0.3), None)]
    t, on, st = 0.0, [], []
    for x, mark in parts:
        if mark is not None:
            on.append(t)
            if mark[0] is not None:
                st.append((t + mark[0], t + mark[1]))
        t += len(x) / fs
    return np.concatenate([x for x, _ in parts]), on, st

__all__ = ["bursts", "decode", "energy_db", "onsets", "phones", "pitch", "steady", "synthetic", "vector_strength"]
