"""Order 0134, step 1m: the shocks' rules, the outcomes' series, the common movement, and the method's power on
planted data (nothing here reads the real records)."""
import math
import sys
import pathlib

import numpy as np
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))

import history_1m_epochs as E  # noqa: E402
import history_1m_series as S  # noqa: E402
import history_1m_shocks as K  # noqa: E402


def _shock(kind, fips, month, size=50.0, size_of="deaths"):
    return K.Shock(kind, fips, month, 1, size, size_of, f"{kind}{fips}{month}")


def test_bands_and_the_held_out_rule():
    assert _shock("flood", "AA", 0, 9).band == "1-9" and _shock("flood", "AA", 0, 1000).band == "1000+"
    assert _shock("eruption", "AA", 0, 0).band == "none"
    assert _shock("drought", "AA", 0, 2e6, "affected").band == "1e6-1e7"
    assert K.held_out("ABC") == K.held_out("ABC")
    share = sum(K.held_out(f"C{i:03d}") for i in range(1000)) / 1000
    assert 0.2 < share < 0.3


def test_the_symmetric_clean_baseline():
    m = S.month_of(2018, 6)
    sh = [_shock("flood", "AA", m), _shock("storm", "AA", m),           # one month: both skipped
          _shock("flood", "BB", m), _shock("storm", "BB", m - 7),         # 7 months before: clean
          _shock("flood", "CC", m), _shock("storm", "CC", m - 6)]         # 6 months before: skipped
    kept, skipped = K.clean(sh, m, m)
    assert {s.fips for s in kept} == {"BB"} and len(skipped) == 3      # CC's storm lies outside the range read


def test_b2_year_on_year_with_the_inflation_cut(tmp_path):
    f = tmp_path / "wfp_food_prices_global_2018.csv"
    head = "countryiso3,date,admin1,admin2,market,market_id,latitude,longitude,category,commodity,commodity_id,unit," \
           "priceflag,pricetype,currency,price,usdprice\n"
    rows = []
    for y in (2016, 2017, 2018):
        for mo in range(1, 13):
            p_a = 100 * (1.1 ** (y - 2016))                     # 10% a year, no season left after the year's step
            p_b = 100 * (3 ** (y - 2016))                       # prices tripling: cut
            rows.append(f"AAA,{y}-{mo:02d}-15,,,m,1,0,0,c,rice,1,KG,actual,Retail,X,{p_a},1\n")
            rows.append(f"BBB,{y}-{mo:02d}-15,,,m,2,0,0,c,rice,1,KG,actual,Retail,X,{p_b},1\n")
            rows.append(f"AAA,{y}-{mo:02d}-15,,,m,1,0,0,c,rice,1,KG,actual,Wholesale,X,999,1\n")
    f.write_text(head + "".join(rows), encoding="utf-8")
    g = S.Grid(["AA", "BB"])
    a, info = S.b2([str(f)], {"AAA": "AA", "BBB": "BB"}, g)
    t = S.month_of(2018, 3) - S.M0
    assert a[0, t] == pytest.approx(math.log(1.1)) and math.isnan(a[1, t])
    assert math.isnan(a[0, S.month_of(2016, 6) - S.M0])            # no year before it
    assert info["high_inflation_left_out"] == 24 and info["series_24m"] == 2


def test_the_common_movement_comes_out():
    a = np.zeros((4, 10))
    a[:, 5] += 1.0                                                  # a world-wide wave
    a[0, 5] += 0.3                                                  # and a local shock on top of it
    h = np.zeros((4, 10), dtype=bool)
    h[0, 5] = True
    b = S.common_out(a, h)
    assert b[0, 5] == pytest.approx(0.3) and b[1, 5] == pytest.approx(0.0)


def _planted(effect, n_c=40, n_m=120, seed=1):
    rng = np.random.default_rng(seed)
    b = rng.normal(0, 0.1, (n_c, n_m))
    ci = rng.integers(0, n_c, 150)
    s = S.M0 + rng.integers(10, n_m - 10, 150)
    for c, m in zip(ci, s):
        b[c, m - S.M0: m - S.M0 + 2] += effect
    return b, ci, s


@pytest.mark.parametrize("effect, small", [(0.5, True), (0.0, False)])
def test_the_method_finds_a_planted_effect_and_not_a_null(effect, small):
    b, ci, s = _planted(effect)
    g = [(ci, s, S.M0 + 10, S.M0 + 109, np.arange(len(ci)))]
    r = E.test(b, g, (0, 1), (-6, -1), (2, 4), np.zeros_like(b), 0, b.shape[0], draws=300)
    assert (r["p"] <= 0.05) == small and (r["interval"][0] > 0) == small
    if small:
        assert r["effect"] == pytest.approx(0.5, abs=0.1)


def test_clean_mask_counts_the_moved_and_the_others():
    o = np.zeros((2, 20))
    o[0, 3] = 1                                                     # another shock 2 months before
    ci, s = np.array([0, 1]), np.array([S.M0 + 5, S.M0 + 5])
    assert E.clean_mask(ci, s, o, 2, 20, 6).tolist() == [False, True]


def test_the_wrong_place_is_far_and_of_similar_size():
    n_m = 30
    raw = np.vstack([np.full(n_m, -3.0), np.full(n_m, -3.1), np.full(n_m, -6.0), np.full(n_m, -3.05)])
    at = [(0, 0), (0, 50), (0, 60), (0, 1)]                         # country 3 is close by: never chosen
    far = E.wrong_place(np.array([0]), np.array([S.M0 + 20]), raw, np.zeros((4, n_m), bool), np.isfinite(raw), at)
    assert far.tolist() == [1]


def test_the_read_writes_numpy_values():
    import json

    import numpy as np
    from validation.exp_history_0134_1m import dumps
    got = json.loads(dumps({"passes": np.bool_(True), "p": np.float64(0.5), "n": np.int64(3), "a": np.arange(2)}))
    assert got == {"passes": True, "p": 0.5, "n": 3, "a": [0, 1]}
