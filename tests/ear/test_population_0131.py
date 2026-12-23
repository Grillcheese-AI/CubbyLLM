"""Order 0131, section 17: the nerve's fibres as a population. Off, the cochlea is today's; on, each class's count a
sample has the dead-time-corrected rate's mean, phase locking is kept, and the nucleus sees the counts scaled to 6
fibres' mean."""
import numpy as np
import pytest

pytest.importorskip("scipy")
from cubbyllm.ear.cortex import cochlea as C  # noqa: E402
from cubbyllm.ear.cortex import nucleus as Nu  # noqa: E402

FS = C.FS


def _tone(f=300.0, s=0.5, a=0.1):
    t = np.arange(int(FS * s)) / FS
    return a * np.sin(2 * np.pi * f * t)


def test_off_is_todays_cochlea():
    x = _tone()
    a, b = C.Cochlea(channels=8)(x), C.Cochlea(channels=8, population=None)(x)
    assert np.array_equal(a["spikes"], b["spikes"]) and "scale" not in a


def test_counts_follow_the_dead_time_corrected_rate():
    x = _tone(s=1.0)
    out = C.Cochlea(channels=8, population=60)(x)
    assert out["spikes"].shape == (8 * 3, len(x)) and out["scale"] == pytest.approx(0.1)
    per, first = sum(C.FIBRES), np.cumsum((0,) + C.FIBRES[:-1])
    rows = (np.arange(8)[:, None] * per + first[None, :]).reshape(-1)
    r = out["rate"][rows].astype(np.float64)
    want = np.tile([10, 20, 30], 8) * (r / (1 + r * 0.00175)).mean(1) / FS
    got = out["spikes"].astype(np.float64).mean(1)
    assert np.all(np.abs(got - want) <= 4 * np.sqrt(want / len(x)) + 1e-6)     # within 4 Poisson s.d.


def test_phase_locking_is_kept_in_a_low_channel():
    x = _tone(f=300.0, s=1.0)
    out = C.Cochlea(channels=16, population=60)(x)
    ch = int(np.argmin(np.abs(out["cf"] - 300.0)))
    n = out["spikes"][out["channel"] == ch].sum(0).astype(np.float64)
    ph = 2 * np.pi * 300.0 * np.arange(len(x)) / FS
    vs = abs((n * np.exp(1j * ph)).sum()) / n.sum()
    assert vs > 0.3


def test_the_nucleus_sees_six_fibres_mean():
    x = _tone(s=1.0)
    today = Nu.per_channel(*(lambda o: (o["spikes"], o["channel"], 8))(C.Cochlea(channels=8)(x)))
    pop = C.Cochlea(channels=8, population=60)(x)
    scaled = Nu.per_channel(pop["spikes"], pop["channel"], 8) * pop["scale"]
    assert np.allclose(scaled.mean(1), today.mean(1), rtol=0.15, atol=0.002)
    assert Nu.nucleus(pop)["counts"].mean() == pytest.approx(scaled.mean(), rel=1e-5)
