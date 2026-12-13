"""Order 0131, step 1 (H-S18): the hearing cortex on sounds made here.

- the cochlea: ERB-spaced centres; the same waveform and seed give the same spikes; silence gives the spontaneous rates;
  fibres phase-lock to a low tone and not to a high one;
- the nucleus: octopus cells fire once at each onset and not in a steady vowel, and catch dense onsets from a dip;
  choppers follow the level;
- the sheet: calibrated on silence, both layers rest within 1% to 4%, none saturated; the STG bursts after a pause.
"""
from __future__ import annotations

import pathlib

import numpy as np
import pytest

from cubbyllm.ear.cortex import cochlea as C
from cubbyllm.ear.cortex import nucleus as Nu
from cubbyllm.ear.cortex.sheet import Sheet

FS = C.FS


@pytest.fixture(autouse=True)
def _cpu(monkeypatch):
    monkeypatch.delenv("CB_GIF_CARD", raising=False)


def _vowel(dur, f0=120.0, formants=((700, 80), (1200, 90), (2600, 120))):
    from scipy.signal import lfilter
    n = int(dur * FS)
    v = np.zeros(n)
    v[(np.arange(0, n, FS / f0)).astype(int)] = 1.0
    for f, bw in formants:
        r, th = np.exp(-np.pi * bw / FS), 2 * np.pi * f / FS
        v = lfilter([1 - r], [1, -2 * r * np.cos(th), r * r], v)
    return v / np.abs(v).max()


def _gap(d):
    return np.zeros(int(d * FS))


def _vs(spikes, f, start=0.1):
    ts = np.concatenate([np.flatnonzero(s[int(start * FS):]) for s in spikes]) / FS
    n = len(ts)
    R = np.exp(2j * np.pi * f * ts).sum()
    return float(np.sqrt(max(0.0, (abs(R) ** 2 - n) / (n * (n - 1)))))


def _tone_fibres(f, dur=0.4):
    t = np.arange(int(dur * FS)) / FS
    x = C.scaled(np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.01))
    ihc = C.hair_cell(C.basilar(x, np.array([f])))
    r, _ = C.rates(ihc)
    return C.spikes(r, seed=3)


def test_the_centres_are_erb_spaced_and_the_spikes_are_fixed_by_the_seed():
    cf = C.erb_space()
    assert len(cf) == 64 and cf[0] == pytest.approx(80.0) and cf[-1] == pytest.approx(7500.0)
    steps = np.diff(C.erb_rate(cf))
    assert np.allclose(steps, steps[0])
    x = _vowel(0.2)
    a, b = C.Cochlea(channels=16)(x), C.Cochlea(channels=16)(x)
    assert np.array_equal(a["spikes"], b["spikes"])
    assert not np.array_equal(a["spikes"], C.Cochlea(channels=16, seed=7)(x)["spikes"])


def test_silence_gives_the_spontaneous_rates():
    out = C.Cochlea(channels=8)(_gap(1.0))
    rate = out["spikes"].sum(1) / 1.0
    cls = np.array(out["classes"])
    for c in C.CLASSES:
        assert rate[cls == c.name].mean() == pytest.approx(c.spont, rel=0.5, abs=3.0)


def test_fibres_lock_to_a_low_tone_and_not_to_a_high_one():
    assert _vs(_tone_fibres(500.0), 500.0) >= 0.4
    assert _vs(_tone_fibres(5000.0), 5000.0) <= 0.1


def test_octopus_cells_fire_once_at_an_onset_and_not_in_a_steady_vowel():
    x = np.concatenate([_gap(0.3), _vowel(0.6), _gap(0.3)])
    oc = Nu.nucleus(C.Cochlea()(x))["octopus"]
    for cell in oc:
        ts = np.flatnonzero(cell) / FS
        assert np.any(np.abs(ts - 0.3) <= 0.010)                  # the onset, within 10 ms
        assert np.sum((ts > 0.38) & (ts < 0.9)) == 0              # nothing while the vowel holds


def test_octopus_cells_catch_speechs_dense_onsets():
    """Step 1's redo: syllables 0.28 s apart, each rising from a dip 12 dB down (not from silence). Every onset the
    line's own finder marks gets an octopus spike within 10 ms (the cells set on onsets from silence caught 42.9% of
    speech's), and a cell fires about once a transient."""
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
    import exp_0131_measures as M
    syl, dip = _vowel(0.2), 0.25 * _vowel(0.08, f0=110.0)
    x = np.concatenate([_gap(0.2)] + [np.concatenate([dip, syl]) for _ in range(5)])
    oc = Nu.nucleus(C.Cochlea()(x))["octopus"]
    ts = np.concatenate([np.flatnonzero(cell) / FS for cell in oc])
    onsets = M.onsets(x)
    assert len(onsets) == 6                                        # from silence, then the five rises from a dip
    assert all(np.any(np.abs(ts - o) <= 0.010) for o in onsets)
    assert len(ts) <= 3 * 2 * len(onsets)                          # three cells, about once each a transient


def test_choppers_follow_the_level():
    nerve = C.Cochlea()(np.concatenate([_gap(0.1), _vowel(0.4)]))
    thin = nerve["spikes"] * (np.random.default_rng(0).random(nerve["spikes"].shape) < 0.3)   # a softer sound's fewer spikes
    full = Nu.chopper(Nu.per_channel(nerve["spikes"], nerve["channel"], 64))[:, int(0.15 * FS):].sum()
    soft = Nu.chopper(Nu.per_channel(thin, nerve["channel"], 64))[:, int(0.15 * FS):].sum()
    assert full > 2 * soft


def test_the_sheet_rests_in_band_and_the_stg_bursts_after_a_pause():
    coch = C.Cochlea()
    sh = Sheet(per=8, stg=256)
    sh.calibrate(Nu.nucleus(coch(_gap(1.0))))
    rest = sh(Nu.nucleus(C.Cochlea(seed=9)(_gap(1.0))))
    for k in ("a1", "stg"):
        assert 0.01 <= rest[k].mean() <= 0.04
        assert (rest[k].mean(0) > 0.5).sum() == 0                # nothing saturates
    x = np.concatenate([_gap(0.4), _vowel(0.5), _gap(0.6), _vowel(0.5), _gap(0.2)])
    out = sh(Nu.nucleus(coch(x)))
    share = out["stg"].mean(1)
    for onset in (400, 1500):
        assert share[onset:onset + 60].mean() > 3 * share[onset - 100:onset].mean()
        assert share[onset:onset + 60].mean() > 2 * share[onset + 200:onset + 400].mean()   # a burst, not a level
