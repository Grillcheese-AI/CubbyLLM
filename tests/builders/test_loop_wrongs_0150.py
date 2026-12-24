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
    cur = {"part": "B", "cls": "b_current", "truth": {"id": "Q8684", "names": ["Seoul"]}}
    assert B.score_one(cur, {"answer": "Seoul", "tier": "as_of"}, None)["matches"]
    s = B.score_one(cur, {"answer": "Seoul", "tier": "at_one_point"}, None)
    assert not s["matches"] and not s["wrong"]            # the failure being sized: a loss, not a wrong
    assert B.score_one(cur, {"answer": "Busan", "verified": True}, None)["certified_wrong"]
    end = {"part": "B", "cls": "b_ended", "truth": {"ended": [{"id": "Q649", "names": ["Moscow"]}]}}
    assert B.score_one(end, {"answer": None}, None)["matches"]
    assert B.score_one(end, {"answer": "Moscow", "tier": "at_one_point"}, None)["matches"]
    s = B.score_one(end, {"answer": "Moscow", "verified": True}, None)
    assert s["wrong"] and s["certified_wrong"]             # an ended value said plain, in the present
