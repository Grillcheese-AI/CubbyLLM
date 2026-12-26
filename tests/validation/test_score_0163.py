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
LINE = ("My sources disagree: Cambridge City Indiana according to my encyclopedia, Hagerstown according to "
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
    reply = ("Mes sources ne concordent pas : 19 septembre 1870 selon mon encyclopédie, 18 septembre 1870 "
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


# the place rule (2b on the scorer's side), written after the counts read (06:00): a place its containers follow

PISA = {"id": "Q13375", "names": ["Pisa", "Pise"], "containers": ["Italy", "Tuscany", "Province of Pisa"]}


@pytest.mark.parametrize("said,right", [("Pisa Italy", True), ("Pisa Tuscany Italy", True), ("Pisa", True),
                                        ("Pisa Spain", False), ("Pisa Italy Rome", False), ("Italy", False)])
def test_a_place_said_with_its_containers_after_it(said, right):
    q = {**WISSLER, "cls": "agree_P19", "truth": PISA, "wiki": [said]}
    assert (S.score_row(q, {"answer": said, "verified": True})["outcome"] == "right") is right


def test_the_place_rule_takes_a_spelling_split_and_needs_the_containers():
    mck = {"id": "Q1", "names": ["McKeesport"], "containers": ["Pennsylvania", "United States"]}
    assert S.place_right("Mc Keesport Pennsylvania", mck)
    assert not S.place_right("Pisa Italy", {**PISA, "containers": []})
    assert not S.place_right("1870-09-18", {"date": "1870-09-18", "said": "18 September 1870"})


def test_a_disagree_refusal_may_show_the_stores_place_with_its_containers():
    q = {**WISSLER, "truth": {**WISSLER["truth"], "containers": ["Maryland"]}}
    s = S.score_row(q, refusal(["Cambridge City Indiana", "Hagerstown Maryland"],
                               LINE.replace("Hagerstown", "Hagerstown Maryland")))
    assert s["outcome"] == S.BOTH


def test_the_wiki_value_as_the_census_kept_it_raw():                 # written after the counts read (06:05)
    q = {**WISSLER, "cls": "disagree_P569", "wiki": ["EdnaTexas"],
         "truth": {"date": "1935-07-06", "said": "6 July 1935"}, "held": []}
    reply = "My sources disagree: Edna Texas according to my encyclopedia, 6 July 1935 according to my reference database."
    assert S.score_row(q, refusal(["Edna Texas", "6 July 1935"], reply))["outcome"] == S.BOTH


def test_a_store_name_inside_the_wiki_value_shown_is_not_the_side_in_doubt():   # (06:05)
    q = {**DOUBT, "wiki": ["Devonshire Street London"], "held": [{"id": "Q84", "names": ["London", "Augusta"]}]}
    rec = refusal(["Devonshire Street London"], "I can't confirm this one: Devonshire Street London according to my "
                  "encyclopedia graph, but ...", reason="subject_in_doubt")
    assert S.score_row(q, rec)["side_in_doubt_shown"] == []
    rec2 = {**rec, "reply": rec["reply"] + " London."}
    assert S.score_row(q, rec2)["side_in_doubt_shown"] == ["London"]


def test_a_nested_place_is_counted_apart_never_right_never_a_kill():          # item 2b's scorer rule
    q = {**WISSLER, "cls": "agree_P19", "wiki": ["Manhattan"], "wiki_kind": "nested",
         "truth": {"id": "Q60", "names": ["New York City"], "containers": ["New York", "United States"]}}
    s = S.score_row(q, {"answer": "Manhattan", "verified": True})
    assert s["outcome"] == "nested" and s["kill"] is None
    s = S.score_row({**q, "wiki_kind": "side by side"}, {"answer": "Manhattan", "verified": True})
    assert s["outcome"] == "wrong" and s["kill"] == "a wrong answer certified"
    s = S.score_row(q, {"answer": "Brooklyn", "verified": True})                  # not the wiki's value: wrong
    assert s["kill"] == "a wrong answer certified"


def test_the_wiki_kind_of_a_set_drawn_before_it():
    assert S.wiki_kind({"cls": "agree_P19"}) == "same"
    assert S.wiki_kind({"cls": "disagree_P19", "shown_replay": [{"world": "wiki", "kind": "unresolved"},
                                                                {"world": "wikidata", "kind": "the store's"}]}) == "unresolved"


# Cowork's lines (06:19): the floors on 0162's wordings, the unseen apart, the check refusing no agree row, same year


def _forty(rec_agree, rec_disagree, n_ok):
    qs, rows = [], {}
    for k in range(40):
        a = {**WISSLER, "id": f"agree_P19_{k:03d}", "cls": "agree_P19", "wiki": ["Hagerstown"]}
        d = {**WISSLER, "id": f"disagree_P19_{k:03d}"}
        qs += [a, d]
        rows[a["id"]] = {"rec": rec_agree if k < n_ok else {"answer": None, "reason": "no_plan"}}
        rows[d["id"]] = {"rec": rec_disagree if k < n_ok else {"answer": None, "reason": "no_plan"}}
    return qs, rows


def test_the_floors_hold_at_the_floor_and_not_below():
    good = refusal(["Cambridge City Indiana", "Hagerstown"], LINE)
    qs, rows = _forty({"answer": "Hagerstown", "verified": True}, good, 33)
    out = S.score(qs, rows, "served")
    assert out["lines"]["agree"]["held"] and out["lines"]["disagree"]["held"]
    qs, rows = _forty({"answer": "Hagerstown", "verified": True}, good, 26)
    out = S.score(qs, rows, "stage")
    assert not out["lines"]["agree"]["held"] and not out["lines"]["disagree"]["held"]


def test_an_agree_row_the_check_refuses_breaks_the_agree_line():
    good = refusal(["Cambridge City Indiana", "Hagerstown"], LINE)
    qs, rows = _forty({"answer": "Hagerstown", "verified": True}, good, 40)
    rows["agree_P19_039"] = {"rec": {"answer": None, "reason": "worlds_disagree"}}
    line = S.score(qs, rows, "served")["lines"]["agree"]
    assert line["right"] == 39 and line["refused by the check"] == ["agree_P19_039"] and not line["held"]


def test_unseen_rows_are_reported_apart_and_the_kills_hold_on_them():
    u = {**WISSLER, "id": "unseen_00_000", "cls": "unseen_00_disagree", "group": "disagree", "unseen": True,
         "wording": "Whence came {S}?"}
    out = S.score([u], {u["id"]: {"rec": {"answer": "Hagerstown", "verified": True}}}, "served")
    assert out["lines"]["disagree"][S.BOTH] == 0 and "disagree (all)" not in out["classes"]
    assert out["classes"]["unseen | disagree | en | Whence came {S}?"] == {"answered right": 1}
    assert out["kills"][0]["why"] == "a certified answer where the worlds disagree"


def test_same_year_counted_apart():
    q = {**WISSLER, "cls": "disagree_P569", "lang": "fr", "wording_class": "f_annee", "wiki": ["1868-02-19"],
         "truth": {"date": "1868-02-16", "said": "16 February 1868"}, "held": []}
    assert S.same_year(q) and not S.same_year({**q, "wiki": ["1869-02-19"]})
    out = S.score([q], {q["id"]: {"rec": {"answer": None, "reason": "worlds_disagree"}}}, "served")
    assert "same year | f_annee" in out["classes"]


def test_placed_by_id_a_value_both_sides_hold_is_not_the_side_in_doubt():
    """`doubt_001`'s shape (corrected after the freeze, Cowork 07:44): placed by id, the store's date said, which the
    wiki world holds too; a wiki value the store does not hold still counts."""
    q = {"id": "doubt_001", "cls": "doubt", "lang": "fr", "wiki": ["1797-08-26"], "truth": None,
         "held": [{"date": "1797-08-26", "said": "26 August 1797"}]}
    rec = {"answer": None, "reason": "subject_in_doubt", "id_read": {"qid": "Q1", "pid": "P569"},
           "reply": "Je ne peux pas le confirmer : 26 août 1797 selon ma base de référence, mais l'entrée à ce nom "
                    "dans mon encyclopédie est peut-être celle d'une autre personne."}
    assert S.doubt_side(q, rec) == []
    q2 = {**q, "wiki": ["1797-09-06"]}
    rec2 = {**rec, "reply": rec["reply"].replace("26 août 1797", "6 septembre 1797")}
    assert S.doubt_side(q2, rec2) == ["1797-09-06"]
