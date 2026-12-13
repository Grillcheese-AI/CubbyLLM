"""Order 0137 (CB_PREMISE_HANDOFF=1, with CB_PREMISE_CHECK=1): a premise the store confirms hands the turn only its
question.

Pins the claim on fixtures (no network, EN and FR): an agreeing premise's turn reads the question alone, with S in the
store's wording, and keeps ``premise: agreed`` and the premise's text on its record; the question then answers or
refuses as it would asked bare; a namesake the asker chose on the board stays chosen (the check pinned to it, the
question asked with it); a premise not held or unheld is refused as 0135 refuses it; with the flag off (or 0135's
off) every turn is today's.
"""
from __future__ import annotations

import contextlib

import pytest

from cubbyllm.reasoning import ask_namesakes
from cubbyllm.reasoning import premise as P
from cubbyllm.reasoning import premise_handoff as H
from cubbyllm.reasoning.planner import Triple
from cubbyllm.worlds.base import FactStore

FR = {"capitale": "capital", "nature de l'élément": "instance"}


def _store():
    s = FactStore()
    for t in ["Paris is the capital of France", "Taxxon is the instance of Iridomyrmex",
              "writer is the occupation of Ada Lovelace"]:
        s.add(t)
    return s


@pytest.fixture
def flags(monkeypatch):
    def set_(check: bool, handoff: bool):
        for k, v in (("CB_PREMISE_CHECK", check), ("CB_PREMISE_HANDOFF", handoff)):
            if v:
                monkeypatch.setenv(k, "1")
            else:
                monkeypatch.delenv(k, raising=False)
    return set_


class _Talk:
    name = "fake"

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        return "Nice to hear from you."

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        return ["Nice to hear from you."] * n


def _brain(monkeypatch, answer="Paris"):
    from cubbyllm.brain import CubbyBrain
    b = CubbyBrain(_Talk(), _store(), route_tau=0.99)
    b.asked = []
    monkeypatch.setattr(b, "route", lambda text: {"cortex": "reasoning", "world": "facts", "score": 1.0, "tau_eff": 0.5})

    def task_answer(question, world, trace=None, allow_flat=False):
        b.asked.append(question)
        ok = answer is not None
        return {"speak_ok": ok, "vm_answer": answer if ok else None, "verdict": "ok" if ok else "no_plan"}
    monkeypatch.setattr(b.reason, "task_answer", task_answer)
    return b


def test_an_agreeing_premise_hands_on_only_its_question_and_it_answers(monkeypatch, flags):
    flags(True, True)
    b = _brain(monkeypatch)
    rec = b.turn("Given that Paris is the capital of France, what is the capital of France?")
    assert b.asked == ["what is the capital of France?"] and rec["reply"] == "Paris" and not rec["dont_know"]
    assert rec["premise"] == {"verdict": "agreed", "text": "Given that Paris is the capital of France", "x": "Paris",
                              "subj": "France", "rel": "capital"}


def test_an_agreeing_premise_whose_question_does_not_answer_is_refused_as_bare(monkeypatch, flags):
    flags(True, True)
    b = _brain(monkeypatch, answer=None)
    rec = b.turn("Suppose writer is the occupation of Ada Lovelace, what did she write?")
    assert b.asked == ["what did she write?"] and rec["dont_know"] and rec["premise"]["verdict"] == "agreed"


def test_s_is_read_in_the_stores_wording_and_french_hands_on_too(flags):
    flags(True, True)
    res = P.screen(_store(), "If paris is the capital of france, what is the population of france?", fr_table=FR)
    assert H.agreed(res, "")["question"] == "what is the population of France?"
    fr = "Si Paris est la capitale de France, quelle est la capitale de France ?"
    got = H.agreed(P.screen(_store(), fr, fr_table=FR), fr)
    assert got["question"] == "quelle est la capitale de France ?"
    assert got["premise"]["text"] == "Si Paris est la capitale de France"


@pytest.mark.parametrize("text, reason", [
    ("Given that Atlantis is the instance of Iridomyrmex, what is the instance of Iridomyrmex?", "premise_not_held"),
    ("Given that Atlantis is the instance of Lemuria, what is the instance of Lemuria?", "premise_unchecked")])
def test_a_premise_not_held_or_unheld_is_refused_as_0135_refuses_it(monkeypatch, flags, text, reason):
    flags(True, False)
    before = _brain(monkeypatch).turn(text)
    flags(True, True)
    b = _brain(monkeypatch)
    after = b.turn(text)
    assert b.asked == [] and after["reason"] == before["reason"] == reason
    assert after["reply"] == before["reply"] and "premise" in after and after["premise"]["code"] == reason


def test_off_every_turn_is_todays(monkeypatch, flags):
    q = "Given that Paris is the capital of France, what is the capital of France?"
    flags(True, False)
    b = _brain(monkeypatch)
    rec = b.turn(q)
    assert b.asked == [q] and "premise" not in rec                       # 0135 alone: the turn goes on, whole
    flags(False, True)
    assert not H.on()                                                   # read only with CB_PREMISE_CHECK=1
    b = _brain(monkeypatch)
    assert "premise" not in b.turn(q) and b.asked == [q]


class _PinWorld:
    """"Globe Theatre" as two items; a pin decides which one's location the lookup reads."""

    def __init__(self):
        self.item = None

    def namesakes(self, name):
        if name.lower() != "globe theatre":
            return {}
        return {"Q1": [("f1", Triple(obj="London", rel="location", subj="Globe Theatre"))],
                "Q2": [("f2", Triple(obj="Boston", rel="location", subj="Globe Theatre"))]}

    def lookup(self, plan, hop, entity):
        by = self.namesakes("Globe Theatre")
        return [by[self.item][0]] if self.item else by["Q1"] + by["Q2"]


class _Chat:
    def mediate(self, text, offered, rejected=None, feedback=None):
        return {"user": text, "reply": offered[0], "offered": list(offered)}


class _Loop:
    def __init__(self):
        self.world, self.asked = _PinWorld(), []

    def ask(self, text, item=None, **kw):
        self.asked.append((text, item))
        return {"reply": "London", "kind": "ask"}


class _BoardBrain:
    plugins = None

    def __init__(self):
        self.chat, self.worlds, self.ask_loop = _Chat(), {}, _Loop()

    def trace(self, kind, **d):
        pass

    def route(self, text):
        return {"cortex": "reasoning", "world": "facts"}


def test_on_the_board_a_chosen_namesake_stays_chosen(monkeypatch, flags):
    from cubby_serve import post

    @contextlib.contextmanager
    def seed_for(loop, seed, item=None, **kw):                          # the world's pin, as the loop's walk takes it
        loop.world.item = item
        try:
            yield
        finally:
            loop.world.item = None
    monkeypatch.setattr(ask_namesakes, "seed_for", seed_for)
    q = "Given that London is the location of Globe Theatre, what is the location of Globe Theatre?"
    flags(True, True)
    b = _BoardBrain()
    assert post._board_rec(None, b, q, {})["reason"] == "ambiguous_entity" and b.ask_loop.asked == []
    b = _BoardBrain()
    rec = post._board_rec(None, b, q, {"item": "Q1"})
    assert b.ask_loop.asked == [("what is the location of Globe Theatre?", "Q1")] and rec["premise"]["verdict"] == "agreed"
    b = _BoardBrain()
    assert post._board_rec(None, b, q, {"item": "Q2"})["reason"] == "premise_not_held" and b.ask_loop.asked == []
    flags(True, False)                                                  # off: 0135's board turn, the choice not read
    b = _BoardBrain()
    assert post._board_rec(None, b, q, {"item": "Q1"})["reason"] == "ambiguous_entity"
