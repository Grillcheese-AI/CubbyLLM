"""Order 0134, step 1d: each year is read with links learned only before it, scored on that year alone; the line per
B root is 1b's gate on the years pooled and skill above 0 against the burst baseline in at least 5 of the 7."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import exp_cascades_0134_1d as d1  # noqa: E402
from cascade_synth import world  # noqa: E402
from cubbyllm.cascades.event import day_of  # noqa: E402
from cubbyllm.cascades.link import Link, Pattern, Relation  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402

GOOD = [(.8, .3, .3, 1)] * 6 + [(.2, .3, .3, 0)] * 14          # skill above 0 against both, 20 firings a year
FLAT = [(.3, .3, .3, 1)] * 6 + [(.3, .3, .3, 0)] * 14          # skill 0 against both


def _link(i: str, b: str = "cameo:17") -> Link:
    return Link(i, "learned", Pattern(("cameo:14",), place="XX"), Pattern((b,)), Relation(same_place="country"),
                lag=7, km=50.0)


def _years(good_years: set[int]) -> dict:
    out = {}
    for y in range(2017, 2024):
        rows = GOOD if y in good_years else FLAT
        out[y] = ([_link("L1")], {"L1": {"firings": [(f"{y}-03",) + r for r in rows] * 3}})
    return out


def test_a_root_passes_only_if_it_beats_the_burst_baseline_in_5_of_7_years():
    res = d1.line(_years({2017, 2018, 2019, 2020, 2021, 2022}), boot=200)
    assert res["per_root"]["cameo:17"]["line"] == "pass" and res["passing"] == ["cameo:17"]
    assert res["per_root"]["cameo:17"]["years_above_burst"] == [2017, 2018, 2019, 2020, 2021, 2022]


def test_a_pooled_pass_in_fewer_years_is_one_era_s_not_a_pass():
    res = d1.line(_years({2017, 2018, 2019, 2020}), boot=200)
    r = res["per_root"]["cameo:17"]
    assert r["verdict"] == "pass" and r["line"].startswith("one era's") and res["passing"] == []


def test_each_year_learns_only_before_it_and_is_scored_on_it_alone(tmp_path):
    store = EventStore(tmp_path / "events.sqlite")
    store.add(world(first=dt.date(2021, 1, 1), last=dt.date(2023, 12, 31)))
    out = tmp_path / "1d"
    out.mkdir()
    res = d1.one_year(store, out, 2023, day_of(dt.date(2021, 1, 1)), log=lambda m: None)
    firings = [json.loads(x) for x in (out / "firings_2023.jsonl").read_text(encoding="utf-8").splitlines()]
    assert res["learned"] == len(firings) > 0
    months = {f[0] for x in firings for f in x["firings"]}
    assert months and all(m.startswith("2023-") for m in months)
    assert not (out / "_firings_2023.jsonl").exists()                # the year's file is whole or absent
