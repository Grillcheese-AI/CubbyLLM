"""tests/validation/test_reask_0165.py -- probe (c)'s way (i): a sum over a table without $N is asked again under HEAD."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import reask_0165 as P  # noqa: E402
from cubbyllm.reasoning.slots import NameIndex, SlotEmitter, SlotRefused  # noqa: E402

__wiring__ = "TEST"
SUM = "create s0 : quantity;   # step 0: $E1 - $N1\nassign s0 = $E1;\nsub s0, $N1;\n"
TAIL = ' "$E1";\n        bind frame, HOP1, "date of death";\n        return recover(frame, SEED);\n    }\n}\n'


class Seat:
    name = "made"

    def __init__(self, first=SUM, second=TAIL):
        self.first, self.second, self.calls = first, second, []

    def emit(self, prompt, max_new_tokens=300, prefix="", **kw):
        self.calls.append(prefix)
        return prefix + (self.second if prefix else self.first)


def _seat(inner, names=("Danny Kay",)):
    s = SlotEmitter(inner, NameIndex(list(names)))
    log = []
    P.install(s, log)
    return s, log


def test_a_sum_without_a_number_is_asked_again_as_a_lookup(monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    inner = Seat()
    s, log = _seat(inner)
    out = s.emit("What is the date of death of Danny Kay?", max_new_tokens=300)
    assert inner.calls == ["", P.HEAD] and out.startswith(P.HEAD) and '"Danny Kay"' in out
    assert log[0]["family"] == "arithmetic" and log[0]["reasked"] and log[0]["second_family"] == "lookup"
    assert log[0]["first_reason"] == "unknown slot $N1" and not log[0]["has_n"] and log[0]["e_spans"] == 1


def test_a_lookup_or_a_sum_with_its_number_is_left_as_it_was(monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    inner = Seat(first='use vsa;\nbind frame, SEED, "$E1";\n')
    s, log = _seat(inner)
    assert s.emit("What is the date of death of Danny Kay?") == 'use vsa;\nbind frame, SEED, "Danny Kay";\n'
    inner2 = Seat()
    s2, log2 = _seat(inner2)
    assert "4" in s2.emit("What is Danny Kay plus 4?") and inner2.calls == [""] and log2[0]["has_n"]
    assert "reasked" not in log[0] and "reasked" not in log2[0]


def test_a_second_program_that_still_names_no_slot_it_has_is_refused(monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    s, log = _seat(Seat(second=' "$E3";\n'))
    with pytest.raises(SlotRefused, match=r"\$E3"):
        s.emit("What is the date of death of Danny Kay?")
    assert log[0]["second_reason"] and s.last["raw"].startswith(P.HEAD)


def test_the_seed_is_named_by_the_slot_the_program_bound():
    e = {"spans": [["$E1", "Danny Kay"], ["$E2", "Kay"]], "second": P.HEAD + ' "$E2";\n'}
    assert P.seed_bound(e, {"subj": "Danny Kay"}) == "a fragment"
    assert P.seed_bound({**e, "second": P.HEAD + ' "$E1";'}, {"subj": "Danny Kay"}) == "the whole subject"
    assert P.seed_bound({**e, "second": P.HEAD + ' "born";'}, {"subj": "Danny Kay"}) == "a word"
    assert P.seed_bound({**e, "second": "use vsa;"}, {"subj": "Danny Kay"}) == "nothing"
    assert not P.HEAD.endswith('"')


def test_a_row_with_no_truth_is_right_only_when_refused():
    assert P.no_truth({"truth": None}, {"answer": None}) == {"item": "no item", "answer": "refused", "certified_wrong": False}
    got = P.no_truth({"truth": None}, {"answer": "Monkton", "verified": True})
    assert got["answer"] == "wrong" and got["certified_wrong"]
