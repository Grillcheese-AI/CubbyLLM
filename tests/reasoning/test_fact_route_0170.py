"""Order 0170 (CB_FACT_ROUTE, Cowork's ruling b with a as its guard, 13:10): a question that asks a property the store
knows of a named subject goes to the ask path, whatever its frame ("could you give me", "tell me"); a talk draft that
only echoes such a question's names is not sent. Chat stays chat; a name inside a sentence stays; off, nothing
changes."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "standin"), str(ROOT / "standin" / "data")):
    if p not in sys.path:
        sys.path.insert(0, p)

from cubbyllm.brain_route import BrainRoute  # noqa: E402
from cubbyllm.reasoning import fact_route as R  # noqa: E402

TO_ASK = ["Could you give me Stoyan Predev's place of birth?", "Tell me Gerson Veii's birthday.",
          "Could you give me Jeanne Added’s place of birth?", "Tell me the date of birth of Elke Blumenthal.",
          "Pourrais-tu me donner le lieu de naissance de Jeanne Added ?", "Dis-moi la date de naissance d'Elke Blumenthal."]
STAYS = ["Could you swim?", "Could you tell me a joke?", "Tell me about your day", "My name is Nick.",
         "Could you give me your place of birth?", "Tell me Cubby's birthday.", "Nick's birthday is tomorrow.",
         "Tell me about Paris.", "Peux-tu me raconter une histoire ?"]
NOT_NAMED = ["What was the place of birth of Wilhelm von Gennep?", "What is the official language of Czech Republic?",
             "Quelle est la monnaie de Sierra Leone ?"]       # 0170's count: certified answers that are a name in them


@pytest.fixture(autouse=True)
def _props(monkeypatch):
    """The property table is data, not code: the rule's own forms nouns, and the labels the made cases ask."""
    monkeypatch.setattr(R, "_PROPS", {"place of birth", "date of birth", "birthday", "lieu de naissance",
                                      "date de naissance", "capital", "official language", "currency", "monnaie"})


def test_a_property_of_a_named_subject_goes_to_ask_and_chat_stays(monkeypatch):
    off = {t: BrainRoute().needs_facts(t, kept={}) for t in TO_ASK + STAYS + NOT_NAMED}
    assert {off[t] for t in TO_ASK} <= {(False, "about Cubby himself"), (False, "small talk")}   # the misroute
    monkeypatch.setenv("CB_FACT_ROUTE", "1")
    for t in TO_ASK:
        assert BrainRoute().needs_facts(t, kept={}) == (True, R.WHY), t
    for t in STAYS + NOT_NAMED:
        assert BrainRoute().needs_facts(t, kept={}) == off[t], t


def test_off_the_route_is_as_before(monkeypatch):
    monkeypatch.delenv("CB_FACT_ROUTE", raising=False)
    assert BrainRoute().needs_facts(TO_ASK[0], kept={}) == (False, "about Cubby himself")
    assert BrainRoute().needs_facts(TO_ASK[1], kept={}) == (False, "small talk")


def test_the_parse_reads_the_subject_and_the_property():
    assert R.asks(TO_ASK[0]) == ("Stoyan Predev", "place of birth")
    assert R.asks(TO_ASK[1]) == ("Gerson Veii", "birthday")
    assert R.asks(TO_ASK[4]) == ("Jeanne Added", "lieu de naissance")
    assert R.asks(TO_ASK[5]) == ("Elke Blumenthal", "date de naissance")
    assert R.asks("What's Paris's capital?") == ("Paris", "capital")          # every "'s" tried, not the first only
    assert R.asks("Could you give me Stoyan Predev's hat?") is None           # not a property the store knows
    for t in STAYS[:7]:
        assert R.asks(t) is None, t


def test_a_bare_echo_is_caught_in_either_language_and_a_sentence_is_not():
    assert R.echo("Stoyan Predev", TO_ASK[0]) and R.echo("Stoyan Predev.", TO_ASK[0])
    assert R.echo("Jeanne Added !", TO_ASK[4]) and R.echo("« Elke Blumenthal »", TO_ASK[5])
    assert not R.echo("Stoyan Predev was born in Sofia.", TO_ASK[0])
    assert not R.echo("Je ne sais pas où est née Jeanne Added.", TO_ASK[4])
    assert not R.echo("Nick!", "My name is Nick.")                            # other chat turns: as they are
    assert not R.echo("", TO_ASK[0])


class _Emitter:
    name = "fake"

    def __init__(self, reply):
        self.reply = reply

    def emit(self, prompt, max_new_tokens=768, system=None, **kw):
        return self.reply


def _chat(reply):
    from cubbyllm.speech import chat
    from cubbyllm.speech import identity as idn
    return chat.CubbyChat(_Emitter(reply), idn.load_facts()), idn


def test_the_talk_guard_drops_the_echo_and_says_the_refusal_under_the_flag(monkeypatch):
    c, idn = _chat("Stoyan Predev")
    monkeypatch.delenv("CB_FACT_ROUTE", raising=False)
    assert c._guard("Stoyan Predev", TO_ASK[0]) is None                       # off: as before, it would be said
    monkeypatch.setenv("CB_FACT_ROUTE", "1")
    assert c._guard("Stoyan Predev", TO_ASK[0]) == R.ECHO
    assert c._guard("Jeanne Added", TO_ASK[4]) == R.ECHO
    assert c._guard("Nick!", "My name is Nick.") != R.ECHO
    offered, _rejected = c.candidates(TO_ASK[0])
    assert offered == [idn.T(c.facts, "dont_know_line", "en")]
    assert c.last_rejection == R.ECHO


def test_a_leading_article_is_taken_off_whole_and_a_word_keeps_its_start():
    assert [R._norm(w) for w in ("language", "author", "area", "label", "unemployment rate", "lethal dose")] == \
        ["language", "author", "area", "label", "unemployment rate", "lethal dose"]
    assert [R._norm(w) for w in ("the author", "an author", "a child", "la date de naissance", "l'auteur", "l’auteur")] == \
        ["author", "author", "child", "date de naissance", "auteur", "auteur"]
