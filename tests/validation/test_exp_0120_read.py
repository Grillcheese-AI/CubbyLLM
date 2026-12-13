"""Pins for order 0120's read (`validation/exp_0120_read.py`, `exp_0120_report.py`): the measures Cowork accepted
(2026-12-12), the added time turn by turn, and the pre-registered line and kill."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))

from exp_0120_read import ARMS, MIX, apply_arm, outcome  # noqa: E402
from exp_0120_report import added_ms, line, route_read, summarize  # noqa: E402


def row(item, reply, gold=None, dont_know=False, kind=None):
    return {"item": item, "reply": reply, "gold": gold, "dont_know": dont_know, "kind": kind}


def test_the_measures():
    assert outcome(row("facts", "He was born in Bellingham.", ["Bellingham"])) == "right"
    assert outcome(row("facts", "He was born in Boston.", ["Bellingham"])) == "wrong"
    assert outcome(row("facts", "I don't know.", ["Bellingham"], dont_know=True)) == "refused"
    assert outcome(row("plans", "121", ["121"])) == "right" and outcome(row("plans", "1,210", ["121"])) == "wrong"
    assert outcome(row("plans", None, ["121"])) == "refused"
    assert outcome(row("memory", "Got it.", kind="learn")) == "right"
    assert outcome(row("memory", "Nice!", kind="chat")) == "other"      # spoken, not kept: neither right nor wrong
    assert outcome(row("talk", "Me too!")) == "right"


def test_the_set_and_the_arms():
    assert MIX == {"facts": 100, "talk": 100, "memory": 50, "plans": 50}
    import os
    apply_arm("P")
    assert os.environ["CB_THINK"] == "1" and os.environ["CB_THINK_ROUTES"] == "1"
    apply_arm("PR")
    assert os.environ["CB_THINK"] == "1" and "CB_THINK_ROUTES" not in os.environ
    apply_arm("T")
    assert "CB_THINK" not in os.environ and ARMS["T"] == {}


def turns(arm, outcomes, ms, think=None):
    return [{"i": i, "arm": arm, "item": "facts", "outcome": o, "ms": m, "think": think}
            for i, (o, m) in enumerate(zip(outcomes, ms))]


def test_the_line_and_the_kill():
    t = turns("T", ["right", "refused", "refused", "wrong"] * 5, [100] * 20)
    pr = turns("PR", ["right", "right", "refused", "wrong"] * 5, [300] * 20,
               think={"items": ["facts"], "rejected": ["web"], "ms": 40, "rescued": True, "attempts": [{"frame": 1}]})
    got = line(summarize(t + pr, [])["arms"], t + pr)
    assert got["checks"] == {"right_at_least_T_plus_5_points": True, "wrong_not_above_T": True,
                             "median_added_ms_at_most_300": True}
    assert got["line_met"] and not got["kill"] and added_ms(t + pr, "PR") == 200
    worse = turns("PR", ["right", "right", "wrong", "wrong"] * 5, [100] * 20)
    got = line(summarize(t + worse, [])["arms"], t + worse)
    assert got["kill"] and not got["checks"]["wrong_not_above_T"]
    same = turns("PR", ["right", "refused", "refused", "wrong"] * 5, [100] * 20)
    assert line(summarize(t + same, [])["arms"], t + same)["kill"]          # right not above T's
    think = summarize(t + pr, [])["arms"]["PR"]["think"]
    assert think["rescued"] == 20 and think["rejected_items"] == {"web": 20} and think["proposer_ms_median"] == 40


def test_the_route_read():
    rr = [{"item": "plans", "T": "facts", "P": "plans"}, {"item": "plans", "T": "talk", "P": "plans"},
          {"item": "talk", "T": "talk", "P": "facts"}]
    got = route_read(rr)
    assert got["T"]["plans"]["right_share"] == 0.0 and got["P"]["plans"]["right_share"] == 1.0
    assert got["P"]["talk"]["sent_to"] == {"facts": 1}
