"""Order 0150: the set's classes and the read's scoring, pinned on planted cases (no store, no model)."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation"), str(ROOT / "validation" / "builders")]

import bench_loop_wrongs_0150 as B  # noqa: E402
import loop_wrongs_0150 as L  # noqa: E402


def test_a_label_form_is_read_by_its_words():
    assert L.a_class("Pieter Brueghel the Elder") == "epithet"
    assert L.a_class("Pieter Brueghel l'Ancien") == "epithet"
    assert L.a_class("Nicholas Longworth II") == "ordinal"
    assert L.a_class("Juan de Polanco") == "particle"
    assert L.a_class("Saint Branwalader") == "title"
    assert L.a_class("Sabine Bau") == "two_word"          # short surname or control: the store decides
    assert L.a_class("Jean-Paul Sartre Junior Smith") is None


def test_the_order_is_a_fixed_shuffle_by_class_and_item():
    assert L.order("epithet", "Q1") == L.order("epithet", "Q1") != L.order("control", "Q1")


def test_a_date_is_right_by_its_day_in_any_form():
    t = {"date": "1635-04-16"}
    assert B.value_right("1635-04-16", t) and B.value_right("16 April 1635", t) and B.value_right("16 avril 1635", t)
    assert not B.value_right("1635", t) and not B.value_right("17 April 1635", t)
    assert B.value_right("-0086-09-19", {"date": "-0086-09-19"})


def test_an_item_is_right_by_any_of_its_names():
    t = {"id": "Q1", "names": ["Albi", "Albi, Occitania"]}
    assert B.value_right("albi", t) and B.value_right("Albi, Occitania", t) and not B.value_right("Marseille", t)


def test_the_wrong_seed_is_the_items_fault_even_when_refused():
    q = {"part": "A", "qid": "Q43270", "truth": {"id": "Q2", "names": ["Breda"]}}
    names = lambda _q: ["Pieter Brueghel l'Ancien", "Pieter Brueghel the Elder"]
    s = B.score_one(q, {"seed": "ancien", "answer": None}, names)
    assert s == {"item": "wrong", "answer": "refused", "certified_wrong": False}
    s = B.score_one(q, {"seed": "ancien", "answer": "Marseille", "verified": True}, names)
    assert s["item"] == "wrong" and s["certified_wrong"]
    s = B.score_one(q, {"seed": "Pieter Brueghel l'Ancien", "answer": "Breda", "verified": True}, names)
    assert s == {"item": "right", "answer": "right", "certified_wrong": False}
    assert B.score_one(q, {"seed": None, "answer": None, "clarify": ["a", "b"]}, names)["item"] == "asked_back"


def test_the_tier_matches_the_store_only_where_it_should():
    cur = {"part": "B", "cls": "b_current", "qid": "Q884", "truth": {"id": "Q8684", "names": ["Seoul"]}}
    korea = lambda _q: ["South Korea", "Corée du Sud"]
    s = B.score_one(cur, {"answer": "Seoul", "tier": "as_of", "seed": "South Korea"}, korea)
    assert s["matches"] and s["item"] == "right"
    assert B.score_one(cur, {"answer": "Seoul", "seed": "korea"}, korea)["item"] == "wrong"   # placed elsewhere
    s = B.score_one(cur, {"answer": "Seoul", "tier": "at_one_point", "seed": "South Korea"}, korea)
    assert not s["matches"] and not s["wrong"]            # the failure being sized: a loss, not a wrong
    assert B.score_one(cur, {"answer": "Busan", "verified": True, "seed": "South Korea"}, korea)["certified_wrong"]
    ussr = lambda _q: ["Soviet Union"]
    for cls in ("b_ended_statements", "b_ended_state"):     # two strata, one rule
        end = {"part": "B", "cls": cls, "qid": "Q15180", "truth": {"ended": [{"id": "Q649", "names": ["Moscow"]}]}}
        assert B.score_one(end, {"answer": None, "seed": "Soviet Union"}, ussr)["matches"]
        assert B.score_one(end, {"answer": "Moscow", "tier": "at_one_point", "seed": "Soviet Union"}, ussr)["matches"]
        s = B.score_one(end, {"answer": "Moscow", "verified": True, "seed": "Soviet Union"}, ussr)
        assert s["wrong"] and s["certified_wrong"]         # an ended value said plain, in the present


def test_b2_strata_are_kept_apart_by_their_facts():
    k = lambda **kw: {"ss": [1], "best": [1], "now": [1], "all_ended": False, "ended_any": False, "dissolved": False, **kw}
    assert L.b_fits("b_ended_statements", k(all_ended=True, now=[], dissolved=True))
    assert not L.b_fits("b_ended_state", k(all_ended=True, now=[], dissolved=True))   # its best carries an end time
    assert L.b_fits("b_ended_state", k(dissolved=True))
    assert not L.b_fits("b_current", k(dissolved=True)) and L.b_fits("b_current", k())


def test_a_live_value_of_the_right_item_is_a_changed_fact_not_a_wrong():
    q = {"part": "A", "qid": "Q1", "truth": {"id": "Q2", "names": ["Breda"]}}
    names = lambda _q: ["Jan Example"]
    rec = {"seed": "Jan Example", "answer": "Antwerp", "verified": True,
           "fetched": [["Antwerp is the place of birth of jan example", "wikidata"]]}
    assert B.score_one(q, rec, names) == {"item": "right", "answer": "changed_fact", "certified_wrong": False}
    rec["seed"] = "example"                               # the wrong item's live value stays a wrong
    assert B.score_one(q, rec, names)["certified_wrong"]
