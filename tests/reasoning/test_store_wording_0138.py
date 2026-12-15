"""Order 0138 (CB_STORE_WORDING=1): a grounded answer is spoken in the store's own wording. Pinned on the brain's
reasoning path (a fake emitter, the VM stubbed, no network): the two cut parentheses of 0137's read spoken whole and
the VM's string kept beside them; a string that differs by more than punctuation, case or spacing left alone; an
unspoken answer left alone; off, the task is what it was (no new key). The rule itself in English and French."""
from __future__ import annotations

import pytest

from cubbyllm.brain_reasoning import PROGRAM_PREFIX, ReasoningCortex
from cubbyllm.reasoning import store_wording as W


class _Emitter:
    def emit(self, prompt, **kw):
        return PROGRAM_PREFIX + '        return "x";\n    }\n}\n'


def _task(monkeypatch, question, facts, vm, flag):
    from cubbyllm.bridges import cubelang_client as cc
    monkeypatch.setattr(cc, "run_program_proto", lambda program, fn=None, exe=None: {"result": vm})
    if flag:
        monkeypatch.setenv(W.FLAG, "1")
    else:
        monkeypatch.delenv(W.FLAG, raising=False)
    seen = []
    task = ReasoningCortex(_Emitter()).task_answer(question, lambda q, k: [(0.95, f) for f in facts][:k],
                                                   trace=lambda kind, **d: seen.append(kind), allow_flat=True)
    return task, seen


CLAUDIA = ("what is the given name of Claudia Franco Walsh?",
           ["Claudia (first name) is the given name of Claudia Franco Walsh",
            "United States is the country of citizenship of Claudia Franco Walsh"], "Claudia (first name")
OTTO = ("what is the family name of Otto Bremer?", ["Otto (last name) is the family name of Otto Bremer"],
        "Otto (last name")


@pytest.mark.parametrize("case,whole", [(CLAUDIA, "Claudia (first name)"), (OTTO, "Otto (last name)")])
def test_the_two_cut_parentheses_are_spoken_whole(monkeypatch, case, whole):
    q, facts, vm = case
    task, seen = _task(monkeypatch, q, facts, vm, flag=True)
    assert task["speak_ok"] and task["vm_answer"] == whole and task["vm_string"] == vm
    assert "store_wording" in seen


@pytest.mark.parametrize("case", [CLAUDIA, OTTO])
def test_off_the_task_is_what_it_was(monkeypatch, case):
    q, facts, vm = case
    task, seen = _task(monkeypatch, q, facts, vm, flag=False)
    assert task["speak_ok"] and task["vm_answer"] == vm and "vm_string" not in task and "store_wording" not in seen


def test_more_than_punctuation_is_left_alone(monkeypatch):
    q = "what is the capital of Netherlands?"
    task, _ = _task(monkeypatch, q, ["Hague is the capital of Netherlands"], "The Hague", flag=True)
    assert task["speak_ok"] and task["vm_answer"] == "The Hague" and "vm_string" not in task


def test_an_answer_already_in_the_stores_wording_is_left_alone(monkeypatch):
    q, facts, _ = CLAUDIA
    task, seen = _task(monkeypatch, q, facts, "Claudia (first name)", flag=True)
    assert task["vm_answer"] == "Claudia (first name)" and "vm_string" not in task and "store_wording" not in seen


def test_an_unspoken_answer_is_left_alone(monkeypatch):
    q, facts, vm = CLAUDIA
    task, _ = _task(monkeypatch, q, ["Claudia (first name) is the award of Someone Else"], vm, flag=True)
    assert not task["speak_ok"] and task["vm_answer"] == vm and "vm_string" not in task


def test_the_rule_in_english_and_french():
    assert W.wording("Claudia (first name", ["Claudia (first name)"]) == "Claudia (first name)"
    assert W.wording("paris", ["Paris"]) == "Paris"
    assert W.wording("New  York City", ["New York City"]) == "New York City"
    assert W.wording("Jean-Paul (prénom", ["Jean-Paul (prénom)"]) == "Jean-Paul (prénom)"
    assert W.wording("élodie", ["Élodie"]) == "Élodie"
    assert W.wording("Elodie", ["Élodie"]) is None                   # an accent is not punctuation
    assert W.wording("The Hague", ["Hague"]) is None                 # nor an article
    assert W.wording("paris", ["Paris", "PARIS"]) is None            # two wordings: the VM's string stays
    assert W.wording("Paris", ["Paris", "PARIS"]) is None            # already one fact's own wording
    assert W.wording(None, ["Paris"]) is None


def test_the_flag_is_read_at_each_call(monkeypatch):
    monkeypatch.delenv(W.FLAG, raising=False)
    assert not W.on()
    monkeypatch.setenv(W.FLAG, "1")
    assert W.on()


def test_the_ask_loop_never_loads_the_changed_path():
    """0054's arm-C records come from the ask loop (validation/system_eval/run_c.py): it never imports the brain's
    reasoning cortex or this rule, so their replies are the same on and off by construction."""
    import subprocess
    import sys
    code = ("import sys; import cubbyllm.reasoning.ask, cubbyllm.reasoning.pipeline, cubbyllm.reasoning.skills; "
            "print(any(m in sys.modules for m in ('cubbyllm.brain_reasoning', 'cubbyllm.reasoning.store_wording')))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"
