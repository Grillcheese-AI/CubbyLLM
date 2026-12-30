"""Order 0164's regression comparer on made rows (`validation/regression_0164.py`): an unchanged read is unchanged; a
moved outcome is a change, its cause the rule when the subject's triple was left out; a right answer lost is counted
whatever its cause; a new wrong is 0164's: a certified value off the store's (0162's flag, or certified at "wrong"),
not 0163's kill on a "disagree" row answered with the store's value (Cowork, 14:59)."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation")]
R = pytest.importorskip("regression_0164")

SUBJ = {"a": "Jackie Stewart", "b": "Ann Lee", "c": "Bo Day"}
RIGHT = {"outcome": "right", "certified_wrong": False}


def test_an_unchanged_read_is_unchanged():
    rows = {i: dict(RIGHT) for i in SUBJ}
    out = R.compare(rows, dict(rows), {}, {}, SUBJ, set())
    assert out["unchanged"] and out["held"] and out["changed"] == 0 and out["rows"] == 3


def test_the_causes_the_right_lost_and_the_new_wrong():
    before = {"a": dict(RIGHT), "b": dict(RIGHT), "c": {"outcome": "refused", "kill": None}}
    after = {"a": {"outcome": "refused"}, "b": {"outcome": "refused"},
             "c": {"outcome": "wrong", "certified": True, "at": ["wrong"], "kill": "a wrong answer certified"}}
    recs = {"a": {"reason": "retrieval_exhausted"}, "b": {"reason": "no_plan"}}
    out = R.compare(before, after, {}, recs, SUBJ, {R.words("JackieStewart")})
    by = {c["id"]: c for c in out["changes"]}
    assert by["a"]["cause"] == "the rule" and by["b"]["cause"] == "not the rule"
    assert by["a"]["reason_after"] == "retrieval_exhausted"
    assert out["right lost"] == ["a", "b"] and out["new wrong"] == ["c"]
    assert not out["held"] and not out["unchanged"]


def test_a_kill_already_there_is_not_new():
    before = {"a": {"outcome": "wrong", "certified_wrong": True}}
    out = R.compare(before, {"a": {"outcome": "wrong", "certified_wrong": True}}, {}, {}, SUBJ, set())
    assert out["unchanged"] and out["new wrong"] == []


def test_a_store_valued_answer_on_a_disagree_row_is_no_wrong():
    before = {"d1": {"outcome": "refused, both shown", "certified": False, "at": [], "kill": None},
              "d2": {"outcome": "refused, both shown", "certified": False, "at": [], "kill": None}}
    after = {"d1": {"outcome": "answered right", "certified": True, "at": ["right"],
                    "kill": "a certified answer where the worlds disagree"},
             "d2": {"outcome": "answered", "certified": True, "at": ["wrong"],
                    "kill": "a certified answer where the worlds disagree"}}
    out = R.compare(before, after, {}, {}, {"d1": "Ann Lee", "d2": "Bo Day"}, {R.words("AnnLee"), R.words("BoDay")})
    assert out["new wrong"] == ["d2"] and out["right lost"] == [] and out["changed"] == 2
