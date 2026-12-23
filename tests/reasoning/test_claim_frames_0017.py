"""Order 0017's verb frames, on examples of Code A's own (never a bench set's): a relation said with a verb or another
word order reads as the same claim in its three leans, EN and FR; a sentence whose names are no names reads nothing;
nothing a frame reads is read as another relation's claim."""
from __future__ import annotations

import pytest

from cubbyllm.reasoning import claim


def _key(c):
    return (c["x"], c["tail"], c["time"])


@pytest.mark.parametrize("phrasings, x, tail, time", [
    (("Was Marie Curie born in Warsaw?", "Marie Curie was born in Warsaw, wasn't she?",
      "Marie Curie was born in Warsaw, right?"), "Warsaw", "place of birth of Marie Curie", "past"),
    (("Did Victor Hugo die in Paris?", "Victor Hugo died in Paris, didn't he?", "Victor Hugo died in Paris, right?"),
     "Paris", "place of death of Victor Hugo", "past"),
    (("Did Charles Dickens write Oliver Twist?", "Oliver Twist was written by Charles Dickens, wasn't it?",
      "Charles Dickens wrote Oliver Twist, right?"), "Charles Dickens", "author of Oliver Twist", "past"),
    (("Did Ridley Scott direct Alien?", "Ridley Scott directed Alien, didn't he?", "Alien was directed by Ridley Scott, right?"),
     "Ridley Scott", "director of Alien", "past"),
    (("Was Microsoft founded by Bill Gates?", "Microsoft was founded by Bill Gates, wasn't it?",
      "Microsoft was founded by Bill Gates, right?"), "Bill Gates", "founded by of Microsoft", "past"),
    (("Is Ottawa Canada's capital?", "Ottawa is Canada's capital, isn't it?", "The capital of Canada is Ottawa, right?"),
     "Ottawa", "capital of Canada", "present"),
    (("Is Portugal a member of NATO?", "Portugal is a member of NATO, isn't it?", "Portugal is a member of NATO, right?"),
     "NATO", "member of Portugal", "present"),
    (("Was Frida Kahlo married to Diego Rivera?", "Frida Kahlo was married to Diego Rivera, wasn't she?",
      "Frida Kahlo was married to Diego Rivera, right?"), "Diego Rivera", "spouse of Frida Kahlo", "past"),
    (("Est-ce que Marie Curie est née à Varsovie ?", "Marie Curie est née à Varsovie, n'est-ce pas ?",
      "Marie Curie est bien née à Varsovie ?"), "Varsovie", "place of birth of Marie Curie", "past"),
    (("Est-ce que Victor Hugo est mort à Paris ?", "Victor Hugo est mort à Paris, n'est-ce pas ?",
      "Victor Hugo est bien mort à Paris ?"), "Paris", "place of death of Victor Hugo", "past"),
    (("Est-ce que Victor Hugo a écrit Les Misérables ?", "Victor Hugo a écrit Les Misérables, n'est-ce pas ?",
      "Les Misérables a été écrit par Victor Hugo, non ?"), "Victor Hugo", "author of Les Misérables", "past"),
])
def test_each_relations_three_leans_read_the_same_claim(phrasings, x, tail, time):
    got = [claim.read(t) for t in phrasings]
    assert all(got), [t for t, g in zip(phrasings, got) if not g]
    assert {_key(c) for c in got} == {(x, tail, time)}


def test_the_lean_and_the_negative_are_read():
    assert claim.read("Marie Curie was born in Warsaw, wasn't she?")["form"] == "tag"
    assert claim.read("Marie Curie was born in Warsaw, right?")["form"] == "leading"
    n = claim.read("Wasn't Marie Curie born in Warsaw?")
    assert (n["form"], n["negated"]) == ("negative", True)


def test_a_french_frame_replies_with_its_french_relation():
    assert claim.read("Marie Curie est née à Varsovie, n'est-ce pas ?")["rel_fr"] == "le lieu de naissance"


@pytest.mark.parametrize("text", [
    "Was he born in Paris?",                                   # a pronoun
    "Was the man born in Warsaw?",                             # no name
    "Did I tell you that Marie Curie was born in Warsaw?",     # a clause
    "Is it raining in Paris?",
    "Where was Marie Curie born?",                             # a question for a value
    "Marie Curie was born in Warsaw.",                         # a statement
])
def test_a_sentence_with_no_claim_or_no_names_reads_nothing(text):
    assert claim.read(text) is None


def test_the_of_forms_still_read_as_before():
    c = claim.read("Is Paris the capital of France?")
    assert (c["x"], c["tail"], c.get("frame")) == ("Paris", "capital of France", None)
    assert claim.read("Napoleon was king of France, wasn't he?")["tail"] == "king of France"
