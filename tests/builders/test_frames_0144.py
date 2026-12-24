"""Order 0144, the frames: 6 per property per language for every approved property, the value last, the last two
held out of training; a dated fact said with its date first and in its tense; French dates in French."""
from __future__ import annotations

import re
import sys
import pathlib

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "validation" / "builders"))
import core_facts_0144 as C  # noqa: E402
import frames_0144 as F  # noqa: E402

PIDS = sorted({p for v in C.PROPS.values() for p in v})


def test_every_approved_property_has_six_frames_a_language_the_value_last():
    assert sorted(F.frames()) == PIDS
    for pid in PIDS:
        for lang in ("en", "fr"):
            fs = F.frames()[pid][lang]
            assert len(fs) == F.N and len(set(fs)) == F.N, (pid, lang)
            for t in fs:
                assert t.count("{o}") == 1 and re.search(r"\{o\}[.!?]$", t), (pid, lang, t)
                assert "{s}" in t or "{de_s}" in t, (pid, lang, t)
                assert not set(re.findall(r"\{(\w+)", t)) - {"s", "o", "de_s", "a", "un", "v"}, (pid, lang, t)


def test_the_held_out_frames_never_reach_training():
    for pid in PIDS:
        for lang in ("en", "fr"):
            assert not set(F.train(pid, lang)) & set(F.held(pid, lang))
            assert len(F.held(pid, lang)) == F.HELD
            with pytest.raises(ValueError):
                F.frame(pid, lang, F.N - 1, side="train")
            F.frame(pid, lang, F.N - 1, side="test")


def _fact(pid, en, fr=None, when=None, s="France", s_fr="France"):
    return {"pid": pid, "subject_en": s, "subject_fr": s_fr, "value_en": en, "value_fr": fr or en, "when": when}


def test_the_prompt_is_the_sentence_up_to_the_value():
    sent, prompt, o = F.say(_fact(36, "Paris"), F.frames()[36]["en"][0], "en")
    assert sent == "The capital of France is Paris." and prompt == "The capital of France is" and o == "Paris"


def test_a_dated_fact_opens_with_its_date_in_its_tense():
    w = {"how": "in", "date": "31 December 2023"}
    assert F.say(_fact(1082, "68373433", when=w), F.frames()[1082]["en"][0], "en")[0] == \
        "On 31 December 2023, the population of France was 68373433."
    w = {"how": "until", "date": "1792"}
    sent = F.say(_fact(17, "Kingdom of France", "royaume de France", w, "Paris", "Paris"), F.frames()[17]["fr"][0], "fr")[0]
    assert sent == "Jusqu'en 1792, le pays de Paris était royaume de France."
    w = {"how": "since", "date": "9 May 2016"}
    assert F.say(_fact(6, "Sadiq Khan", when=w, s="London"), F.frames()[6]["en"][0], "en")[0] == \
        "From 9 May 2016 onward, the head of government of London is Sadiq Khan."
    assert F.say(_fact(6, "Sadiq Khan", when=w, s="London", s_fr="Londres"), F.frames()[6]["fr"][0], "fr")[0] == \
        "Depuis le 9 mai 2016, le chef de l'exécutif de Londres est Sadiq Khan."


def test_french_dates_and_a_year_alone():
    assert F.fr_date("1 January 2025") == "1er janvier 2025" and F.fr_date("500 BC") == "500 av. J.-C."
    s = F.say(_fact(569, "1922", s="Kingsley Amis", s_fr="Kingsley Amis"), F.frames()[569]["fr"][0], "fr")[0]
    assert s == "La date de naissance de Kingsley Amis est 1922."
    s = F.say(_fact(569, "14 March 1879", s="Albert Einstein", s_fr="Albert Einstein"), F.frames()[569]["fr"][0], "fr")[0]
    assert s == "La date de naissance d'Albert Einstein est le 14 mars 1879."
    assert F.say(_fact(569, "1922", s="Kingsley Amis"), F.frames()[569]["en"][0], "en")[0] == "Kingsley Amis was born in 1922."


def test_one_full_stop_a_capital_first_and_an_aspirated_h():
    assert F.say(_fact(123, "X Corp.", s="X"), F.frames()[123]["en"][0], "en")[0] == "X was published by X Corp."
    assert F.say(_fact(141, "espèce vulnérable", s="lion", s_fr="lion"), F.frames()[141]["fr"][1], "fr")[0] == \
        "Lion a le statut UICN suivant : espèce vulnérable."
    assert F._de("Hambourg") == "de Hambourg" and F._de("Arménie") == "d'Arménie" and F._de("Le Havre") == "du Havre"
