"""Order 0131, step 1 (H-S18): the hearing cortex on sounds made here.

- the cochlea: ERB-spaced centres; the same waveform and seed give the same spikes; silence gives the spontaneous rates;
  fibres phase-lock to a low tone and not to a high one;
- the nucleus: octopus cells fire once at each onset and not in a steady vowel, and catch dense onsets from a dip;
  choppers follow the level;
- the sheet: calibrated on silence, both layers rest within 1% to 4%, none saturated; the STG bursts after a pause.
- the STG's populations (step 1's redo): A1 and step 1's onset wiring kept; the sustained neurons read a band and its
  flanks, hold through a vowel and follow their band.
- the delays partition the sustained synapses and move their answer later; the recurrent weights keep Dale's law; the
  stepped population with no recurrent weight is the same neurons as the whole-timeline run.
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
    share = out["stg"][:, :sh.n_on].mean(1)                       # the onset population
    for onset in (400, 1500):
        assert share[onset:onset + 60].mean() > 3 * share[onset - 100:onset].mean()
        assert share[onset:onset + 60].mean() > 2 * share[onset + 200:onset + 400].mean()   # a burst, not a level


def test_the_stg_populations_keep_a1_and_step1s_onset_wiring():
    full, half = Sheet(per=8, stg=256, onset=1.0), Sheet(per=8, stg=256, onset=0.5, band=1, surround=0.5)
    assert all(np.array_equal(full.W[k], half.W[k]) for k in ("tono", "octopus"))      # A1 unchanged
    assert full.n_on == 256 and full.W["sus"].shape[0] == 0                             # onset=1.0: step 1's layer
    assert half.n_on == 128 and (full.W["stg"][:128] != half.W["stg"]).nnz == 0         # the onset rows are step 1's


def test_sustained_neurons_read_a_band_and_its_flanks():
    sh = Sheet(per=8, stg=64, onset=0.5, band=2, surround=0.5)
    W = sh.W["sus"].tocoo()
    d = np.abs(sh.home[W.col] - sh.sus_home[W.row])
    assert np.all(d[W.data > 0] <= 2) and np.all((d[W.data < 0] > 2) & (d[W.data < 0] <= 6))


def test_the_sustained_population_holds_through_a_vowel_and_follows_its_band():
    coch = C.Cochlea()
    sh = Sheet(per=8, stg=256, onset=0.25, band=1, surround=0.5, tau_sus=20.0)
    sh.calibrate(Nu.nucleus(coch(_gap(1.0))))
    out = sh(Nu.nucleus(coch(np.concatenate([_gap(0.4), _vowel(0.6), _gap(0.2)]))))
    sus = out["stg"][:, sh.n_on:]
    early, late = sus[400:460].mean(), sus[800:1000].mean()
    assert late > 2 * sus[100:400].mean() and late > 0.5 * early                        # it holds, it does not fade
    t = np.arange(int(0.5 * FS)) / FS
    hi = 0.05 * np.sin(2 * np.pi * 3000 * t)
    got = sh(Nu.nucleus(coch(np.concatenate([_gap(0.3), hi]))))["stg"][300:, sh.n_on:].mean(0)
    cf = coch(_gap(0.01))["cf"]
    near = np.abs(cf[sh.sus_home] - 3000) < 600
    assert got[near].mean() > 2 * got[cf[sh.sus_home] < 800].mean()                    # a 3 kHz tone, its band fires


def test_the_delays_partition_the_synapses_and_answer_later():
    flat, late = Sheet(per=8, stg=64, onset=0.5, band=1, delays=0), Sheet(per=8, stg=64, onset=0.5, band=1, delays=40)
    assert list(flat.W["by_lag"]) == [0] and set(late.W["by_lag"]) <= {0, 10, 20, 30, 40}
    assert abs(sum(late.W["by_lag"].values()) - late.W["sus"]).sum() < 1e-6
    a1 = np.zeros((400, flat.home.size), np.uint8)
    a1[100] = 1                                                  # one spike in every A1 neuron
    f, d = flat.stg_currents(a1)[:, flat.n_on:], late.stg_currents(a1)[:, late.n_on:]
    assert d[100:110].sum() < 0.5 * f[100:110].sum()            # less at once
    assert abs(d.sum() - f.sum()) < 0.1 * abs(f.sum())           # the same input, later


def test_the_recurrence_keeps_dale_and_stepping_is_the_same_neurons():
    from cubbyllm.ear.cortex.sheet import K_REC, _neurons
    sh = Sheet(per=8, stg=128, onset=0.5, band=1, recur=1.0)
    W = sh.W["rec"].tocsc()
    assert W.diagonal().sum() == 0 and np.all(np.diff(sh.W["rec"].indptr) == K_REC)
    signs = [np.unique(np.sign(W[:, j].data)) for j in range(W.shape[1]) if W[:, j].nnz]
    assert all(len(v) == 1 for v in signs)                       # a source is excitatory or inhibitory, not both
    assert 0.1 < np.mean([v[0] < 0 for v in signs]) < 0.3
    cur = np.random.default_rng(0).normal(0.3, 0.5, (300, 64)).astype(np.float32)
    from scipy.sparse import csr_matrix
    sh.W["rec"] = csr_matrix((64, 64), dtype=np.float32)
    assert np.array_equal(sh._stepped(cur), _neurons(cur))



def test_the_sheets_defaults_are_the_rounds_frozen_pick():
    sh = Sheet(per=8, stg=64)
    assert (sh.onset, sh.band, sh.surround, sh.tau_sus, sh.delays, sh.recur) == (0.5, 1, 0.5, 5.0, 40, 0.0)
    assert sh.n_on == 32
