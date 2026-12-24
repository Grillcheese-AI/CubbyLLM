"""Order 0084 is closed, killed (Cowork, 2026-12-24): ``CB_SEAT_RETRY`` and ``cubbyllm.reasoning.seat_retry`` left the
code; the experiment runs at ``13ccddc1``, the last commit that has them.

Pinned: the ask loop's record for a refused plan is the one the flag's off path gave before the hook left (captured at
``13ccddc1``), whatever ``CB_SEAT_RETRY`` says now, and the seat is asked once and never sampled.
"""
from __future__ import annotations

import importlib
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from test_ask import STORE  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource, LookupStore  # noqa: E402

Q = "What is the capital of the country of citizenship of Jean?"
RIGHT = ("jean", ["country of citizenship", "capital"])
WRONG = ("jean", ["capital"])                    # covers too little: the gate refuses it
VOLATILE = ("wall_s", "ts", "id", "hash", "graph")
# the steady record of `ask(Q)` with the flag off, at 13ccddc1 (before the hook left)
BEFORE = {"aliased": [], "answer": None, "branches": None, "chose": None, "clarify": None, "entities": [],
          "learned": [], "plan": ["capital"], "question": Q, "reason": "plan_does_not_cover_question",
          "refused": {"covers": False, "paraphrased": [], "tail_relation": "capital", "unknown_relations": []},
          "seed": "jean", "snapped": None, "trace": [], "verified": False}


def program(plan) -> str:
    seed, rels = plan
    lines = [f'    bind frame, SEED, "{seed}";'] + [f'    bind frame, HOP{i + 1}, "{r}";' for i, r in enumerate(rels)]
    return "function plan(): str {\n" + "\n".join(lines) + "\n    return recover(frame, SEED);\n}\n"


class Seat:
    """The first plan is WRONG; a sample would be RIGHT; every call is kept."""

    def __init__(self):
        self.emits, self.sampled = [], []

    def emit(self, prompt, max_new_tokens=300, **kw):
        self.emits.append(prompt)
        return program(WRONG)

    def emit_samples(self, prompt, n, max_new_tokens=96, **kw):
        self.sampled.append(prompt)
        return [program(RIGHT)]


@pytest.mark.parametrize("flag", [None, "off", "sample", "feedback"])
def test_the_record_is_the_off_path_s_and_the_seat_is_asked_once(monkeypatch, flag):
    if flag is None:
        monkeypatch.delenv("CB_SEAT_RETRY", raising=False)
    else:
        monkeypatch.setenv("CB_SEAT_RETRY", flag)
    seat = Seat()
    rec = AskLoop(seat, world=LookupStore(list(STORE)), source=DictSource({}), lexicon=False,
                  run_fn=faithful_vm([])).ask(Q)
    assert {k: v for k, v in rec.items() if k not in VOLATILE} == BEFORE
    assert len(seat.emits) == 1 and seat.sampled == []


def test_the_module_is_gone():
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("cubbyllm.reasoning.seat_retry")
