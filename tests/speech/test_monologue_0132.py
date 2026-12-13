"""Order 0132 step 3 (CB_MONOLOGUE=1): the turn's thought. Pinned: off, every /turn is as it was and the seat is never
asked; on, the thought rides on the record and nothing else in it changes; no name or number outside the question and
the turn's certified record is kept (that sentence says "I'm not sure."); no seat, or a failing seat, gives no thought."""
from __future__ import annotations

import pytest

from cubby_serve import talk_turn
from cubbyllm.speech import monologue as M


class Seat:
    is_split = True

    def __init__(self, say="You asked about France. I took a fact check, and the check gave Paris.", boom=False):
        self.adapters, self.say, self.boom, self.calls = {"talk": object(), "programs": object()}, say, boom, []

    def emit(self, prompt, **kw):
        self.calls.append((prompt, kw))
        if self.boom:
            raise RuntimeError("seat down")
        return self.say


class Brain:
    def __init__(self, seat=None, harness=None):
        self.emitter, self.chat = seat, None
        if harness is not None:
            self.harness = harness


TASK = {"kind": "task", "reply": "Paris", "route": {"cortex": "reasoning"}, "turn_id": "t000001",
        "task": {"speak_ok": True, "vm_answer": "Paris", "facts": ["France -- capital: Paris"]}}


@pytest.fixture(autouse=True)
def _flags(monkeypatch):
    for k in ("CB_MONOLOGUE", "CB_TALK_MODE", "CB_STRESS_BUDGET"):
        monkeypatch.delenv(k, raising=False)


def test_off_the_turn_is_as_it_was_and_the_seat_is_not_asked():
    seat, rec = Seat(), dict(TASK)
    got = talk_turn.run(Brain(seat), "What is the capital of France?", lambda t: rec)
    assert got is rec and "monologue" not in got and seat.calls == []


def test_on_the_thought_rides_on_the_record_and_nothing_else_changes(monkeypatch):
    monkeypatch.setenv("CB_MONOLOGUE", "1")
    seat = Seat()
    got = talk_turn.run(Brain(seat), "What is the capital of France?", lambda t: dict(TASK))
    assert {k: v for k, v in got.items() if k != "monologue"} == TASK
    m = got["monologue"]
    assert m["text"] == "You asked about France. I took a fact check, and the check gave Paris."
    assert (m["sentences"], m["unsure"], m["route"]) == (2, 0, "a fact check")
    (prompt, kw), = seat.calls
    assert kw["temperature"] == 0.0 and kw["max_new_tokens"] == M.MAX_TOKENS and kw["context"]["role"] == "talk"
    assert "the check: Paris" in prompt


def test_an_unchecked_name_or_number_is_said_as_not_sure(monkeypatch):
    monkeypatch.setenv("CB_MONOLOGUE", "1")
    seat = Seat("You asked about France. Paris has 2 million people. Its mayor is Hidalgo. The check gave Paris.")
    got = talk_turn.run(Brain(seat), "What is the capital of France?", lambda t: dict(TASK))
    assert got["monologue"]["text"] == "You asked about France. I'm not sure. The check gave Paris."
    assert got["monologue"]["unsure"] == 2


def test_a_refused_answer_is_no_ground_for_the_thought():
    rec = {**TASK, "reply": None, "task": {"speak_ok": False, "vm_answer": "Lyon", "facts": []}}
    info = M.certified("What is the capital of France?", rec)
    assert "Lyon" not in " ".join(info["grounds"]) and info["said"] == "the check certified no answer"
    assert M.ground("The check gave Lyon.", info)[0] == "I'm not sure."


def test_the_ask_loop_and_a_chat_turn(monkeypatch):
    ask = {"question": "Who wrote Emma?", "answer": "Jane Austen", "verified": True, "route": {"cortex": "reasoning"}}
    assert M.certified("Who wrote Emma?", ask)["grounds"][-1] == "Jane Austen"
    assert M.certified("Who wrote Emma?", {**ask, "verified": False})["said"] == "the check certified no answer"
    chat = M.certified("hi there", {"kind": "chat", "reply": "Hello! I'm Cubby."})
    assert (chat["route"], chat["said"]) == ("a chat", "no check ran")
    assert M.ground("You said hi. No check ran, so I'm just chatting.", chat)[1:] == (2, 0)


def test_french(monkeypatch):
    info = M.certified("Quelle est la capitale de la France ?", TASK)
    assert info["lang"] == "fr" and info["route"] == "une vérification"
    assert M.ground("Tu demandes la capitale de la France. Elle compte 2 millions d'habitants.", info)[0] == \
        "Tu demandes la capitale de la France. Je ne suis pas sûr."


def test_no_seat_or_a_failing_seat_gives_no_thought(monkeypatch):
    monkeypatch.setenv("CB_MONOLOGUE", "1")
    for brain in (Brain(None), Brain(Seat(boom=True)), Brain(type("Stand", (), {"adapters": {}, "is_split": False})())):
        got = talk_turn.run(brain, "What is the capital of France?", lambda t: dict(TASK))
        assert got == TASK


def test_a_bare_talk_mode_phrase_gets_no_thought(monkeypatch):
    monkeypatch.setenv("CB_MONOLOGUE", "1")
    seat, rec = Seat(), {"kind": "talk_mode", "reply": "Okay."}
    assert talk_turn.run(Brain(seat), "be brief", lambda t: rec) == rec and seat.calls == []


def test_think_mode_names_the_proposed_route(monkeypatch):
    monkeypatch.setenv("CB_MONOLOGUE", "1")
    harness = type("H", (), {"turns": {"t000001": {"row": {"think": {"items": ["facts", "talk"]}}}}})()
    got = talk_turn.run(Brain(Seat(), harness), "What is the capital of France?", lambda t: dict(TASK))
    assert got["monologue"]["route"] == "a fact check, a chat"
