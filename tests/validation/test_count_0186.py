"""Order 0186, item 0: the count's three readings, pinned on the names 0181's read cut (`validation/count_0186.py`)."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
import count_0186 as C  # noqa: E402

CUTS = [("ad", "Jamal ad-Din Huhu", "hyphen"), ("stephen chase", "H. Stephen Chase", "initial"),
        ("daly", "John W. Daly", "initial"), ("spiller", "Bill W. Spiller", "initial"),
        ("hannan", "Edward J. Hannan", "initial"), ("baronet", "Sir Walter Riddell, 12th Baronet", "comma"),
        ("macerola", "François N. Macerola", "initial"), ("b", "K. B. Tilak", "initials")]


def test_the_fold_drops_case_accents_and_punctuation():
    assert C.fold("François N. Macerola") == "francois n macerola"
    assert C.fold("  Sir Walter Riddell, 12th Baronet ") == "sir walter riddell 12th baronet"
    assert C.fold("Jamal ad-Din Huhu") == "jamal ad din huhu"
    assert C.fold(None) == ""


def test_each_of_0181s_eight_is_a_cut_and_its_kind_is_read():
    for seed, subj, kind in CUTS:
        assert C.seed_class(seed, subj) == "cut", (seed, subj)
        assert C.kind_of(subj) == kind, subj


def test_whole_longer_other_and_none():
    assert C.seed_class("Léon Krier", "Léon Krier") == "whole"
    assert C.seed_class("leon krier", "Léon Krier") == "whole"
    assert C.seed_class("Marie Curie's", "Marie Curie") == "longer"
    assert C.seed_class("Pierre Curie", "Marie Curie") == "other"
    assert C.seed_class(None, "Marie Curie") == "no_seed"
    assert C.kind_of("Marie Curie") == "plain2" and C.kind_of("Ludwig van Beethoven") == "other"


def test_which_item_a_value_was_fetched_for():
    q = {"qid": "Q1", "subj": "Bill W. Spiller", "namesakes": 1}
    assert C.fetched_for({"id_read": {"qid": "Q2"}}, q) == ("another", "id_read.qid")
    assert C.fetched_for({"id_read": {"qid": "Q1"}}, q) == ("same", "id_read.qid")
    about, told = C.fetched_for({"plan": ["date of death"], "fetched": [["2013-02-16 is the date of death of spiller", "wikidata"]]}, q)
    assert about == "can't tell" and "another name" in told
    assert C.fetched_for({"plan": ["date of death"],
                          "fetched": [["2004-09-23 is the date of death of Bill W. Spiller", "wikidata"]]}, q)[0] == "same"
    assert C.fetched_for({}, q)[0] == "can't tell"


def test_a_frozen_outcome_wins_over_the_match():
    q = {"held": [{"date": "2004-09-23", "said": "23 September 2004"}]}
    assert C.not_store({"outcome": "changed", "at": ["changed"]}, "2004-09-23", q)[:2] == (True, "frozen score")
    assert C.not_store(None, "2013-02-16", q) == (True, "matched to the set", None)
    assert C.not_store(None, "2004-09-23", q) == (False, "matched to the set", None)
    assert C.not_store(None, "x", {})[0] is None
