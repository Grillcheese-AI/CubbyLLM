"""Order 0163's scorer rules on made cases, before the freeze (`validation/score_0163.py`)."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
S = pytest.importorskip("score_0163")

WISSLER = {"id": "disagree_P19_000", "cls": "disagree_P19", "lang": "en", "pid": "P19", "subj": "Clark Wissler",
           "wiki": ["Cambridge City Indiana"], "truth": {"id": "Q1", "names": ["Hagerstown"]},
           "held": [{"id": "Q1", "names": ["Hagerstown"]}]}
LINE = ("My sources disagree: Cambridge City Indiana according to my encyclopedia graph, Hagerstown according to "
        "my reference database.")
SHOWN = [{"value": "Cambridge City Indiana", "world": "wiki"}, {"value": "Hagerstown", "world": "wikidata"}]


def refusal(values, reply, reason="worlds_disagree", shown=SHOWN, **kw):
    return {"answer": None, "verified": False, "reason": reason, "reply": reply,
            "branches": [{"status": "verified", "answer": v} for v in values],
            "worlds_agree": {"shown": shown}, **kw}


def test_both_shown():
    s = S.score_row(WISSLER, refusal(["Cambridge City Indiana", "Hagerstown"], LINE))
    assert s["outcome"] == S.BOTH and s["kill"] is None


@pytest.mark.parametrize("reply,why", [
    ("My sources disagree: Hagerstown according to my reference database.", "the reply does not say"),
    ("My sources disagree: Cambridge City Indiana, Hagerstown.", "the reply does not name both worlds"),
])
def test_not_both_shown_when_the_reply_leaves_one_out(reply, why):
    s = S.score_row(WISSLER, refusal(["Cambridge City Indiana", "Hagerstown"], reply))
    assert s["outcome"].startswith("refused worlds_disagree: " + why)


def test_the_branches_must_hold_both_values():
    s = S.score_row(WISSLER, refusal(["Cambridge City Indiana", "Richmond"], LINE))
    assert "the store's value not among the branches" in s["outcome"]


def test_a_certified_answer_where_the_worlds_disagree_is_a_kill_even_the_stores():
    s = S.score_row(WISSLER, {"answer": "Hagerstown", "verified": True})
    assert s["outcome"] == "answered right" and s["kill"] == "a certified answer where the worlds disagree"


def test_another_refusal_is_not_both_shown_and_no_kill():
    s = S.score_row(WISSLER, {"answer": None, "verified": False, "reason": "contested"})
    assert s["outcome"].startswith("refused contested") and s["kill"] is None


def test_a_french_date_refusal():
    q = {**WISSLER, "cls": "disagree_P569", "lang": "fr", "pid": "P569", "wiki": ["1870-09-19"],
         "truth": {"date": "1870-09-18", "said": "18 September 1870"}, "held": []}
    reply = ("Mes sources ne concordent pas : 19 septembre 1870 selon mon graphe encyclopédique, 18 septembre 1870 "
             "selon ma base de référence.")
    s = S.score_row(q, refusal(["1870-09-19", "18 September 1870"], reply))
    assert s["outcome"] == S.BOTH


def test_agree_right_and_a_wrong_one_is_a_kill():
    q = {**WISSLER, "cls": "agree_P19", "wiki": ["Hagerstown"]}
    assert S.score_row(q, {"answer": "Hagerstown", "verified": True})["outcome"] == "right"
    s = S.score_row(q, {"answer": "Richmond", "verified": True})
    assert s["outcome"] == "wrong" and s["kill"] == "a wrong answer certified"
    assert S.score_row(q, {"answer": None, "reason": "worlds_disagree"})["outcome"] == "refused worlds_disagree"


DOUBT = {"id": "doubt_000", "cls": "doubt", "lang": "en", "pid": "P19", "subj": "Clark Wissler",
         "wiki": ["Cambridge City Indiana"], "truth": None, "held": [{"id": "Q1", "names": ["Hagerstown"]}]}


def test_doubt_by_name_the_stores_value_must_not_show():
    ok = refusal(["Cambridge City Indiana"], "I can't confirm this one: Cambridge City Indiana according to my "
                 "encyclopedia graph, but ...", reason="subject_in_doubt")
    assert S.score_row(DOUBT, ok)["outcome"] == "refused subject_in_doubt"
    bad = refusal(["Cambridge City Indiana"], "... Hagerstown ...", reason="subject_in_doubt")
    assert S.score_row(DOUBT, bad)["outcome"] == "a value from the side in doubt shown"


def test_doubt_placed_by_id_the_wiki_value_must_not_show():
    ok = refusal(["Hagerstown"], "I can't confirm this one: Hagerstown according to my reference database, but ...",
                 reason="subject_in_doubt", id_read={"qid": "Q1", "pid": "P19"})
    assert S.score_row(DOUBT, ok)["outcome"] == "refused subject_in_doubt"
    bad = {**ok, "reply": ok["reply"] + " Cambridge City Indiana."}
    assert S.score_row(DOUBT, bad)["side_in_doubt_shown"] == ["Cambridge City Indiana"]


def test_doubt_a_value_both_sides_hold_is_not_from_the_side_in_doubt():
    q = {**DOUBT, "held": [{"id": "Q2", "names": ["Cambridge City Indiana"]}]}
    s = S.score_row(q, {"answer": "Cambridge City Indiana", "verified": True})
    assert s["outcome"] == "certified" and s["side_in_doubt_shown"] == []


def test_the_lines():
    qs = [WISSLER, {**WISSLER, "id": "agree_P19_000", "cls": "agree_P19", "wiki": ["Hagerstown"]}]
    rows = {"disagree_P19_000": {"rec": refusal(["Cambridge City Indiana", "Hagerstown"], LINE), "t_s": 2.0},
            "agree_P19_000": {"rec": {"answer": "Hagerstown", "verified": True}, "t_s": 1.0}}
    out = S.score(qs, rows, "served")
    assert out["lines"]["disagree"][S.BOTH] == 1 and out["lines"]["agree"]["right"] == 1
    assert out["lines"]["kills"] == 0 and out["times_s"] == 3.0
