"""Order 0163's regression comparison on made rows (`validation/regression_0163.py`)."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation")]
G = pytest.importorskip("regression_0163")


def test_a_right_answer_lost_to_the_check_is_lost_and_listed_by_cause():
    before = {"a": {"outcome": "right"}, "b": {"outcome": "wrong"}, "c": {"outcome": "right"}, "d": {"outcome": "refused no_plan"}}
    after = {"a": {"outcome": "right"}, "b": {"outcome": "refused worlds_disagree"}, "c": {"outcome": "refused worlds_disagree"},
             "d": {"outcome": "answered", "certified_wrong": True}}
    recs = {"b": {"reason": "worlds_disagree", "worlds_agree": {"outcome": "worlds_disagree"}},
            "c": {"reason": "worlds_disagree"}, "d": {"reason": None}}
    out = G.compare(before, after, {}, recs)
    assert out["changed"] == 3 and out["right lost"] == ["c"] and out["new wrong"] == ["d"] and not out["held"]
    by = {c["id"]: c["cause"] for c in out["changes"]}
    assert by == {"b": "the check", "c": "the check", "d": "not the check"}


def test_no_change_holds():
    rows = {"a": {"outcome": "right"}}
    assert G.compare(rows, rows, {}, {})["held"]


def test_a_wrong_certified_on_both_sides_is_not_new():
    rows = {"a": {"outcome": "answered", "certified_wrong": True}}
    assert G.compare(rows, rows, {}, {})["new wrong"] == []
