"""Order 0173 item 0: the count's classes. A fact question is one the ask path's forms or 0170's test read with a
subject other than the speaker or Cubby; a name holding "I" or "Vos" is still a subject."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation"))
C = pytest.importorskip("count_0173")
from cubbyllm.reasoning import fact_route  # noqa: E402


@pytest.fixture(autouse=True)
def _props(monkeypatch):
    """The property table is data, not code: the labels the made cases ask (as in test_fact_route_0170.py)."""
    monkeypatch.setattr(fact_route, "_PROPS", {"place of birth", "date of birth", "lieu de naissance"})
    C.place.cache_clear()
    yield
    C.place.cache_clear()


@pytest.mark.parametrize("text, cls, about", [
    ("When was Marie Curie born?", "a fact question", None),
    ("Could you give me Marie Curie's place of birth?", "a fact question", None),
    ("Pourrais-tu me donner le lieu de naissance de Marie Curie ?", "a fact question", None),
    ("What was the date of birth of Murad I?", "a fact question", None),
    ("What was the date of birth of Lidewij de Vos?", "a fact question", None),
    ("What is my name?", "not a fact question", "the person or Cubby"),
    ("I ran my first five kilometres today.", "not a fact question", "the person or Cubby"),
    ("Bonne nuit", "not a fact question", "the rest"),
    ("See you!", "not a fact question", "the rest"),
    ("Tell me about Paris", "not a fact question", "a capitalised name the forms don't read"),
])
def test_a_turn_is_placed_by_its_subject_and_property(text, cls, about):
    got = C.place(text)
    assert got["class"] == cls and got.get("about") == about


def test_a_small_talk_verdict_on_a_turn_sent_to_ask_is_the_retrieval_rule():
    assert C.why_again("Bonne nuit", {}) == "retrieval (by elimination)"
    assert C.why_again("When was Marie Curie born?", {}) == "a question about the world"


def test_the_turns_language_is_the_sets_when_its_id_says_it():
    assert C.lang_of("talk_hi_fr_009", "Bonne nuit") == ("fr", "the set's")
    assert C.lang_of("two-session turn 4", "Bonne nuit") == ("en", "as read")    # what the code reads it as
