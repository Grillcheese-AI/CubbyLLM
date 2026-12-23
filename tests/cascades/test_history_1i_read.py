"""Order 0134, step 1i: the read's parts on made-up data (no source is read here): the kinds' rules, the outlines,
the lag windows, the forecasts finding a planted lead and not a missing one, the shuffle and BH."""
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import exp_history_0134_1i as X  # noqa: E402
import history_1i_events as E  # noqa: E402
import history_1i_model as K  # noqa: E402
import history_1i_older as O  # noqa: E402
import ne_outlines  # noqa: E402

SQUARE = [[(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)], [(4, 4), (6, 4), (6, 6), (4, 6), (4, 4)]]


def test_a_polygon_holds_its_inside_and_not_its_hole():
    polys = [SQUARE]
    assert ne_outlines.inside(polys, 2, 2) and not ne_outlines.inside(polys, 5, 5)
    assert not ne_outlines.inside(polys, 11, 5) and not ne_outlines.inside(polys, -1, -1)


def test_cells_use_the_outline_when_there_is_one_else_the_rectangle():
    xy = [(2.0, 2.0), (5.0, 5.0), (12.0, 2.0)]
    shapes = {"A": [SQUARE], "B": [[[(11, 1), (13, 1), (13, 3), (11, 3), (11, 1)]]]}
    assert O.cells({"shape": "outline", "outline": "A+B"}, xy, shapes) == [0, 2]
    rect = {"shape": "rectangle", "lat_s": 0.0, "lat_n": 6.0, "lon_w": 0.0, "lon_e": 6.0}
    assert O.cells(rect, xy, shapes) == [0, 1]


def test_the_kinds_rules_need_six_of_the_ten_years_before():
    base = {y: 100.0 for y in range(1, 11)}
    assert E.fires("harvest", {**base, 11: 79.0}, 11) and not E.fires("harvest", {**base, 11: 80.0}, 11)
    assert E.fires("price", {**base, 11: 126.0}, 11) and E.fires("trade", {**base, 11: 69.0}, 11)
    assert E.fires("disputes", {**base, 11: 201.0}, 11) and not E.fires("disputes", {**base, 11: 200.0}, 11)
    few = {y: 100.0 for y in range(6, 11)}
    assert E.fires("harvest", {**few, 11: 1.0}, 11) is None
    wobble = {y: 100.0 + (y % 2) for y in range(1, 11)}
    assert E.fires("death", {**wobble, 11: 102.5}, 11) and not E.fires("death", {**wobble, 11: 101.5}, 11)


def test_a_window_is_empty_when_any_lag_year_is_uncovered():
    src = [({5}, set(range(0, 10)))]
    assert K.a_window(src, 7, (0, 1, 2)) == 1 and K.a_window(src, 9, (0, 1, 2)) == 0
    assert K.a_window(src, 11, (0, 1, 2)) is None


def test_the_shift_keeps_each_places_counts_inside_its_span():
    src = [({1, 2}, set(range(0, 10)))]
    (e, c), = K.shift(src, 3)
    assert e == {4, 5} and c == set(range(10))
    (e, _), = K.shift(src, 9)
    assert e == {0, 1}


def _rows(lead: bool, n: int = 3000, seed: int = 0):
    rng = np.random.default_rng(seed)
    a = rng.random(n) < 0.3
    p = np.where(a, 0.5, 0.1) if lead else np.full(n, 0.2)
    y = rng.random(n) < p
    learn = np.arange(n) < n // 2
    return {"own": rng.random(n) * 0.1, "era": np.full(n, 0.2), "a": a.astype(int), "y": y.astype(int),
            "learn": learn, "block": np.arange(n) % 10}


def test_a_planted_lead_is_found_and_scored_on_rows_it_never_learned_from():
    r = K.year_link(_rows(True))
    assert r["p"] < 1e-6 and r["sign"] == 1 and r["scored_sign"] == 1 and r["skill"] > 0.05
    assert r["events_in_window"] >= 20 and K.block_low(r["f"], r["b"], r["o"], r["block"], 200) > 0


def test_without_a_lead_the_p_values_are_calibrated_and_there_is_no_skill():
    runs = [K.year_link(_rows(False, seed=s)) for s in range(40)]
    assert sum(r["p"] < 0.05 for r in runs) <= 6
    assert max(r["skill"] for r in runs) < 0.05


def test_era_link_finds_a_planted_rate_and_needs_eight_to_learn():
    rng = np.random.default_rng(1)
    n = 40
    a = rng.random(n)
    tr = {"b0": rng.random(n) * 0.1, "m": np.full(n, 0.1), "a": a, "y": 0.5 * a + rng.normal(0, 0.02, n),
          "learn": np.arange(n) < 20, "block": np.arange(n) % 5}
    r = K.era_link(tr)
    assert r["p"] < 1e-6 and r["skill"] > 0.5 and r["scored_with_event"] >= 20
    few = {k: v[:7] for k, v in tr.items()}
    assert K.era_link({**few, "learn": np.ones(7, bool)})["fit"] is False


def test_bh_keeps_the_smallest_up_to_the_last_rank_under_the_line():
    assert X.bh([0.001, 0.02, 0.5, 0.04], q=0.1) == [True, True, False, True]
    assert X.bh([0.2, 0.3], q=0.1) == [False, False]
