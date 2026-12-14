"""Order 0132 step 2: practice, the inner dialogue.

Pinned: the agenda holds the day's refusals once each, not practised before, ranked by their surprise then by how
often their group recurs; the voices run in order (the loop as served, the programs seat's samples, rewordings) and
the first certified try ends the item; the critic is the loop's gate alone (``verified``); every try runs on a copy of
the loop with no deadline and in direct mode, leaving the served loop's history and counters alone; a certified try
is logged for the night, a refused one goes to the mistake memory; the math voice runs only with the helper on; a
turn stops a nap's practice between tries, and the item is taken up again by the next nap."""
from __future__ import annotations

import json

import pytest

from cubbyllm import card_lock
from cubbyllm.reasoning import naps as N
from cubbyllm.reasoning import practice as P

GOOD = {"verified": True, "answer": "Paris", "plan": "capital"}


def bad(reason="no_plan"):
    return {"verified": False, "answer": None, "reason": reason}


class Sampler:
    def __init__(self, raws):
        self.raws, self.asked = raws, []

    def emit_samples(self, prompt, n, max_new_tokens=96):
        self.asked.append((prompt, n))
        return list(self.raws)[:n]


class Emitter:
    def __init__(self, programs=None):
        self.adapters = {"programs": programs or Sampler([])}

    def emit(self, prompt, **kw):
        return "served plan"


class Loop:
    """The ask loop's surface practice uses: ``answer(question, plan) -> record``."""

    def __init__(self, answer, emitter=None):
        self.answer, self.emitter, self.max_new = answer, emitter or Emitter(), 96
        self.history, self.history_path, self.calls = ["a turn"], "served.jsonl", {"asked": 7}
        self.seen = []

    def ask(self, q):
        from cubbyllm.reasoning import ask_budget
        from cubbyllm.speech import talk_mode
        self.calls["asked"] += 1
        plan = self.emitter.emit(q)
        self.seen.append({"q": q, "plan": plan, "budget": ask_budget.budget_s(), "mode": talk_mode.now(),
                          "history_path": self.history_path})
        return dict(self.answer(q, plan))


def day(*rows):
    return [dict({"id": f"r{i}", "verified": False, "answer": None}, **r) for i, r in enumerate(rows)]


def run(pr, records):
    for step in pr.work(records):
        step()


# -- the agenda ------------------------------------------------------------------------------------------------------
def test_the_agenda_ranks_the_days_refusals_by_surprise_then_by_group():
    recs = day({"question": "Who wrote A?"}, {"question": "Who wrote B?"},
               {"question": "Where is C?", "mood": {"surprise": 0.4}},
               {"question": "Who wrote A?"},                                          # asked twice: once
               {"question": "What is D?", "verified": True, "answer": "d"},           # answered: not on it
               {"question": "When was E?"})
    got = P.agenda(recs, key=lambda q: q.split()[0])
    assert [i.question for i in got] == ["Where is C?", "Who wrote A?", "Who wrote B?", "When was E?"]
    assert [i.question for i in P.agenda(recs, done={P.norm("Who wrote A?")}, key=lambda q: q.split()[0])][1:] == ["Who wrote B?",
                                                                                                 "When was E?"]


# -- the voices ------------------------------------------------------------------------------------------------------
def test_the_first_certified_try_ends_the_item_and_is_logged(tmp_path, monkeypatch):
    monkeypatch.setenv("CB_ASK_BUDGET", "6")
    sampler = Sampler(["plan 1", "plan 1", "plan 2", "plan 3"])
    loop = Loop(lambda q, plan: GOOD if plan == "plan 2" else bad(), Emitter(sampler))
    pr = P.Practice(loop, k=8, log_path=tmp_path / "practice.jsonl", dialogue_path=tmp_path / "inner.jsonl")
    run(pr, day({"question": "What is the capital of France?"}))
    assert [s["plan"] for s in loop.seen] == ["served plan", "plan 1", "plan 2"]          # plan 3 never walked
    assert sampler.asked == [("What is the capital of France?", 8)]
    assert all(s["budget"] is None and s["mode"] == "direct" and s["history_path"] is None for s in loop.seen)
    assert loop.history == ["a turn"] and loop.calls == {"asked": 7}                    # the served loop untouched
    item = pr.log[-1]
    assert item["certified"] == {"voice": "samples", "asked": "What is the capital of France?"}
    assert [(t["voice"], t["verified"]) for t in item["tries"]] == [("loop", False), ("samples", False),
                                                                    ("samples", True)]
    inner = [json.loads(x) for x in (tmp_path / "inner.jsonl").read_text().splitlines()]
    assert len(inner) == 1 and inner[0]["certified"]["voice"] == "samples" and len(inner[0]["tries"]) == 3
    lines = [json.loads(x) for x in (tmp_path / "practice.jsonl").read_text().splitlines()]
    assert len(lines) == 1 and lines[0]["practice"] == {"item": "r0", "voice": "samples"} and lines[0]["verified"]
    m = pr.mistakes.problems[P.norm("What is the capital of France?")]
    assert m.attempts == 2 and m.right is None


def test_rewordings_are_asked_after_the_question_and_the_critic_is_the_gate_alone():
    said = []
    loop = Loop(lambda q, plan: GOOD if q == "Which city is France's capital?" else
                {"verified": False, "answer": "Lyon", "reason": "value_check"})       # an unverified answer is no pass
    pr = P.Practice(loop, k=0, reword=lambda q: said.append(q) or [q, "Which city is France's capital?"])
    run(pr, day({"question": "Capital of France?"}))
    assert [s["q"] for s in loop.seen] == ["Capital of France?", "Which city is France's capital?"]
    assert said == ["Capital of France?"] and pr.log[-1]["certified"]["asked"] == "Which city is France's capital?"


def test_nothing_certified_leaves_only_mistakes_and_the_item_is_done(tmp_path):
    pr = P.Practice(Loop(lambda q, plan: bad("unknown_relation")), k=0, log_path=tmp_path / "p.jsonl")
    run(pr, day({"question": "Who?"}))
    assert pr.log[-1]["certified"] is None and not (tmp_path / "p.jsonl").exists()
    assert pr.mistakes.problems[P.norm("Who?")].wrong == {"unknown_relation": "unknown_relation"}
    assert list(pr.work(day({"question": "Who?"}))) == []                                # practised: not again


def test_the_math_voice_runs_only_with_the_helper_on(monkeypatch):
    calls = []
    monkeypatch.setattr("cubbyllm.reasoning.math_turn.answer",
                        lambda q: calls.append(q) or {"ok": True, "kind": "solve", "answer": "x = 2", "all": True})
    loop = Loop(lambda q, plan: bad())
    monkeypatch.delenv("CB_MATH_HELPER", raising=False)
    pr = P.Practice(loop, k=0)
    run(pr, day({"question": "Solve x + 1 = 3"}))
    assert calls == [] and pr.log[-1]["certified"] is None
    monkeypatch.setenv("CB_MATH_HELPER", "1")
    pr = P.Practice(loop, k=0)
    run(pr, day({"question": "Solve x + 1 = 3"}))
    assert calls == ["Solve x + 1 = 3"] and pr.log[-1]["certified"]["voice"] == "math"


def test_the_talk_seats_rewordings_keep_only_new_questions():
    class Talk:
        def emit_samples(self, prompt, n, max_new_tokens=48):
            return ["Capital of France?", "What is  France's capital?", "Paris.", "What is France's capital?"]
    assert P.reword_with(Talk())("capital of france?") == ["What is France's capital?"]
    assert P.reword_with(object()) is None


# -- in a nap --------------------------------------------------------------------------------------------------------
def test_a_turn_stops_practice_between_tries_and_the_next_nap_takes_it_up(tmp_path):
    nap = None

    def answer(q, plan):
        if q == "Q1?" and nap.turns == 0:
            nap.touch()                                  # a turn arrives while Q1's first try runs
        return bad()
    loop = Loop(answer)
    pr = P.Practice(loop, k=0)
    recs = day({"question": "Q1?"}, {"question": "Q2?"})
    nap = N.Napper(work=lambda: pr.work(recs), idle=0.0, lock=tmp_path / "card.lock")
    assert nap.poll() == "nap" and nap.log[-1]["ended"] == "stopped by a turn" and nap.log[-1]["steps"] == 1
    assert [s["q"] for s in loop.seen] == ["Q1?"] and pr.done == set()
    assert nap.poll() == "nap" and nap.log[-1]["ended"] == "done"
    assert [s["q"] for s in loop.seen] == ["Q1?", "Q1?", "Q2?"] and pr.done == {P.norm("Q1?"), P.norm("Q2?")}
    assert card_lock.held_by(tmp_path / "card.lock") is None


def test_the_served_programs_seat_samples_through_its_slots():
    """As served (``cubby_serve/build.py``), the programs seat is a `SlotEmitter` around the 450M's emitter: practice
    reaches its samples through the slots, so a sample is annotated, checked and filled as one emit is."""
    from cubbyllm.emit.talk import ContextualEmitter
    from cubbyllm.reasoning.slots import SlotEmitter, SpanIndex
    inner = Sampler(['bind frame, SEED, "$E1";', 'bind frame, SEED, "Paris";'])
    served = ContextualEmitter({"programs": SlotEmitter(inner, SpanIndex(["Paris"]))})
    got = P.seat(served, "programs").emit_samples("Where is Paris?", 2)
    assert inner.asked == [("Where is [E1: Paris]?", 2)] and got == ['bind frame, SEED, "Paris";']
