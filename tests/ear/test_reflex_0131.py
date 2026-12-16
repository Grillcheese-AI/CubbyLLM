"""Order 0131, the second redo: the efferent reflex. Pins its claims, not its constants (those are set on development
material): off changes nothing; steady noise is turned down only after the attack; an onset after silence is not
turned down; the reflex looks only at the past; the same input gives the same output."""
import numpy as np
import pytest

pytest.importorskip("scipy")
from cubbyllm.ear.cortex import reflex  # noqa: E402
from cubbyllm.ear.cortex.cochlea import FS, Cochlea, basilar, erb_space, hair_cell, scaled  # noqa: E402


def _ihc(x):
    return hair_cell(basilar(scaled(x), erb_space(n=16)))


def test_off_and_a_zero_ceiling_leave_the_cochlea_bit_for_bit():
    x = np.random.default_rng(0).standard_normal(FS // 4) * 0.1
    off, none = Cochlea(channels=8)(x), Cochlea(channels=8, reflex=None)(x)
    zero = Cochlea(channels=8, reflex={"max_db": 0.0})(x)
    for k in ("ihc", "rate", "spikes"):
        assert np.array_equal(off[k], none[k]) and np.array_equal(off[k], zero[k])


def test_steady_noise_is_turned_down_after_the_attack_not_before():
    x = np.random.default_rng(1).standard_normal(3 * FS) * 0.1
    ihc = _ihc(x)
    out = reflex.apply(ihc, FS, ref_db=-40.0)        # a quiet room's floor well under this noise's
    first, last = slice(0, FS // 50), slice(2 * FS, 3 * FS)                 # the first 20 ms; the last second
    early_db = 20 * np.log10(ihc[:, first].mean(1) / out[:, first].mean(1))   # the attack has barely begun
    drop_db = 20 * np.log10(ihc[:, last].mean(1) / out[:, last].mean(1))
    assert np.all(early_db < 3.0) and np.all(drop_db > 6.0) and np.all(drop_db <= reflex.DEFAULT["max_db"] + 1e-6)
    louder = 20 * np.log10(ihc[:, last].mean(1) / reflex.apply(ihc * 4, FS, ref_db=-40.0)[:, last].mean(1) * 4)
    assert np.all(louder >= drop_db - 1e-6)                                  # more noise, turned down more (to the cap)


def test_an_onset_after_silence_is_not_turned_down():
    t = np.arange(FS) / FS
    x = np.concatenate([np.zeros(FS), 0.1 * np.sin(2 * np.pi * 1000 * t[:FS // 10])])
    ihc = _ihc(x)
    out = reflex.apply(ihc, FS)
    on = slice(FS, FS + FS // 20)                                            # the tone's first 50 ms
    assert np.allclose(out[:, on], ihc[:, on], rtol=1e-3, atol=1e-9)


def test_the_reflex_looks_only_at_the_past_and_repeats_itself():
    rng = np.random.default_rng(2)
    ihc = _ihc(rng.standard_normal(2 * FS) * 0.1)
    other = ihc.copy()
    other[:, FS:] *= 5.0                                                     # a different future, the same past
    a, b = reflex.apply(ihc, FS), reflex.apply(other, FS)
    assert np.array_equal(a[:, :FS], b[:, :FS]) and not np.array_equal(a[:, FS:], b[:, FS:])
    assert np.array_equal(a, reflex.apply(ihc, FS))


def test_one_floor_a_channel_turns_down_only_the_channels_above_theirs():
    ihc = _ihc(np.random.default_rng(3).standard_normal(2 * FS) * 0.1)
    ref = np.full(ihc.shape[0], 40.0)                                        # no channel's floor reaches +40 dB
    ref[:4] = -60.0                                                          # the first four: far below theirs
    out = reflex.apply(ihc, FS, ref_db=ref)
    last = slice(FS, 2 * FS)
    assert np.all(out[:4, last].mean(1) < ihc[:4, last].mean(1) * 0.5)
    assert np.array_equal(out[4:], ihc[4:])
