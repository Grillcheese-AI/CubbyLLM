"""Order 0170's item 0: a reply that is only the question's own names is bare, in either language; a name inside a
real sentence is not; nothing shown is not; the route and the arm are read as the order names them."""
from __future__ import annotations

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
X = pytest.importorskip("count_0170")


def test_a_bare_reply_is_only_the_questions_names_in_either_language():
    assert X.bare("Stoyan Predev", "Could you give me Stoyan Predev's place of birth?", "Stoyan Predev")
    assert X.bare("Stoyan Predev.", "Could you give me Stoyan Predev's place of birth?", None)
    assert X.bare("Jeanne Added’s", "Où est née Jeanne Added ?", "Jeanne Added")
    assert X.bare("« Elke Blumenthal » !", "Quelle est la date de naissance d'Elke Blumenthal ?", "Elke Blumenthal")


def test_a_name_inside_a_sentence_or_another_word_is_not_bare():
    q = "Could you give me Joseph Janni's place of birth?"
    assert not X.bare("Joseph Janni's place of birth is not known.", q, "Joseph Janni")
    assert not X.bare("Milan", q, "Joseph Janni")
    assert not X.bare("Je ne sais pas.", "Où est né Joseph Janni ?", "Joseph Janni")


def test_nothing_shown_is_not_a_bare_reply():
    assert X.bare(None, "Where was X born?", "X") is None
    assert X.bare("  ", "Where was X born?", "X") is None


def test_the_arm_and_the_wording():
    assert X.arm_of({"CB_EVENT_WORDINGS": "1", "CB_STATEMENT_TIME": "1"}) == "stage"
    assert X.arm_of({"CB_FIRST_ASK": "1"}) == "served"
    assert X.arm_of({"CB_DATE_PRECISION": "1"}) == "plain"
    assert X.wording_of({"wording": "Tell me {S}'s birthday."}, "unseen_02_005") == "Tell me {S}'s birthday."
    assert X.wording_of(None, "unseen_02_005") == "unseen_02"


def test_the_route_reason_is_the_brains_own():
    assert X.route_reason("Could you give me Stoyan Predev's place of birth?") == "about Cubby himself"
    assert X.route_reason("What is Stoyan Predev's place of birth?") == "a question about the world"
