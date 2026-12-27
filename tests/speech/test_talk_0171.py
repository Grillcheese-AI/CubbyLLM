"""Order 0171's made cases. Rules a and b (CB_TALK_WHOLE): a slot is caught in each language, the question said back
is caught, a sentence that quotes words of the question is untouched, a greeting said back is a reply; every draft
dropped is noted with its reason; off, nothing changes. Rule c (CB_TALK_SEED): the same question in the same state
draws with the same seed wherever it falls in the process and whatever other sessions drew; another state is another
seed; off, the seed is the draw count, as before."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "standin"), str(ROOT / "standin" / "data")):
    if p not in sys.path:
        sys.path.insert(0, p)

from cubbyllm.speech import talk_seed as S, talk_whole as W  # noqa: E402

DOB_FR = "Dis-moi la date de naissance de Glenn Redmon."
DOB_EN = "Tell me Glenn Redmon's birthday."
POB_FR = "Pourrais-tu me donner le lieu de naissance de Gary Tinterow ?"


class _Emitter:
    name = "fake"

    def __init__(self, reply):
        self.reply, self.seeds = reply, []

    def emit(self, prompt, max_new_tokens=768, system=None, seed=None, **kw):
        self.seeds.append(seed)
        return self.reply(seed) if callable(self.reply) else self.reply


def _chat(reply):
    from cubbyllm.speech import chat
    from cubbyllm.speech import identity as idn
    return chat.CubbyChat(_Emitter(reply), idn.load_facts()), idn


@pytest.fixture(autouse=True)
def _flags(monkeypatch):
    for f in (W.FLAG, S.FLAG, "CB_FACT_ROUTE", "CB_CUBBY_RECORD", "CB_TALK_CAP", "CB_TALK_MODE"):
        monkeypatch.delenv(f, raising=False)


def test_a_slot_is_caught_in_each_language_and_noted(monkeypatch):
    c, idn = _chat("[date],")
    assert c._guard("[date],", DOB_FR) is None                       # off: as before, it would be said
    monkeypatch.setenv(W.FLAG, "1")
    assert c._guard("[date],", DOB_FR) == W.SLOT
    assert c._guard("He was born on [date].", DOB_EN) == W.SLOT
    assert c._guard("Il est né le {date}.", DOB_FR) == W.SLOT
    offered, _ = c.candidates(DOB_FR)
    assert offered == [idn.T(c.facts, "dont_know_line", "fr")]
    assert c.last_rejection == W.SLOT
    assert c.talk_dropped == [{"draft": "[date],", "why": W.SLOT, "slot": "[word]", "ratio": W.ratio("[date],", DOB_FR)}]


def test_the_question_said_back_is_caught(monkeypatch):
    monkeypatch.setenv(W.FLAG, "1")
    c, idn = _chat(POB_FR)
    assert c._guard(POB_FR, POB_FR) == W.ECHO
    assert c._guard("pourrais tu me donner le lieu de naissance de gary tinterow", POB_FR) == W.ECHO
    assert c._guard("Dis-moi la date de naissance de Glenn Redmon.", DOB_FR) == W.ECHO
    offered, _ = c.candidates(POB_FR)
    assert offered == [idn.T(c.facts, "dont_know_line", "fr")]
    assert [n["why"] for n in c.talk_dropped] == [W.ECHO]


def test_a_sentence_that_quotes_the_question_and_a_greeting_are_untouched(monkeypatch):
    monkeypatch.setenv(W.FLAG, "1")
    c, _ = _chat("x")
    for reply, q in (("Je ne connais pas le lieu de naissance de Gary Tinterow.", POB_FR),
                     ("I have no information about Martin Rodler.", "Could you give me Martin Rodler's place of birth?"),
                     ("Bonjour !", "Bonjour"), ("Hi!", "Hi"), ("How are you?", "How are you?"),
                     ("I'm not sure.", DOB_EN)):
        assert c._guard(reply, q) not in (W.SLOT, W.ECHO), reply
    assert not getattr(c, "talk_dropped", None)


def test_the_near_echo_is_the_question_said_back(monkeypatch):
    monkeypatch.setenv(W.FLAG, "1")                                  # Cowork, 16:28, (y): 0.85, 4 words or more
    c, _ = _chat("x")
    near = "Pourrait-tu me donner le lieu de naissance de Gary Tinterow ?"
    assert W.NEAR == 0.85 and W.ratio(near, POB_FR) == 0.983
    assert c._guard(near, POB_FR) == W.ECHO
    assert c.talk_dropped[-1]["ratio"] == 0.983
    assert c._guard("Voici la date de naissance de Hugh Hewitt.", "Dis-moi la date de naissance de Hugh Hewitt.") == W.ECHO


def test_an_answer_that_repeats_the_questions_words_is_not_dropped(monkeypatch):
    monkeypatch.setenv(W.FLAG, "1")                                  # Cowork, 16:28: the made case, with its ratio
    c, _ = _chat("x")
    cases = [("Le lieu de naissance de Stoyan Predev est Sofia.",
              "Pourrais-tu me donner le lieu de naissance de Stoyan Predev ?", 0.698),
             ("La date de naissance de Glenn Redmon est le 3 mai 1950.", DOB_FR, 0.735),
             ("Glenn Redmon's birthday is May 3, 1950.", DOB_EN, 0.676),
             ("Je ne connais pas le lieu de naissance de Gary Tinterow.", POB_FR, 0.754)]
    for reply, q, r in cases:
        assert W.ratio(reply, q) == r < W.NEAR, reply
        assert c._guard(reply, q) not in (W.SLOT, W.ECHO), reply


def _seed_of(c, question):
    c.candidates(question)
    return c.emitter.seeds[-1]


def test_the_same_question_in_the_same_state_has_the_same_seed_wherever_it_falls(monkeypatch):
    monkeypatch.setenv(S.FLAG, "1")
    c, _ = _chat(lambda seed: "I'm happy to chat.")
    state = dict(c.state)
    first = _seed_of(c, "Tell me a joke.")
    c._turns = getattr(c, "_turns", 0) + 57                          # other sessions' draws on the same brain
    c.history, c.state = [], dict(state)                             # a fresh conversation, the same mood
    assert _seed_of(c, "Tell me a joke.") == first
    assert _seed_of(c, "Tell me a story.") != first                  # another question
    c.history = [{"user": "Hi", "reply": "Hello."}]
    assert _seed_of(c, "Tell me a joke.") != first                   # another previous exchange
    c.history, c.state = [], {k: (v + 0.25 if isinstance(v, float) else v) for k, v in state.items()}
    assert _seed_of(c, "Tell me a joke.") != first                   # another mood


def test_off_the_seed_is_the_draw_count_as_before():
    c, _ = _chat(lambda seed: "I'm happy to chat.")
    a = _seed_of(c, "Tell me a joke.")
    c.history = []
    assert _seed_of(c, "Tell me a joke.") == a + 1
    assert not hasattr(c, "_seed_draw") and not hasattr(c, "talk_dropped")


def test_two_draws_in_one_turn_are_not_the_same_seed(monkeypatch):
    monkeypatch.setenv(S.FLAG, "1")
    c, _ = _chat(lambda seed: "I'm happy to chat.")
    S.new_turn(c)
    assert S.seed(c, "p") != S.seed(c, "p")
    S.new_turn(c)
    a = S.seed(c, "p")
    S.new_turn(c)
    assert S.seed(c, "p") == a


def test_a_dollar_amount_or_latex_is_not_a_slot_and_the_codes_own_form_is(monkeypatch):
    monkeypatch.setenv(W.FLAG, "1")                                  # Cowork, 18:04: "$N" is the code's form only
    c, _ = _chat("x")
    for reply in ("It costs $20.", "Ça coûte $4.50 chez eux.", "The function $f(x) = x^2$ is defined everywhere."):
        assert W.slot(reply) is None, reply
        assert c._guard(reply, "How much does the ticket cost to get in?") not in (W.SLOT, W.ECHO), reply
    for reply in ("We know that $100 - $N1.", "Born in $E1.", "Then $S3 is the answer."):   # reasoning/slots.py's form
        assert W.slot(reply) == "$N", reply
