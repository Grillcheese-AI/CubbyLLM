"""Order 0131, section 11's stage B: the sheet's new options. Off, the sheet is today's; ON/OFF pairs are negated
partners on the same lags; the depression's constants act on the onset synapses."""
import numpy as np
import pytest

pytest.importorskip("scipy")
from cubbyllm.ear.cortex import sheet as S  # noqa: E402


def _a1(T=600, n=64 * S.PER, rate=0.02, seed=0):
    return (np.random.default_rng(seed).random((T, n)) < rate).astype(np.float32)


def test_the_defaults_are_todays_sheet_bit_for_bit():
    a1 = _a1()
    a, b = S.Sheet(), S.Sheet(u=S.U, recover_ms=S.RECOVER_MS, onoff=False)
    for k in ("tono", "octopus"):
        assert np.array_equal(a.W[k], b.W[k])
    assert (a.W["sus"] != b.W["sus"]).nnz == 0
    assert np.array_equal(a.stg_currents(a1), b.stg_currents(a1))


def test_off_neurons_carry_their_partners_weights_negated_on_the_same_lags():
    sh = S.Sheet(onoff=True)
    m = sh.stg - sh.n_on
    h = m // 2
    W = sh.W["sus"].toarray()
    assert np.allclose(W[h:2 * h], -W[:h]) and np.abs(W[:h]).sum() > 0
    for d, Wd in sh.W["by_lag"].items():
        Wd = Wd.toarray()
        assert np.allclose(Wd[h:2 * h], -Wd[:h])
    assert np.array_equal(sh.sus_home[h:2 * h], sh.sus_home[:h])
    a1 = _a1()
    on, off = sh.stg_currents(a1)[:, sh.n_on:sh.n_on + h], sh.stg_currents(a1)[:, sh.n_on + h:sh.n_on + 2 * h]
    assert np.allclose(on, -off, atol=1e-5)


def test_faster_recovery_leaves_the_onset_synapses_less_depressed():
    a1 = _a1(T=2000)
    slow = S.Sheet()._onset_currents(a1)[1000:].mean()
    fast = S.Sheet(u=0.2, recover_ms=125.0)._onset_currents(a1)[1000:].mean()
    assert fast > 1.5 * slow
