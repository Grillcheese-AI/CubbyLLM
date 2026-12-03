"""Order 0079 (Nick's writing cards, 2026-12-03): asking after a named thing goes to the lookup under CB_ASK_COMMANDS
("Have you heard of X?", "Que sais-tu sur X ?", "Tu connais X ?" went "about Cubby himself" or to chat); a question
about Cubby or one with no name stays where it was; off, nothing changes."""
from __future__ import annotations

from cubbyllm.brain_route import BrainRoute
from cubbyllm.reasoning import ask_commands as A

ASKED = {"Have you heard of Dark Side of Oz?": "What is Dark Side of Oz?",
         "have you ever heard about Hessdalen?": "What is Hessdalen?",
         "Que sais-tu sur Van Halen ?": "C'est quoi Van Halen ?",
         "Tu connais Louis Marx ?": "C'est quoi Louis Marx ?",
         "Est-ce que tu connais Louis Marx ?": "C'est quoi Louis Marx ?",
         "Qu'est-ce que tu as sur Carol Burnett ?": "C'est quoi Carol Burnett ?",
         "Tu as déjà entendu parler d'Hessdalen ?": "C'est quoi Hessdalen ?"}
STAYS = ["Have you heard of me?", "have you ever heard of it?", "tu connais la cuisine thaï ?",
         "Did you hear about the game last night?"]


def test_asking_after_a_name_goes_to_the_lookup(monkeypatch):
    monkeypatch.setenv("CB_ASK_COMMANDS", "1")
    for text, asked in ASKED.items():
        assert BrainRoute().needs_facts(text) == (True, "a request to look something up"), text
        assert A.restate(text) == asked
    for text in STAYS:
        assert not A.is_command(text) and A.restate(text) == text, text


def test_off_nothing_changes(monkeypatch):
    monkeypatch.delenv("CB_ASK_COMMANDS", raising=False)
    assert BrainRoute().needs_facts("Have you heard of Dark Side of Oz?") == (True, "a question about the world")
    assert BrainRoute().needs_facts("Que sais-tu sur Van Halen ?") == (False, "about Cubby himself")
    assert BrainRoute().needs_facts("Tu connais Louis Marx ?") == (True, "a question about the world")
