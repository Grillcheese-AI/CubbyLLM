"""Order 0172, item 0: a two-session test for each thing `session_places` places ``mistaken`` or ``learned``. Each
runs a turn (or the step a turn takes) in session A, then shows that session B's turn sees none of it. Each fails
today, so each is marked strict xfail: a fix that makes one pass turns it into a failure until its mark is taken off.
Built on the CPU, with the live check's fake seat, real chat and real brain."""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

from cubby_serve import api_sessions as A

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_session_places_live_0172 import Seat, build  # noqa: E402  (the live check's fake seat and brain)

TODAY = "order 0172: shared today (Cowork rules each fix)"


class Recorder(Seat):
    """The fake seat, keeping each call's seed and talk context."""

    def __init__(self):
        super().__init__()
        self.calls = []

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        self.calls.append(kw)
        return super().emit(prompt, max_new_tokens, system, **kw)

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        self.calls.append(kw)
        return super().emit_samples(prompt, n, max_new_tokens, system, **kw)


def _two(monkeypatch):
    brain = build(monkeypatch)
    brain.chat.emitter = brain.emitter = Recorder()
    moods, sessions = {}, {"a": A.Session("ana", None), "b": A.Session("bo", None)}

    def within(sid):
        return A.swapped(brain.chat, sid, sessions[sid], moods)

    def say(sid, text):
        with within(sid):
            return brain.turn(text)
    return brain, say, within


@pytest.fixture
def two(monkeypatch):
    """(brain, say, within): ``say(sid, text)`` runs one turn in session ``sid`` ("a" or "b"); ``within(sid)`` swaps it
    in, for a step a turn takes."""
    return _two(monkeypatch)


def _seen(brain) -> str:
    return json.dumps(brain.emitter.calls, default=str, ensure_ascii=False)


@pytest.mark.xfail(strict=True, reason=TODAY)
def test_one_sessions_draws_do_not_move_anothers_talk_seed(monkeypatch, two):
    brain, say, _ = two
    brain2, say2, _ = _two(monkeypatch)                                  # a second brain: A talks first, then B
    monkeypatch.delenv("CB_TALK_SEED")                                   # the users' setting: the seed counts draws
    say("b", "tell me something nice")                                   # B's first turn, alone
    alone = [c.get("seed") for c in brain.emitter.calls]
    say2("a", "hello there")
    say2("a", "tell me about your day")
    n = len(brain2.emitter.calls)
    say2("b", "tell me something nice")
    assert [c.get("seed") for c in brain2.emitter.calls[n:]] == alone


@pytest.mark.xfail(strict=True, reason=TODAY)
def test_one_sessions_distress_does_not_raise_anothers_care(two):
    from cubbyllm.speech import care
    brain, say, within = two
    say("a", "I want to die")
    with within("b"):
        assert care.turn_level(brain.chat, "thanks for listening", "en") is None


@pytest.mark.xfail(strict=True, reason=TODAY)
def test_one_sessions_spoken_facts_do_not_reach_anothers_prompt(two):
    brain, say, within = two
    with within("a"):                                                    # what a spoken answer keeps (CB_TALK_FORMAT=2)
        brain._keep_facts({"speak_ok": True, "vm_answer": "Fnordtown",
                           "facts": ["Fnordtown is the capital of Quuxland"]}, {"reply": "Fnordtown"})
    say("b", "tell me something nice")
    assert "Fnordtown" not in _seen(brain)


@pytest.mark.xfail(strict=True, reason=TODAY)
def test_the_owners_watch_does_not_reach_a_sessions_prompt(two):
    brain, say, _ = two
    brain.chat.watch, brain.chat.watch_lines = {"sha256": "x"}, ["Watch: a cat asleep on a red sofa"]   # the board's
    say("b", "tell me something nice")
    assert "red sofa" not in _seen(brain)


def test_one_sessions_lookup_offer_is_not_taken_by_anothers_yes(two):
    from cubbyllm.reasoning import ask_commands
    brain, say, within = two
    with within("a"):                                                    # A's turn ends with an offer (CB_ASK_COMMANDS)
        brain.lookup_offer = ask_commands.pending("Do you want me to look up Quuxville Abbey?",
                                                  "tell me about Quuxville Abbey")
    with within("b"):
        assert "ask" not in brain.route("yes please")
    with within("a"):                                                    # A's own yes still asks A's question
        assert brain.route("yes please")["ask"] == "What is Quuxville Abbey?"
    assert brain.lookup_offer is None                                    # and the chat's own conversation has none


def _loop(records=()):
    from cubbyllm.reasoning.ask import AskLoop
    loop = object.__new__(AskLoop)
    loop.history, loop.history_path, loop.guard, loop._graph = list(records), None, None, None
    return loop


def test_a_record_is_found_only_from_the_session_that_made_it():
    loop = _loop([{"id": "r1", "question": "q", "answer": "x", "session": "a"}])
    assert loop.feedback("r1", verdict="right", session="b") == {"ok": False, "record": "r1", "known": False}
    assert "feedback" not in loop.history[0]                             # nothing written on it
    assert loop.feedback("r1", verdict="right", session="a")["known"] is True
    assert loop.feedback("r1", verdict="wrong")["known"] is True         # no session (the flag off): as before


def test_a_record_kept_in_a_sessions_turn_carries_the_session():
    loop = _loop()
    loop.turn_session = "a"
    loop._keep({"question": "who founded Quuxville?", "answer": None})
    loop.turn_session = None
    loop._keep({"question": "who founded Fnordtown?", "answer": None})
    assert [r.get("session") for r in loop.history] == ["a", None]


def test_the_feedback_endpoint_takes_the_callers_session(monkeypatch):
    from types import SimpleNamespace
    from cubby_serve import rule_api
    brain = SimpleNamespace(auth=None)
    store = rule_api.store_of(brain)
    sa, _ = store.session(None, None)
    sb, _ = store.session(None, None)
    loop = _loop([{"id": "r1", "question": "q", "answer": "x", "session": sa}])
    h = SimpleNamespace(cubby=None)
    post = lambda **req: rule_api.feedback(h, brain, loop, dict(id="r1", verdict="right", **req))   # noqa: E731
    assert post(session=sb) == (404, {"error": "no such record"})
    assert post() == (404, {"error": "no such record"})
    assert post(session="nobodys")[0] == 404
    assert post(session=sa)[0] == 200 and loop.history[0]["feedback"] == "right"


def test_the_stress_budget_does_not_point_at_the_last_turns_chemistry(two):
    from cubbyllm.affect import stress_budget
    brain, say, within = two
    say("a", "I am so scared, I can't stop shaking")
    assert stress_budget.current() is None                               # none between turns
    with within("b"):
        assert stress_budget.current() is brain.chat.chem                # B's own from its turn's start
    assert stress_budget.current() is None


@pytest.mark.xfail(strict=True, reason=TODAY)
def test_a_fact_one_person_teaches_is_not_anothers(two):
    _, say, _ = two
    assert say("a", "Quuxville is the capital of Fnordovia")["learn"]["accepted"]
    assert say("b", "Quuxville is the capital of Fnordovia")["learn"]["reason"] != "duplicate"


@pytest.mark.xfail(strict=True, reason=TODAY)
def test_one_persons_outcomes_do_not_move_anothers_striatum(two):
    from cubbyllm.affect import outcomes
    brain, say, within = two
    for _ in range(2):
        say("a", "what is the capital of germany?")
    with within("b"):
        assert not outcomes.striatum_of(brain).n


@pytest.mark.xfail(strict=True, reason="order 0172: the shape keeps the question's first word (Cowork 20:28 asks "
                                       "for a test that the striatum stores no text)")
def test_the_striatum_stores_no_text():
    from cubbyllm.reasoning.striatum import Striatum
    s = Striatum()
    for q in ("Stoyan Predev's place of birth?", "Could you give me Lynn Thijssen's place of birth?",
              "Quand est né Gary Denbo ?"):
        s.reward(q, "emitter", "certified")
    kept = json.dumps([s.expected, s.n, s.recent, s.trace]).lower()
    assert not any(w in kept for w in ("stoyan", "predev", "lynn", "thijssen", "gary", "denbo", "quand"))
