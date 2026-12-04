"""The board's chat turn: a yes to 0079's offer asks the offer's question, not "yes" (found in order 0092, step 8),
and that ask runs with the user's yes (the web may run under CB_ASK_BUDGET); any other fact ask runs without one."""
from __future__ import annotations

from types import SimpleNamespace

from cubby_serve import post
from cubbyllm.reasoning import ask_budget


class Loop:
    def __init__(self):
        self.asked = []

    def ask(self, text, **kw):
        self.asked.append((text, ask_budget.fallbacks(["web"])))
        return {"question": text, "answer": None, "verified": False}


def brain(route):
    return SimpleNamespace(sense=lambda t: None, route=lambda t: dict(route), ask_loop=Loop(), chat=None)


def test_a_yes_asks_the_offers_question_with_the_web(monkeypatch):
    monkeypatch.setenv("CB_ASK_BUDGET", "6")
    b = brain({"cortex": "reasoning", "ask": "What is the Hessdalen lights?"})
    rec = post._board_turn(None, b, "yes please", {})
    assert b.ask_loop.asked == [("What is the Hessdalen lights?", ["web"])] and rec["kind"] == "ask"
    b2 = brain({"cortex": "reasoning"})
    post._board_turn(None, b2, "Who wrote Hamilton?", {})
    assert b2.ask_loop.asked == [("Who wrote Hamilton?", [])]
