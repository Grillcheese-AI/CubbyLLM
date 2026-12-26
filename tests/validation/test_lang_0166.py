"""Order 0166's readers on made cases (`validation/lang_0166.py`): a name does not move the question's language; the
reply's language is read on its frame, names, values and an ask-back's choices left out; a frame in two languages is
marked; a turn without the loop's reply is read as the board shows it."""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))
import lang_0166 as L  # noqa: E402

__wiring__ = "TEST"


def test_a_french_name_in_an_english_question_reads_english():
    q = "What birth date do you have for Rene Robert Cavelier Sieur De La Salle?"
    assert L.question_lang(q, ["Rene Robert Cavelier Sieur De La Salle"]) == "en"
    assert L.question_lang("Was Amiens the place of birth of Walter of Châtillon?", ["Walter of Châtillon", "Amiens"]) == "en"


def test_an_english_name_in_a_french_question_reads_french():
    assert L.question_lang("Où est né John Smith ?", ["John Smith"]) == "fr"
    assert L.question_lang("Quelle est la capitale de New Zealand ?", ["New Zealand"]) == "fr"


def test_a_word_of_the_name_stays_where_the_question_writes_it_lower_case():
    assert L.drop_names("Quelle est la date de naissance de De La Salle ?", ["De La Salle"]) == \
        "Quelle est la date de naissance de ?"


def test_the_replies_frames():
    fr = L.reply_lang("Je suis désolé, je n'ai pas encore cette information.", "refusal", [])
    en = L.reply_lang("My sources disagree: Arcahaie according to my encyclopedia.", "disagreement", ["Arcahaie"])
    assert (fr["lang"], en["lang"]) == ("fr", "en") and not fr["mixed"] and not en["mixed"]


def test_an_ask_back_is_read_before_its_choices():
    r = "Lequel voulez-vous dire : Amelia Earhart (instance: human; occupation: memoirist, journalist)"
    got = L.reply_lang(r, "ask-back", ["Amelia Earhart"])
    assert got["lang"] == "fr" and got["en"] == []
    assert L.reply_lang("Which one do you mean: Paris (capital of France)?", "ask-back", ["Paris"])["lang"] == "en"


def test_a_french_frame_with_an_english_label_is_mixed():
    r = "Pas tout à fait : Yardley était place of death de Marlyn Meltzer."
    got = L.reply_lang(r, "answer", ["Yardley", "Marlyn Meltzer"])
    assert got["lang"] == "fr" and got["mixed"] and got["en"] == ["place", "of", "death"]


def test_an_accented_name_left_in_the_frame_counts_once_and_only_a_french_accent():
    fr, en = L.sides("I do not know Zürich Genève Orléans")
    assert en == ["i", "do", "not"] and fr == ["genève", "orléans"]


def test_the_kinds():
    assert L.kind_of({"reason": "worlds_disagree", "answer": None}, "Mes sources ne concordent pas") == "disagreement"
    assert L.kind_of({"clarify": {"question": "Which one do you mean?"}}, "") == "ask-back"
    assert L.kind_of({}, "Lequel voulez-vous dire : A, B ?", "ambiguous_entity") == "ask-back"
    assert L.kind_of({"answer": "1643-11-22", "verified": True}, "") == "answer"
    assert L.kind_of({}, "No: the capital is Kingstown.", "functional_other_value") == "answer"
    assert L.kind_of({"kind": "chat", "reply": "Gerson Veii"}, "Gerson Veii") == "chat"
    assert L.kind_of({"answer": None, "reason": "no_plan"}, "") == "refusal"


def test_what_the_board_shows_without_the_loops_reply():
    assert L.board_said({"reply": "Lima.", "answer": "Lima"}) == ("Lima.", "the loop's reply")
    assert L.board_said({"answer": "Lima", "verified": True}) == ("Lima", "the bare value")
    cl = {"clarify": {"question": "Which one do you mean?", "choices": [{"label": "A", "detail": "a"}, {"label": "B"}]}}
    assert L.board_said(cl) == ("Which one do you mean? A (a) · B", "the ask-back's question")
    assert L.board_said({"answer": None, "verified": False}) == (L.BOARD_DONT_KNOW, "the board's own line")


def test_the_shown_values_are_named():
    rec = {"answer": None, "refused": {"answer": "Arcahaie", "verified_answers": ["Arcahaie", "Saint-Domingue"]},
           "branches": [{"answer": "Arcahaie"}], "worlds_agree": {"shown": [{"value": "Saint-Domingue"}]},
           "clarify": {"choices": [{"label": "X", "detail": "d"}]}}
    assert set(L.shown_names(rec)) == {"Arcahaie", "Saint-Domingue", "X", "d"}


def test_the_readers_path_is_counted_as_the_reader_takes_it():
    import count_names_0166 as N
    assert N.path_of("Where did Nélida Bilbao pass away?", []) == "no name"
    assert N.path_of("What birth date do you have for Rene Robert Cavelier Sieur De La Salle?",
                     ["rene robert cavelier sieur de la salle"]) == "rest"
    assert N.path_of("Et Châtillon ?", ["Châtillon"]) == "lone"
    assert N.path_of("Châtillon ?", ["Châtillon"]) == "whole"
