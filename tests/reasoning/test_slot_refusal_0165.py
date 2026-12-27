"""Order 0165, item 2 (no flag; Cowork 2026-12-26 16:06): a program the slot check refuses is a refusal named for
what happened, and no record names an internal slot.

The made cases are the failing wordings' shape (probe (b)): the seat writes the sum ``assign s0 = $E1; sub s0, $N1;``
on a question that holds no number. Each runs on a store that holds the fact and on one that does not; both refuse,
since the seat's program is the same either way. The answering is the seat's curriculum (another order)."""
from __future__ import annotations

import json
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import slot_refusal as R  # noqa: E402
from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from cubbyllm.reasoning.slots import NameIndex, SlotEmitter, SlotRefused  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource, LookupStore  # noqa: E402

SUM = "create s0 : quantity;\nassign s0 = $E1;\nsub s0, $N1;\n"
COPIED = 'use vsa;\nfunction plan(): str {\n    bind frame, SEED, "alan turing";\n    bind frame, HOP1, "date of death";\n}\n'
FAILING = ["What is {S}'s date of death?", "What was {S}'s date of death?", "Where did {S} pass away?",   # the 14
           "Do you know {S}'s date of birth?", "Quelle était la date de naissance de {S} ?",           # wordings
           "Quelle était la date de décès de {S} ?", "Quel était le lieu de naissance de {S} ?",       # of the 69
           "Quel était le lieu de décès de {S} ?", "Quand est décédé {S} ?",                          # slot rows
           "Quelle est la date de décès de {S} ?", "Quelle date de naissance donnes-tu pour {S} ?",   # (item 0,
           "Dans quelle ville est né {S} ?", "Où est-ce que {S} est né ?", "Où {S} est-il né ?"]      # bench rows)
WORDINGS = [w.replace("{S}", "Alan Turing") for w in FAILING]
HELD = ["1954-06-07 is the date of death of alan turing", "1912-06-23 is the date of birth of alan turing",
        "london is the place of birth of alan turing", "wilmslow is the place of death of alan turing"]


class Seat:
    def __init__(self, program):
        self.program, self.prompts = program, []

    def emit(self, prompt, max_new_tokens=300, **kw):
        self.prompts.append(prompt)
        return self.program


def loop(program, store):
    return AskLoop(SlotEmitter(Seat(program), index=NameIndex(["alan turing"])), world=LookupStore(store),
                   source=DictSource({}), lexicon=False, run_fn=faithful_vm([]))


@pytest.mark.parametrize("store", [HELD, []], ids=["held", "absent"])
@pytest.mark.parametrize("question", WORDINGS)
def test_the_sum_on_a_question_without_a_number_refuses_and_names_no_slot(question, store):
    lp = loop(SUM, store)
    rec = lp.ask(question)
    assert "[E1: " in lp.emitter.inner.prompts[0]           # the seat saw the name as a slot; no number span
    assert rec["answer"] is None and not rec["verified"]
    assert rec["reason"] == R.NUMBER
    assert not re.search(r"\$[A-Z]\d*", json.dumps(rec, default=str))


def test_a_copied_name_refuses_as_written_out():
    rec = loop(COPIED, HELD).ask("Quelle est la date de décès de Alan Turing ?")   # the span is the name alone
    assert rec["answer"] is None and rec["reason"] == R.COPIED
    assert "alan turing" not in rec["reason"]


def test_the_words():
    assert R.word("unknown slot $N1") == R.word("unknown slot $E1, $N2") == R.NUMBER
    assert R.word("unknown slot $E6, $E7, $E8") == R.NAME
    assert R.word("unknown slot $S2") == R.word("unknown slot $K1") == R.VALUE
    assert R.word("copied instead of a slot: 'x'") == R.COPIED
    assert R.word("") == R.FAILED
    assert R.reason(SlotRefused("unknown slot $N1")) == R.NUMBER
    assert R.reason(RuntimeError("seat down")) == "emit_error: seat down"   # any other error: as before
    assert not any("$" in w for w in R.WORDS)


def test_every_word_routes_as_emit_error_did():
    from cubbyllm.reasoning import sleep as S
    from cubbyllm.records import refusals as F
    from system_eval.run_c import kind
    for w in R.WORDS:
        assert S.ROUTES[w][0] == S.ROUTES["emit_error"][0] == "emitter_curriculum"
        assert F.CODE[w] == F.CODE["emit_error"] == "cubby:NoPlan"
        assert kind(w) == kind("emit_error: x") == "no_plan"
