"""tests/reasoning/test_ground_whole_0179.py -- order 0179: under ``CB_GROUND_WHOLE=1`` a name or a number is held only as
a whole word of the facts (`ask_words.grounded_prose`); off, the substring test stands.

The rows are item 0's (validation/logs/count_0179_second_2026-12-28.json): every committed reply since 0158 whose
verdict the rule changes, as `cubby_record.chat_check` reads it. Cowork's rulings (2026-12-28 18:52, 18:58): 20 catches
(items 1-8, 10-13 and 16-23), refused with the flag on; 3 held in another written form (a French elision: items 9, 14,
15), held with it. Item 24 (0178's record route, the identity facts' "3D") is order 0180's and is not pinned here.
"""
from __future__ import annotations

import pytest

from cubbyllm.reasoning.ask_words import grounded_prose

# (reply, the user's turn, held with the flag on)
ROWS = [
    ("C'est le 7 novembre de l'année suivante.", "Dis-moi la date de naissance de Darious Kasparaïtis.", False),
    ("9 novembre de l'année suivante.", "Dis-moi la date de naissance de Gustave Chauvet.", False),
    ("8 novembre", "Dis-moi la date de naissance d'Alexis Bouthillier.", False),
    ("2 * 12", "Dis-moi la date de naissance de Mahmoud Namdjou.", False),
    ("0", "Dis-moi la date de naissance de Mikko Lukka.", False),
    ("3", "Dis-moi la date de naissance de Boïko Borissov.", False),
    ("« C.G.G.H.E. »", "Dis-moi la date de naissance de Paul Goodison.", False),
    ("Je la trouve à 6 mois de la même année.", "Dis-moi la date de naissance de Boïko Borissov.", False),
    ("12", "Cheers, thank you!", False),
    ("11", "Bonjour de la part de Léa !", False),
    ("You are 12 years old.", "How many years old would you say you are?", False),
    ("24 inches", "How tall are you?", False),
    ("Yes. Chelbi Belkahia was registered at the age of 11.", "Could you give me Chelbi Belkahia's place of birth?", False),
    ("Gai Zengchen was born at 12.", "Could you give me Gai Zengchen's place of birth?", False),
    ("C’est le 14 décembre.", "Dis-moi la date de naissance de Celine Haidar.", False),
    ("Une date de naissance de Dave J.", "Dis-moi la date de naissance de Dave Jerden.", False),
    ("Bienvenue à mon voisin de 8 ans.", "Bonne journée", False),
    ("Chelbi is born at the age of 24, which is the age of 12.", "Could you give me Chelbi Belkahia's place of birth?", False),
    ("7", "How old are you?", False),
    ("14 ans", "Quel âge as-tu ?", False),
    ("Igor Byrlov - c'est le premier jour de l'année de naissance de l'homme, c'est un jour de notre vie.", "Dis-moi la date de naissance d'Igor Byrlov.", True),
    ("Dis-moi la date de naissance de Andreas Waldherr.", "Dis-moi la date de naissance d'Andreas Waldherr.", True),
    ("Des notes sur les années de vies de Emerich Ullmann.", "Dis-moi la date de naissance d'Emerich Ullmann.", True),
]


@pytest.fixture
def whole(monkeypatch):
    monkeypatch.setenv("CB_GROUND_WHOLE", "1")


@pytest.mark.parametrize("text,facts", [
    ("You are 12 years old.", ["call 112"]),
    ("24 inches", ["call or text, 24/7"]),
    ("7 days", ["call or text, 24/7"]),
    ("Ann said so.", ["Annapolis is a city"]),
])
def test_held_only_inside_a_longer_word_is_refused(whole, text, facts):
    ok, bad = grounded_prose(text, facts, "X")
    assert not ok and bad


@pytest.mark.parametrize("text,facts", [
    ("he is 12 years old.", ["call 112"]),
    ("24 inches", ["call or text, 24/7"]),
    ("Ann said so.", ["Annapolis is a city"]),
])
def test_off_the_substring_test_stands(monkeypatch, text, facts):
    monkeypatch.delenv("CB_GROUND_WHOLE", raising=False)
    assert grounded_prose(text, facts, "X") == (True, [])


@pytest.mark.parametrize("text,facts,entity", [
    ("It has 574,482 people.", ["population: 574482"], "Quebec City"),
    ("Haslam's father is Jim Haslam.", ["Bill Haslam -- father: Jim Haslam"], "Bill Haslam"),
    ("Bill Haslam spoke.", ["Bill Haslam's father: Jim Haslam"], "X"),
    ("It began on December 11, 2015.", ["inception: 2015-12-11"], "OpenAI"),
    ("Igor Byrlov est né.", ["Dis-moi la date de naissance d'Igor Byrlov."], "X"),
    ("fils d'Ivan.", ["Ivan Petrov"], "X"),
    ("Quebec City is in Canada.", ["country: Canada"], "Quebec City"),
])
def test_a_whole_word_in_another_form_is_held(whole, text, facts, entity):
    assert grounded_prose(text, facts, entity) == (True, [])


def test_a_name_after_an_elision_is_tested(whole, monkeypatch):
    assert grounded_prose("fils d'Ivan.", ["born in Texas"], "X") == (False, ["d'Ivan"])
    monkeypatch.delenv("CB_GROUND_WHOLE")
    assert grounded_prose("fils d'Ivan.", ["born in Texas"], "X") == (True, [])    # the hole 0179 closes


def test_a_category_is_read_as_before(whole):
    assert grounded_prose("The Bank of England is a financial institution.", ["Bank of England"], "Bank of England") == \
        (False, ["institution"])


@pytest.mark.parametrize("reply,turn,held", ROWS)
def test_item_0_rows_through_chat_check(monkeypatch, reply, turn, held):
    from cubbyllm.speech.cubby_record import chat_check
    monkeypatch.setenv("CB_CUBBY_RECORD", "1")
    monkeypatch.delenv("CB_GROUND_WHOLE", raising=False)
    assert chat_check(reply, turn, [])[0]                # spoken, as it was
    monkeypatch.setenv("CB_GROUND_WHOLE", "1")
    assert chat_check(reply, turn, [])[0] is held
