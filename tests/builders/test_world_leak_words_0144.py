"""Order 0144, item 5 (Cowork, 2026-12-26 04:13): a candidate counts only if the work states the relation near its
names, within the 1,000-character window, by a word that fits the relation. Made cases, written before the rule was
applied to any work."""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import world_leak_words_0144 as R  # noqa: E402


def test_a_stated_pair_is_kept():
    text = "A chief stood nigh, who from Abydos came, Old Priam's son, Democoon was his name."
    assert R.stated(text, ["Priam"], ["Democoon"], 40)


def test_names_side_by_side_without_the_relation_are_dropped():
    text = "SCENE II. A Camp near Forres. Enter King Duncan, Malcolm, Donalbain, Lennox, with Attendants."
    assert not R.stated(text, ["Donalbain"], ["King Duncan", "Duncan"], 22)


def test_a_word_of_another_pair_in_the_window_is_kept():
    text = "Priam came with his son Hector, and Paris stood by the gate."         # Code A's call, 04:20: kept
    assert R.stated(text, ["Priam"], ["Paris"], 40)


def test_a_word_of_another_relation_is_no_statement():
    text = "Mr. King was there, and his brother, and Mrs. King."
    assert not R.stated(text, ["Mr. King"], ["Mrs. King"], 26)
    assert R.stated("Mr. King came in with his wife, Mrs. King.", ["Mr. King"], ["Mrs. King"], 26)


def test_french_words_count_and_case_is_ignored():
    assert R.stated("Fantine était la mère de Cosette.", ["Cosette"], ["Fantine"], 25)
    assert R.stated("Sa Sœur, Jeanne, arriva avec Paul.", ["Paul"], ["Jeanne"], 3373)


def test_the_word_must_be_near_a_name_and_the_names_within_the_window():
    filler = " ".join(["the"] * 60)                                          # 239 characters between
    text = f"Ann came. {filler} her son {filler} Bob left."                  # "son" far from both names
    assert not R.stated(text, ["Ann"], ["Bob"], 40)
    far = " ".join(["the"] * 300)
    assert not R.stated(f"Ann and her son {far} Bob.", ["Ann"], ["Bob"], 40)           # over 1,000 apart
    assert R.stated(f"Ann and her son {far} Bob.", ["Ann"], ["Bob"], 40, window=2000)


def test_a_residence_and_a_birthplace_need_their_own_words():
    assert R.stated("Sir William had removed with his family to a house, Lucas Lodge", ["Sir William"], ["Lucas Lodge"],
                    551)
    assert not R.stated("Sir William spoke of Lucas Lodge at dinner.", ["Sir William"], ["Lucas Lodge"], 551)
    assert R.stated("Molly was born at Gibraltar.", ["Molly"], ["Gibraltar"], 19)
    assert not R.stated("Molly was born at Gibraltar.", ["Molly"], ["Gibraltar"], 551)
