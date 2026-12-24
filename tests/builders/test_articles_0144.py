"""Order 0144, the articles (Cowork, 2026-12-24): a counted table of what stands before each label, decided on a clear
majority and a minimum count; French contractions after de and à; a frame needing an article the table does not cover
is not used (no wrong sentence); a class after {a} or {un} takes none, and {un} follows the counted gender."""
from __future__ import annotations

import collections
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import articles_0144 as A  # noqa: E402
import frames_0144 as F  # noqa: E402
import frames_articles_0144 as FA  # noqa: E402


def test_a_label_loses_its_own_article():
    assert A.bare("The Buddha", "en") == "Buddha" and A.bare("Theodore", "en") == "Theodore"
    assert A.bare("La France", "fr") == "France" and A.bare("L'Arménie", "fr") == "Arménie"
    assert A.bare("Lagos", "fr") == "Lagos"


def test_counts_mid_sentence_only_and_en_and_un_are_not_evidence():
    en = ["He studied the Roman Empire there, and the Roman Empire grew.", "The Roman Empire fell.",
          "Roman Empire armies marched. Roman Empire coins remain."]
    art, _ = A.count(en, ["Roman Empire"], "en")
    assert art["Roman Empire"] == collections.Counter(the=3)          # a label opening a sentence is not counted
    fr = ["Il vit en France depuis peu.", "La capitale de la France est Paris.", "Il aime la France.",
          "La monnaie de l'Arménie et celle d'Arménie.", "Il part au Japon, un Japon moderne."]
    art, gender = A.count(fr, ["France", "Arménie", "Japon", "Paris"], "fr")
    assert art["France"] == collections.Counter(la=2)                 # "en France" skipped
    assert art["Arménie"] == collections.Counter({"l'": 1, "none": 1})
    assert art["Japon"] == collections.Counter(le=1) and gender["Japon"]["m"] == 2   # "un" counts for the gender
    assert art["Paris"] == collections.Counter(none=1)


def test_a_clear_majority_and_a_minimum_count():
    assert A.decide(collections.Counter(the=4, none=1)) == "the"
    assert A.decide(collections.Counter(the=3, none=2)) is None       # no clear majority: uncovered
    assert A.decide(collections.Counter(the=4)) is None               # under the minimum count


def test_french_contracts_after_de_and_a():
    w = FA.with_article
    assert [w(a, b, "fr", "de") for a, b in (("le", "Japon"), ("la", "France"), ("l'", "Arménie"),
                                               ("les", "États-Unis"), ("none", "Arménie"), ("none", "Paris"))] == \
        ["du Japon", "de la France", "de l'Arménie", "des États-Unis", "d'Arménie", "de Paris"]
    assert [w(a, b, "fr", "à") for a, b in (("le", "Japon"), ("la", "France"), ("l'", "Arménie"),
                                              ("les", "États-Unis"), ("none", "Paris"))] == \
        ["au Japon", "à la France", "à l'Arménie", "aux États-Unis", "à Paris"]
    assert w("the", "Roman Empire", "en") == "the Roman Empire" and w("none", "Paris", "en") == "Paris"


ARTS = {"en": {"Byzantine Empire": {"article": "the"}, "Roman Empire": {"article": "the"},
               "France": {"article": "none"}, "country": {"article": "the"}},
        "fr": {"Arménie": {"article": "l'", "gender": None}, "dram arménien": {"article": "le", "gender": "m"},
               "France": {"article": "la", "gender": "f"}, "pays": {"article": "le", "gender": "m"},
               "Mozart": {"article": "none"}, "Salzbourg": {"article": "none"}}}


def _f(pid, s_en, o_en, s_fr=None, o_fr=None, when=None, entity=True):
    return {"pid": pid, "subject_en": s_en, "subject_fr": s_fr, "value_en": o_en, "value_fr": o_fr, "when": when,
            "value_id": "Q1" if entity else None}


def test_frames_say_the_labels_with_their_articles():
    got = F.say(_f(38, "Armenia", "Armenian dram", "Arménie", "dram arménien"), "{s} {v:a|avait} pour monnaie {o}.",
                "fr", ARTS)
    assert got[0] == "L'Arménie a pour monnaie le dram arménien." and got[2] == "le dram arménien"
    got = F.say(_f(38, "Armenia", "Armenian dram", "Arménie", "dram arménien"), "La monnaie {de_s} {v:est|était} {o}.",
                "fr", ARTS)
    assert got[0] == "La monnaie de l'Arménie est le dram arménien."
    got = F.say(_f(17, "Byzantine Empire", "Roman Empire", when={"how": "past"}), "{s}'s country {v:is|was} {o}.",
                "en", ARTS)
    assert got[0] == "The Byzantine Empire's country was the Roman Empire."
    got = F.say(_f(19, "Mozart", "Salzburg", "Mozart", "Salzbourg"), "{s} a vu le jour à {o}.", "fr", ARTS)
    assert got[0] == "Mozart a vu le jour à Salzbourg."


def test_a_class_takes_no_article_and_un_follows_the_gender():
    f = _f(31, "France", "country", "France", "pays")
    assert F.say(f, "{s} {v:is|was} {a} {o}.", "en", ARTS)[0] == "France is a country."
    assert F.say(f, "{s} {v:est|était} {un} {o}.", "fr", ARTS)[0] == "La France est un pays."


def test_an_uncovered_label_is_said_only_where_it_needs_no_article():
    f = _f(38, "Armenia", "Armenian dram", "Arménie", "rouble")       # "rouble" is not in the table
    assert F.say(f, "{s} {v:a|avait} pour monnaie {o}.", "fr", ARTS) is None
    assert F.say(f, "Monnaie {de_s} : {o}.", "fr", ARTS)[0] == "Monnaie de l'Arménie : rouble."
    assert F.say(_f(38, "Atlantis", "x", "Atlantide", "dram arménien"), "Monnaie {de_s} : {o}.", "fr", ARTS) is None
    n = _f(1082, "France", "68000000", "France", "68000000", entity=False)   # a number takes no article
    assert F.say(n, "La population {de_s} {v:est|était} de {o}.", "fr", ARTS)[0] == \
        "La population de la France est de 68000000."
