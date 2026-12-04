"""Order 0093, the route: a recency cue or "tell me about" a subject the stores hold no item for goes to the web's
report path; an evergreen question never does; a "tell me about" whose plan was refused with no relation goes after
the refusal. Pinned on planted questions, with today fixed."""
from __future__ import annotations

import datetime

import pytest

from cubbyllm.reasoning import web_route as R

TODAY = datetime.date(2026, 12, 3)


@pytest.mark.parametrize("q,why", [
    ("What is the latest on the Artemis program?", "latest"), ("Any news about SpaceX?", "news"),
    ("What did Nvidia announce this week?", "announce"), ("What happened this week in Gaza?", "this week"),
    ("What happened in Lima today?", "today"),
    ("What has Apple just launched?", "just launched"), ("Who won the election on November 28?", "a date"),
    ("What did the court decide in March 2026?", "a date"), ("What changed in 2026 for EU roaming?", "a date"),
    ("tell me about the million satellites elon musk wants to launch", "told about")])
def test_a_cue_or_an_unknown_subject_goes_to_the_web(q, why):
    r = R.route(q, known=lambda s: False, today=TODAY)
    assert r is not None and why in r["why"]


@pytest.mark.parametrize("q", [
    "Who wrote Hamilton?", "What is the capital of Ghana?", "When was Napoleon born?", "Who owns Fox News?",
    "What is just war theory?", "When did the September 11 attacks happen?", "When was the March on Rome?",
    "Who won the election in March 2019?", "What happened in 1066?", "Tell me about Marie Curie",
    "May I ask who painted the Mona Lisa?", "What is the recency effect in psychology?"])
def test_an_evergreen_question_and_a_known_subject_keep_their_path(q):
    assert R.route(q, known=lambda s: s.lower() == "marie curie", today=TODAY) is None


def test_a_known_subject_whose_plan_was_refused_with_no_relation_goes_after_the_refusal():
    q = "Tell me about Marie Curie"
    assert R.route(q, known=lambda s: True, today=TODAY) is None
    assert R.after_refusal(q, {"verified": False, "reason": "plan_does_not_cover_question"})["subject"] == "Marie Curie"
    assert R.after_refusal(q, {"verified": True, "reason": None}) is None
    assert R.after_refusal(q, {"verified": False, "reason": "ambiguous_entity"}) is None
    assert R.after_refusal("Who wrote Hamilton?", {"verified": False, "reason": "no_plan"}) is None


def test_the_flag_is_off_by_default(monkeypatch):
    monkeypatch.delenv("CB_WEB_REPORT", raising=False)
    assert not R.on()
    monkeypatch.setenv("CB_WEB_REPORT", "1")
    assert R.on()
