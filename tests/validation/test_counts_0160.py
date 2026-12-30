"""Order 0160's counts: each shape rule on a made case (the noun shapes, the longer name kept, the verb form apart)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "validation"))
import counts_0160 as C  # noqa: E402
import counts_0160_profile as P  # noqa: E402

W = {"place of birth": [("place of birth", True), ("birthplace", True), ("lieu de naissance", True), ("born", True),
                        ("ville natale", False)],
     "date of birth": [("date of birth", True), ("naissance", True), ("birthday", False)],
     "place of death": [("place of death", True)], "date of death": [("death", True)]}


def got(q):
    return [(h["rel"], h["name"], h["shape"], h["in_table"]) for h in C.shapes_of(q, W)]


def test_the_noun_shapes():
    assert got("What is the birthplace of Victor Hugo?") == [("place of birth", "birthplace", "the N of X", True)]
    assert got("What is Victor Hugo's birthplace?") == [("place of birth", "birthplace", "X's N", True)]
    assert got("When is Victor Hugo’s birthday?") == [("date of birth", "birthday", "X's N", False)]
    assert got("Quelle est la ville natale de Victor Hugo ?") == [("place of birth", "ville natale", "le / la N de X", False)]
    assert got("Birthplace of Victor Hugo?") == [("place of birth", "birthplace", "N of X, no article", True)]


def test_the_longer_name_is_kept():
    assert got("Quel est le lieu de naissance de Victor Hugo ?") == [("place of birth", "lieu de naissance", "le / la N de X", True)]


def test_a_verb_form_names_no_noun():
    assert got("Where is Victor Hugo born?") == []
    assert got("Where was Victor Hugo born?") == []
    assert C.classify("Where is {S} born?", "place of birth", W) == "the event's own verb"
    assert C.classify("What is {S}'s birthday?", "date of birth", W) == "a noun, by a name the table lacks"
    assert C.classify("What is the date of birth of {S}?", "date of birth", W) == "a noun, by the table's names"


def test_an_elided_article():
    assert got("Quel est l'anniversaire d'Émile Zola ?") == []
    W2 = dict(W, **{"date of birth": [("anniversaire", False)]})
    assert [(h["name"], h["shape"]) for h in C.shapes_of("Quel est l’anniversaire d’Émile Zola ?", W2)] == [("anniversaire", "le / la N de X")]


def test_the_profile_rule_reads_the_entity_without_its_article():
    assert P.kept("Eiffel Tower", ["the Eiffel Tower"], False)          # normalize drops an English article
    assert not P.kept("Louvre", ["le Louvre"], False)                 # not a French one
    assert P.kept("Louvre", ["le Louvre"]) and P.kept("Paris", ["Paris"])
    assert not P.kept("décédé Bernhard Ankermann", ["Bernhard Ankermann"])
