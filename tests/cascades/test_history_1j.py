"""Order 0134, step 1j: the splice rule, the rows, the Mantel-Haenszel ratio, the shared-offset permutation and the
block interval, on made-up data (no source is read here)."""
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import history_1j_rate as R  # noqa: E402
import history_1j_splice as S  # noqa: E402


def _seg(vals):
    return {"table": "A6", "country": "X", "sub": "D", "values": {str(y): v for y, v in vals.items()}}


def test_three_shared_years_splice_by_the_median_ratio_and_the_earlier_page_stands():
    a = {1900: 10.0, 1901: 10.0, 1902: 10.0, 1903: 10.0}
    b = {1901: 5.0, 1902: 5.0, 1903: 5.0, 1904: 6.0}
    out, c = S.splice([_seg(b), _seg(a)])
    assert c == {"spliced": 1, "refused": 0, "split": 0} and len(out) == 1
    assert out[0]["values"] == {1900: 10.0, 1901: 10.0, 1902: 10.0, 1903: 10.0, 1904: 12.0}


def test_two_shared_years_stay_split_and_a_spread_past_ten_percent_is_refused():
    a = {1900: 10.0, 1901: 10.0, 1902: 10.0}
    assert S.splice([_seg(a), _seg({1901: 5.0, 1902: 5.0, 1903: 5.0})])[1]["split"] == 1
    out, c = S.splice([_seg(a), _seg({1900: 5.0, 1901: 5.0, 1902: 4.0, 1903: 5.0})])
    assert c["refused"] == 1 and len(out) == 2


def test_b_rows_need_six_of_the_ten_years_before():
    rows_t, own, y = R.b_rows({1905, 1915}, set(range(1900, 1920)) - {1911, 1912, 1913, 1914, 1916})
    years = (rows_t + R.Y0).tolist()
    assert 1906 in years and 1905 not in years and 1915 in years and 1917 not in years
    assert own[years.index(1915)] == 1 / 6 and y[years.index(1915)] == 1


def test_the_window_needs_every_lag_covered_and_sees_any_event():
    a = R.APlace({1950}, set(range(1940, 1960)))
    wc, we = R.window([(a.ev, a.cov)], (0, 1, 2))
    i = lambda y: y - R.Y0  # noqa: E731
    assert wc[i(1945)] and not we[i(1945)] and we[i(1952)] and not we[i(1953)] and not wc[i(1941)]


def test_mh_matches_the_crude_ratio_in_one_stratum_and_removes_a_confounding_place():
    x = np.array([1, 1, 0, 0, 0, 0], float)
    y = np.array([1, 0, 1, 0, 0, 0], float)
    assert R.mh(np.zeros(6, int), x, y, 1) == (1 / 2) / (1 / 4)
    # place 0: high B rate, many shocks; place 1: low rate, few shocks; no effect within either.
    s = np.array([0] * 10 + [1] * 10)
    x = np.array([1] * 8 + [0] * 2 + [1] * 2 + [0] * 8, float)
    y = np.array([1, 1, 1, 1, 0, 0, 0, 0, 1, 0] + [0, 0, 0, 0, 0, 0, 0, 0, 0, 0], float)
    y[0:4], y[8] = 1, 1          # place 0: 4 of 8 in, 1 of 2 out = rate 0.5 both
    assert abs(R.mh(s, x, y, 2) - 1.0) < 1e-12


def test_the_shared_offset_keeps_clear_of_short_alignments():
    ks = R.draw_offsets([50, 30], draws=200)
    assert all(11 <= k % 50 <= 39 and 11 <= k % 30 <= 19 for k in ks)
    assert len(set(ks)) > 50


def test_the_shift_stays_inside_the_span():
    a = R.APlace({1950}, set(range(1940, 1960)))
    ev, cov = a.shifted(15)
    assert np.flatnonzero(ev).tolist() == [1945 - R.Y0] and cov.sum() == 20


def test_the_permutation_p_and_the_block_interval():
    assert R.p_two_sided(2.0, [1.0] * 99 + [3.0]) == 2 / 101
    assert R.p_two_sided(None, [1.0]) == 1.0
    rng = np.random.default_rng(0)
    n = 4000
    x = (rng.random(n) < 0.2).astype(float)
    y = (rng.random(n) < np.where(x > 0, 0.4, 0.2)).astype(float)
    lo, hi = R.interval(np.zeros(n, int), x, y, np.arange(n), 1, boot=300)
    assert 1.5 < lo < 2.0 < hi < 2.6
