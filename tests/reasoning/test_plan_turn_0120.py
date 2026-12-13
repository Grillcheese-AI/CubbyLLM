"""Pins for cubbyllm/reasoning/plan_turn.py (order 0120's `plans`): 0078's vote over k lockstep tries, each step run in
the VM; agreeing tries cost one VM run a step; the vote settles as soon as it is decided; a refusal is never a guess.
And the harness charges the samples' tokens to the frame."""
from __future__ import annotations

import types

import pytest

from cubbyllm.reasoning import plan_turn as PT
from cubbyllm.reasoning import step_loop as sl
from cubbyllm.reasoning import think_route as TR
from tests.reasoning.test_step_loop import QUESTION, REC, py_vm

ROWS = sl.recut(REC)                                   # the gold steps: 154, 924, 1109, then the stop on $S3
WRONG = "        create s1 : quantity;   # step 1: $S1 + $N3\n        assign s1 = $S1;\n        add s1, $N3;\n"


class Seat:
    """Every row the gold step for its prompt (a prompt off the gold path: the next gold step's text); at step 1 the
    first ``bad`` rows are ``at_one`` instead."""

    def __init__(self, bad=0, at_one=WRONG):
        self.bad, self.at_one, self.calls = bad, at_one, []

    def emit_samples(self, prompt, n, max_new_tokens=96, temperature=0.7, top_k=40, seed=None):
        self.calls.append(n)
        i = next((i for i, r in enumerate(ROWS) if r["prompt"] == prompt), None)
        gold = ROWS[i]["program"] if i is not None else ROWS[-1]["program"]
        if i == 1:
            return [self.at_one] * min(self.bad, n) + [gold] * max(0, n - self.bad)
        return [gold] * n


def counted():
    runs = []

    def vm(program):
        runs.append(program)
        return py_vm(program)
    return vm, runs


def test_agreeing_tries_speak_and_cost_one_vm_run_a_step():
    vm, runs = counted()
    got = PT.solve(QUESTION, Seat(), k=8, m=8, vm=vm)
    assert got["answer"] == 1109 and got["why"] is None and got["votes"] == 8
    assert len(runs) == 3 == got["vm_runs"]            # 3 steps, each run once for all 8 tries
    assert got["values"] == ["1109"] * 8 and got["samples"] == 32


def test_one_refused_try_under_a_unanimous_vote_refuses_at_once():
    vm, runs = counted()
    got = PT.solve(QUESTION, Seat(bad=1, at_one="hello"), k=8, m=8, vm=vm)
    assert got["answer"] is None and got["why"] == "too few agree" and got["settled_early"] == "refuse"
    assert got["samples"] == 16 and len(runs) == 2    # stopped after step 1: no value can reach 8


def test_seven_of_eight_speak_at_m_seven_and_a_disagreement_is_not_a_vote():
    got = PT.solve(QUESTION, Seat(bad=1), k=8, m=7, vm=py_vm)
    assert got["answer"] == 1109 and got["votes"] == 7
    assert sorted(set(got["values"]) - {"1109"}) != []          # the wrong try landed elsewhere (or not at all)
    got = PT.solve(QUESTION, Seat(bad=2), k=8, m=7, vm=py_vm)
    assert got["answer"] is None and got["why"] == "too few agree"


def test_k_and_m_from_the_environment(monkeypatch):
    monkeypatch.delenv("CB_PLANS_K", raising=False)
    monkeypatch.delenv("CB_PLANS_M", raising=False)
    assert PT.k_m() == (8, 8)
    monkeypatch.setenv("CB_PLANS_M", "7")
    assert PT.k_m() == (8, 7)
    monkeypatch.setenv("CB_PLANS_M", "9")
    with pytest.raises(ValueError):
        PT.k_m()


def test_a_seat_without_samples_refuses():
    brain = types.SimpleNamespace(emitter=types.SimpleNamespace(inner=types.SimpleNamespace(emit=lambda *a, **k: "")))
    got = PT.answer(brain, QUESTION)
    assert got["speak_ok"] is False and got["vm_answer"] is None


def test_the_plans_route_needs_quantities_and_reads_as_plans():
    assert PT.has_quantities(QUESTION) and not PT.has_quantities("tell me about your day")
    assert TR.item_route(None, "plans", "tell me about your day", {"cortex": "talk"}) == (None, "no quantities to work with")
    route, why = TR.item_route(None, "plans", QUESTION, {"cortex": "talk"})
    assert route["cortex"] == "reasoning" and route["plan"] is True and TR.thalamus_item(route) == "plans"
    assert "plans" in TR.served()


def test_the_harness_charges_every_sampled_row(monkeypatch):
    from cubby_serve import harness_doors as HD

    class Budget:
        def __init__(self, left):
            self.left, self.spent = left, 0

        def remaining(self, what):
            return self.left - self.spent

        def spend(self, what, n=1):
            if self.spent + n > self.left:
                raise RuntimeError("exhausted")
            self.spent += n

    frame = types.SimpleNamespace(budget=Budget(100))
    monkeypatch.setattr(HD, "current_frame", lambda: frame)
    seat = types.SimpleNamespace(emit_samples=lambda prompt, n, max_new_tokens=96, **kw: ["x" * 400] * n)
    HD.gate_samples(seat)
    rows = seat.emit_samples("p", 4, max_new_tokens=96)
    assert len(rows) == 4 and frame.budget.spent == 4 * 25    # each row capped to an equal share: 100 // 4
    with pytest.raises(RuntimeError):
        seat.emit_samples("p", 4)                              # nothing left: refused before the model runs


def test_the_programs_seat_is_found_under_the_served_wrappers():
    """The served emitter is ContextualEmitter({"programs": SlotEmitter(seat), "talk": ...}) (cubby_serve/build.py)."""
    from cubbyllm.emit.talk import ContextualEmitter
    from cubbyllm.reasoning.slots import SlotEmitter
    seat = Seat()
    seat.emit = lambda *a, **k: ""
    served = ContextualEmitter({"programs": SlotEmitter(seat), "talk": types.SimpleNamespace(emit=lambda *a, **k: "")})
    assert PT.programs_seat(served) is seat and PT.programs_seat(SlotEmitter(seat)) is seat
    assert PT.programs_seat(types.SimpleNamespace(emit=lambda *a, **k: "")) is None
