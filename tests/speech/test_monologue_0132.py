"""Order 0132 step 3 (CB_MONOLOGUE=1): the turn's thought, written by the host from the record in fixed sentences
(Nick, 2026-12-14). Pinned: off, every /turn is as it was; on, the thought rides on the record and nothing else in it
changes; the sentence about the check says what the check said (the certified answer, that it certified none, or that
no check ran), so a refused answer is never in it; no name or number outside the question and the record is kept;
the talk seat is never asked; English and French."""
from __future__ import annotations

import pytest

from cubby_serve import talk_turn
from cubbyllm.speech import monologue as M


class Seat:
    """A talk seat that records any call: the host writes the thought, so it must never be asked."""
    is_split = True

    def __init__(self):
        self.adapters, self.calls = {"talk": object(), "programs": object()}, []

    def emit(self, prompt, **kw):
        self.calls.append((prompt, kw))
        return "The check said Lyon."


class Brain:
    def __init__(self, seat=None, harness=None):
        self.emitter, self.chat = seat, None
        if harness is not None:
            self.harness = harness


Q = "What is the capital of France?"
TASK = {"kind": "task", "reply": "Paris", "route": {"cortex": "reasoning"}, "turn_id": "t000001",
        "task": {"speak_ok": True, "vm_answer": "Paris", "facts": ["France -- capital: Paris"]}}


@pytest.fixture(autouse=True)
def _flags(monkeypatch):
    for k in ("CB_MONOLOGUE", "CB_TALK_MODE", "CB_STRESS_BUDGET"):
        monkeypatch.delenv(k, raising=False)


def test_off_the_turn_is_as_it_was():
    seat, rec = Seat(), dict(TASK)
    got = talk_turn.run(Brain(seat), Q, lambda t: rec)
    assert got is rec and "monologue" not in got and seat.calls == []


def test_on_the_host_writes_it_from_the_record_and_nothing_else_changes(monkeypatch):
    monkeypatch.setenv("CB_MONOLOGUE", "1")
    seat = Seat()
    got = talk_turn.run(Brain(seat), Q, lambda t: dict(TASK))
    assert {k: v for k, v in got.items() if k != "monologue"} == TASK
    m = got["monologue"]
    assert m["text"] == "You asked: What is the capital of France? I'll check the facts. What I found: Paris."
    assert (m["sentences"], m["unsure"], m["said"]) == (3, 0, "Paris") and seat.calls == []


def test_the_check_sentence_is_what_the_check_said():
    refused = {**TASK, "reply": None, "task": {"speak_ok": False, "vm_answer": "Lyon", "facts": []}}
    m = M.think(Q, refused)
    assert m["text"].endswith("I couldn't confirm an answer.") and "Lyon" not in m["text"] and m["said"] is None
    assert "Lyon" not in " ".join(M.certified(Q, refused)["grounds"])
    ask = {"question": "Who wrote Emma?", "answer": ["Jane Austen"], "verified": True, "route": {"cortex": "reasoning"}}
    assert M.think("Who wrote Emma?", ask)["text"].endswith("What I found: Jane Austen.")
    unv = M.think("Who wrote Emma?", {**ask, "verified": False})
    assert unv["text"].endswith("I couldn't confirm an answer.") and "Austen" not in unv["text"]
    chat = M.think("hi there", {"kind": "chat", "reply": "Hello! I'm Cubby.", "route": {"cortex": "talk"}})
    assert chat["text"] == "You asked: hi there. I'll just talk. There is nothing to check here." and chat["said"] == ""


def test_an_unchecked_name_or_number_is_still_said_as_not_sure():
    info = M.certified(Q, TASK)
    assert M.ground("You asked about France. Paris has 2 million people. Its mayor is Hidalgo.", info) == \
        ("You asked about France. I'm not sure.", 3, 2)
    assert M.ground("The check gave Lyon.", M.certified(Q, {**TASK, "task": {"speak_ok": False, "vm_answer": "Lyon"}}))[0] \
        == "I'm not sure."


def test_french():
    m = M.think("Quelle est la capitale de la France ?", TASK)
    assert m["text"] == ("Tu demandes : Quelle est la capitale de la France ? Je vais vérifier les faits. "
                         "Ce que j'ai trouvé : Paris.")
    no = M.think("Quelle est la capitale de la France ?", {**TASK, "task": {"speak_ok": False, "vm_answer": "Lyon"}})
    assert no["text"].endswith("Je n'ai pas pu confirmer de réponse.") and no["unsure"] == 0


def test_a_bare_talk_mode_phrase_or_an_empty_turn_gets_no_thought(monkeypatch):
    monkeypatch.setenv("CB_MONOLOGUE", "1")
    rec = {"kind": "talk_mode", "reply": "Okay."}
    assert talk_turn.run(Brain(Seat()), "be brief", lambda t: rec) == rec
    assert talk_turn.run(Brain(), "   ", lambda t: dict(TASK)) == TASK


def test_think_mode_names_the_proposed_route_in_order(monkeypatch):
    monkeypatch.setenv("CB_MONOLOGUE", "1")
    harness = type("H", (), {"turns": {"t000001": {"row": {"think": {"items": ["facts", "talk"]}}}}})()
    got = talk_turn.run(Brain(Seat(), harness), Q, lambda t: dict(TASK))
    assert got["monologue"]["route"] == "check the facts, then just talk"
    assert "I'll check the facts, then just talk." in got["monologue"]["text"]


def test_every_way_is_written_and_an_unknown_cortex_names_nothing():
    for lang, words in M.WAYS.items():
        assert set(words) == set(M.WAYS["en"])
    q = {"en": Q, "fr": "Quelle est la capitale de la France ?"}
    for lang in ("en", "fr"):
        for k in M.WAYS[lang]:
            m = M.think(q[lang], {"kind": "chat", "route": {"cortex": k}})
            assert m["unsure"] == 0 and m["sentences"] == 3, (lang, k, m["text"])
    m = M.think(Q, {"kind": "chat", "route": {"cortex": "blockworld"}})
    assert "blockworld" not in m["text"] and "I'll take care of it." in m["text"]


def test_the_question_is_grounded_as_given():
    m = M.think("Who wrote Emma? I read it in 1999", {"kind": "chat", "route": {"cortex": "talk"}})
    assert m["unsure"] == 0 and "Emma" in m["text"] and "1999." in m["text"]
