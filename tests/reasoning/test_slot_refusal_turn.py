"""A program the slot check refuses (an unknown slot, a copied literal) is a refused task on the brain's reasoning
path, never an exception out of the turn (found in order 0120's read, 2026-12-12: "unknown slot $E6, $E7, $E8"
crashed the harness's turn). Pinned: the task does not speak, says why, and the VM is never run."""
from __future__ import annotations

from cubbyllm.brain_reasoning import ReasoningCortex
from cubbyllm.reasoning.slots import SlotRefused


class _Refusing:
    def emit(self, prompt, **kw):
        raise SlotRefused("unknown slot $E6, $E7, $E8")


def test_a_refused_program_is_a_refused_task(monkeypatch):
    from cubbyllm.bridges import cubelang_client as cc

    def boom(*a, **k):
        raise AssertionError("the VM ran a refused program")
    monkeypatch.setattr(cc, "run_program_proto", boom)
    seen = []
    task = ReasoningCortex(_Refusing()).task_answer("hello there", lambda q, k: [], trace=lambda kind, **d: seen.append((kind, d)),
                                                    allow_flat=False)
    assert task["speak_ok"] is False and task["vm_answer"] is None
    assert task["vm_error"] == "plan_wants_a_name_not_in_the_question"   # order 0165: named for what happened, no slot
    assert ("emit", {"chars": 0, "ok": False, "refused": "plan_wants_a_name_not_in_the_question"}) in seen
