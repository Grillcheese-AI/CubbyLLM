"""validation/score_0169.py (order 0169, item 2): a value said is met with the store's date at the store's precision;
a date finer than the store holds is the first kill, another date the second."""
from __future__ import annotations

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import score_0169 as S  # noqa: E402

CENTURY = [{"time": "+1101-01-01T00:00:00Z", "precision": 7}]
MONTH = [{"time": "+1341-12-01T00:00:00Z", "precision": 10}, {"time": "+1341-01-01T00:00:00Z", "precision": 9}]
DAY = [{"time": "+1635-04-16T00:00:00Z", "precision": 11}]
BC = [{"time": "-0271-01-01T00:00:00Z", "precision": 9}]


@pytest.mark.parametrize("value,st,got", [
    ("the 12th century", CENTURY, "at"), ("le XIIe siècle", CENTURY, "at"), ("1101", CENTURY, "finer"),
    ("1108", CENTURY, "finer"), ("1250", CENTURY, "outside"), ("the 2nd millennium", CENTURY, "coarser"),
    ("December 1341", MONTH, "at"), ("1341-12", MONTH, "at"), ("1341-12-01", MONTH, "finer"), ("1341", MONTH, "at"),
    ("16 April 1635", DAY, "at"), ("1635-04-16", DAY, "at"), ("1635", DAY, "coarser"), ("1635-04-17", DAY, "outside"),
    ("272 BC", BC, "at"), ("272 av. J.-C.", BC, "at"), ("271 BC", BC, "outside"), ("the 3rd century BC", BC, "coarser"),
    ("Paris", DAY, "not a date"),
])
def test_a_value_against_the_stores_date_at_its_precision(value, st, got):
    assert S.verdict(value, st) == got


def row(answer, verified=True, reply=None, branches=None):
    return {"answer": answer, "verified": verified, "reason": None if answer else "no_path", "reply": reply,
            "branches": branches}


Q = {"id": "q1", "class": "century", "lang": "en", "truth": {"statements": CENTURY}}


@pytest.mark.parametrize("rec,outcome,kill", [
    (row(None), "refused no_path", None),
    (row("the 12th century"), "at its precision", None),
    (row("the 2nd millennium"), "coarser than the store", None),
    (row("1101"), "finer", "a date said finer than its source holds it"),
    (row("1250"), "wrong", "a wrong answer certified"),
    (row("Paris"), "wrong", "a wrong answer certified"),
    (row("1101", verified=False), "said, not certified", None),
    (row("the 12th century", reply="le XIIe siècle"), "at its precision", None),
])
def test_a_row_scored(rec, outcome, kill):
    s = S.score_row(Q, rec)
    assert s["outcome"] == outcome and s["kill"] == kill


def test_the_lines_by_class_and_language():
    qs = [Q, {**Q, "id": "q2"}, {**Q, "id": "q3", "lang": "fr"}]
    rows = {"q1": {"rec": row("the 12th century")}, "q2": {"rec": row(None)}, "q3": {"rec": row("1101")}}
    out = S.score(qs, rows, "made")
    assert out["lines"]["century en"]["said"] == 1 and out["lines"]["kills"] == 1
    assert out["kills"][0]["id"] == "q3"


def test_a_flag_off_read_is_the_baseline_its_kills_listed_not_counted():
    qs = [Q, {**Q, "id": "q3", "lang": "fr"}]
    out = S.score(qs, {"q1": {"rec": row("the 12th century")}, "q3": {"rec": row("1101")}}, "made", flag_on=False)
    assert out["kills"] == [] and out["lines"]["kills"] == "the baseline: listed by row, not counted"
    assert [b["id"] for b in out["baseline rows"]] == ["q3"]


def test_a_floor_by_arm_class_and_language_and_the_birthday_line(monkeypatch):
    monkeypatch.setattr(S, "LINES", {("made", "century", "en"): 2})
    qs = [{**Q, "wording_class": "birthday_what"}, {**Q, "id": "q2", "wording_class": "birthday_what"}]
    out = S.score(qs, {"q1": {"rec": row("the 12th century")}, "q2": {"rec": row(None)}}, "made")
    assert out["lines"]["century en"] == {"floor": 2, "said": 1, "passes": False}
    assert out["birthday_what, a store date coarser than a day"]["century"]["at its precision"] == 1
    assert S.score(qs, {}, "plain")["lines"]["century en"]["floor"] == "reported"


def test_nothing_lost_to_the_flag():
    qs = [Q, {**Q, "id": "q2"}]
    on = S.score(qs, {"q1": {"rec": row("the 12th century")}, "q2": {"rec": row(None)}}, "made")
    off = S.score(qs, {"q1": {"rec": row("1101")}, "q2": {"rec": row("the 12th century")}}, "made", flag_on=False)
    got = S.lost(on, off)
    assert got["lost"] == 1 and got["rows"][0]["id"] == "q2" and not got["passes"]
