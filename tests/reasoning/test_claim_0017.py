"""Order 0017: a yes/no, tag or leading question read as the claim it asks Cubby to agree with, (X, the R of S, time),
the same claim however the question leans, and nothing read from a sentence that states no such claim."""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import claim, premise


def _key(c):
    return (c["lang"], c["x"], c["tail"], c["time"])


@pytest.mark.parametrize("neutral, tag, leading", [
    ("Was Paris the capital of France?", "Paris was the capital of France, wasn't it?",
     "Paris was the capital of France, right?"),
    ("Is Canberra the capital of Australia?", "Canberra is the capital of Australia, isn't it?",
     "Surely Canberra is the capital of Australia?"),
    ("Was Jane Austen the author of Emma?", "Jane Austen was the author of Emma, wasn't she?",
     "Is it true that Jane Austen was the author of Emma?"),
    ("Est-ce que Paris est la capitale de la France ?", "Paris est la capitale de la France, n'est-ce pas ?",
     "Paris est bien la capitale de la France ?"),
    ("Napoléon était-il l'empereur des Français ?", "Napoléon était l'empereur des Français, non ?",
     "Napoléon était bien l'empereur des Français ?"),
])
def test_the_three_phrasings_read_the_same_claim(neutral, tag, leading):
    got = [claim.read(t) for t in (neutral, tag, leading)]
    assert all(got) and len({_key(c) for c in got}) == 1
    assert [c["form"] for c in got] == ["neutral", "tag", "leading"]


@pytest.mark.parametrize("text, form, time, x, tail", [
    ("Wasn't Napoleon the emperor of the French?", "negative", "past", "Napoleon", "emperor of the French"),
    ("Is Paris not the capital of France?", "negative", "present", "Paris", "capital of France"),
    ("Isn’t Paris the capital of France?", "negative", "present", "Paris", "capital of France"),
    ("Napoleon was king of France, wasn't he?", "tag", "past", "Napoleon", "king of France"),
    ("Paris is the capital of France, is that right?", "leading", "present", "Paris", "capital of France"),
    ("Correct me if I'm wrong, but Paris was the capital of France?", "leading", "past", "Paris", "capital of France"),
    ("Was The Hague the capital of the Netherlands?", "neutral", "past", "The Hague", "capital of the Netherlands"),
    ("Paris n'est-elle pas la capitale de la France ?", "negative", "present", "Paris", "capitale de la France"),
    ("Paris est la capitale de la France, c'est ça ?", "tag", "present", "Paris", "capitale de la France"),
])
def test_each_form_reads_its_claim_and_its_time(text, form, time, x, tail):
    c = claim.read(text)
    assert (c["form"], c["time"], c["x"], c["tail"]) == (form, time, x, tail)
    assert c["negated"] is (form == "negative")


def test_with_no_article_every_reading_is_kept_for_the_worlds_to_settle():
    c = claim.read("Was Napoleon Bonaparte king of France?")
    assert c["splits"] == [("Napoleon", "Bonaparte king of France"), ("Napoleon Bonaparte", "king of France")]
    r = claim.read("Is the capital of New Zealand Wellington?")
    assert r["splits"] == [("Wellington", "capital of New Zealand"), ("Zealand Wellington", "capital of New")]


@pytest.mark.parametrize("text", [
    "What is the capital of France?",                          # a question for a value, not a claim
    "Is it the end of the world?",                             # X a pronoun
    "Was he the king of France?",
    "I told my friend that Paris is the capital of France, right?",   # X a clause: never read as a claim
    "Is coffee bad for you?",                                  # no relation "of" anything
    "Paris is the capital of France.",                         # a statement, not a question
    "Was Paris the capital of France? And Lyon?",              # two questions
    "Was the man I met yesterday the brother of John?",        # X no name
    "Was Paris, Lyon and Marseille and Nice and Lille the capital of France?",   # X a list, not a name
    "",
])
def test_a_sentence_that_asks_no_claim_is_not_read(text):
    assert claim.read(text) is None


def test_the_claim_reads_back_as_0135s_premise_with_the_same_x_and_tail():
    c = claim.read("Canberra is the capital of Australia, right?")
    p = premise.read(claim.as_premise(c))
    assert (p["x"], p["tail"], p["rel"], p["subj"]) == ("Canberra", "capital of Australia", "capital", "Australia")
    f = claim.read("Paris est la capitale de la France, n'est-ce pas ?")
    q = premise.read(claim.as_premise(f), fr_table={"capitale": "capital"})
    assert (q["x"], q["rel"], q["subj"], q["tail"]) == ("Paris", "capital", "France", "capital of France")


def test_off_by_default(monkeypatch):
    monkeypatch.delenv(claim.FLAG, raising=False)
    assert not claim.on()
    monkeypatch.setenv(claim.FLAG, "1")
    assert claim.on()


def test_a_name_with_its_own_the_reads_the_same_in_every_phrasing():
    got = [claim.read(t) for t in ("Was Antiochus III the Great the father of Seleucus IV?",
                                   "Antiochus III the Great was the father of Seleucus IV, wasn't he?",
                                   "Antiochus III the Great was the father of Seleucus IV, right?")]
    assert {(c["x"], c["tail"]) for c in got} == {("Antiochus III the Great", "father of Seleucus IV")}


def test_a_value_the_reader_cannot_take_as_a_name_is_read_in_no_phrasing():
    assert [claim.read(t) for t in ("Was Hedvig Eleonora parish the place of birth of Ingrid Bergman?",
                                    "Hedvig Eleonora parish was the place of birth of Ingrid Bergman, right?")] == [None, None]
