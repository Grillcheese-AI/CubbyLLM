"""Order 0134, step 1l: the epoch rules and the price gap, on made-up data (no source is read here)."""
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import history_1j_rate as R  # noqa: E402
import history_1l_epochs as EP  # noqa: E402
import history_1l_prices as PR  # noqa: E402


def test_a_key_year_needs_five_clean_years_before_it():
    assert EP.keep([1800, 1803, 1806, 1815]) == [1800, 1806, 1815]
    assert EP.shifted([1890], (1000, 1899), 20) == [1010]


def test_the_anomaly_is_the_window_minus_the_five_years_before():
    s = {y: 0.0 for y in range(1790, 1810)}
    s.update({1800: -3.0, 1801: -3.0, 1802: -3.0})
    p = EP.Place(s, scale=False)
    assert np.allclose(p.anomaly(np.array([1800])), [-3.0])
    thin = EP.Place({1795: 0.0, 1796: 0.0, 1800: -1.0, 1801: -1.0}, scale=False)
    assert np.isnan(thin.anomaly(np.array([1800])))[0]          # 2 baseline years: under 3


def test_each_record_counts_once_whatever_its_number_of_places():
    flat = {y: 0.0 for y in range(1790, 1810)}
    cold = {**flat, 1800: -2.0, 1801: -2.0, 1802: -2.0}
    recs = {"one": {"a": ("N", cold)}, "many": {f"p{i}": ("N", flat) for i in range(27)}}
    keys, a = EP.composite(EP.build(recs, scale=False), {"N": [1800], "S": []})
    assert keys.tolist() == [1800] and np.allclose(a, [-1.0])     # (-2 + 0) / 2, not (-2 + 27 x 0) / 28


def test_a_place_reads_only_its_own_hemispheres_key_years():
    flat = {y: 0.0 for y in range(1790, 1810)}
    cold = {**flat, 1800: -2.0, 1801: -2.0, 1802: -2.0}
    recs = {"r": {"south": ("S", cold), "north": ("N", flat)}}
    _, a = EP.composite(EP.build(recs, scale=False), {"N": [1800], "S": []})
    assert np.allclose(a, [0.0])


def test_the_price_gap_is_within_markets_and_row_weighted():
    a = {"X": R.APlace({1850}, set(range(1800, 1900)))}
    b = {"m1": {y: (0.5 if 1850 <= y <= 1852 else 0.0) for y in range(1820, 1880)},
         "m2": {y: 0.1 for y in range(1820, 1840)}}
    ld = PR.Lead(a, b, ["m1", "m2"], lambda q: ["X"], (0, 1, 2))
    mask, x = ld.state()
    assert np.isclose(ld.gap(mask, x), 0.5)                        # m2 has no row in the window: left out
