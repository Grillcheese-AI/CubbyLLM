"""Order 0084: a refused plan gets more tries from the programs seat (``CB_SEAT_RETRY``).

Pinned: off, the ask loop's records are what they were and the seat is asked once; a sampled plan goes through the same
walk and gate as the first, and the first certified is spoken with its try's index; a plan already disposed of is not
run again; the feedback line is the fixed one, written after the question; an ambiguity the asker must settle is not
retried; nothing certified leaves the first refusal and its plan in the record.
"""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.reasoning import seat_retry as SR  # noqa: E402
from cubbyllm.reasoning.ask import AskLoop  # noqa: E402
from cubbyllm.reasoning.planner import normalize  # noqa: E402
from test_ask import STORE  # noqa: E402
from test_pipeline_plan_refusal import faithful_vm  # noqa: E402
from test_search_learn import DictSource, LookupStore  # noqa: E402

Q = "What is the capital of the country of citizenship of Jean?"
RIGHT = ("jean", ["country of citizenship", "capital"])
WRONG = ("jean", ["capital"])                    # covers too little: the gate refuses it
VOLATILE = ("wall_s", "ts", "id", "hash", "graph")


def program(plan) -> str:
    if plan is None:
        return "no plan\n"
    seed, rels = plan
    lines = [f'    bind frame, SEED, "{seed}";'] + [f'    bind frame, HOP{i + 1}, "{r}";' for i, r in enumerate(rels)]
    return "function plan(): str {\n" + "\n".join(lines) + "\n    return recover(frame, SEED);\n}\n"


class Seat:
    """The first plan is WRONG; samples and the feedback plan are scripted; every call is kept."""

    def __init__(self, samples=(), after_feedback=None):
        self.samples, self.after_feedback = list(samples), after_feedback
        self.emits, self.sampled = [], []

    def emit(self, prompt, max_new_tokens=300, **kw):
        self.emits.append(prompt)
        return program(WRONG) if "\n" not in prompt else program(self.after_feedback)

    def emit_samples(self, prompt, n, max_new_tokens=96, **kw):
        self.sampled.append((prompt, n, kw))
        return [program(p) for p in self.samples]


def loop(seat):
    return AskLoop(seat, world=LookupStore(list(STORE)), source=DictSource({}), lexicon=False, run_fn=faithful_vm([]))


def steady(rec):
    return {k: v for k, v in rec.items() if k not in VOLATILE}


def test_the_first_plan_is_refused_by_the_gate_and_may_be_retried(monkeypatch):
    monkeypatch.delenv("CB_SEAT_RETRY", raising=False)
    rec = loop(Seat()).ask(Q)
    assert not rec["verified"] and rec["plan"] == ["capital"] and SR.retryable(rec["reason"])


def test_off_the_record_is_as_before_and_the_seat_is_asked_once(monkeypatch):
    monkeypatch.delenv("CB_SEAT_RETRY", raising=False)
    seat = Seat(samples=[RIGHT])
    want = steady(loop(Seat()).ask(Q))
    for off in ("off", "bogus"):
        monkeypatch.setenv("CB_SEAT_RETRY", off)
        assert steady(loop(seat).ask(Q)) == want and "retry" not in want
    assert len(seat.emits) == 2 and seat.sampled == []


def test_sample_walks_each_distinct_plan_through_the_same_gate_and_speaks_the_first_certified(monkeypatch):
    monkeypatch.setenv("CB_SEAT_RETRY", "sample")
    seat = Seat(samples=[WRONG, None, RIGHT, RIGHT])
    rec = loop(seat).ask(Q)
    assert rec["verified"] and normalize(rec["answer"]) == "paris" and rec["reason"] is None
    assert rec["plan"] == RIGHT[1] and rec["seed"] == "jean"
    assert rec["trace"] == ["france is the country of citizenship of jean", "paris is the capital of france"]
    r = rec["retry"]
    assert r["mode"] == "sample" and SR.retryable(r["first"]) and r["answered_by"] == 3
    assert [t["reason"] for t in r["tries"]] == ["repeat", "no_plan", None]    # the first's plan is not walked again
    (prompt, n, kw), = seat.sampled
    assert prompt == Q and n == SR.K == 4 and kw["temperature"] == 0.7 and kw["top_k"] == 40
    assert kw["seed"] == SR.question_seed(Q) == SR.question_seed("  what is the CAPITAL of the country of citizenship of jean? ")


def test_feedback_writes_the_fixed_line_after_the_question_then_one_greedy_plan(monkeypatch):
    monkeypatch.setenv("CB_SEAT_RETRY", "feedback")
    seat = Seat(after_feedback=RIGHT)
    rec = loop(seat).ask(Q)
    assert rec["verified"] and rec["retry"]["answered_by"] == 1 and seat.sampled == []
    first, again = seat.emits
    assert again == f"{first}\nRefused: {SR.FEEDBACK[rec['retry']['first']]} (relations: capital)."
    assert SR.feedback_line("plan_does_not_cover_question", ["birth date"]) == \
        "Refused: the plan does not cover the question (relations: birth date)."
    assert SR.feedback_line("contested", ["a", "b"]) == "Refused: the plan was not certified (relations: a, b)."


def test_nothing_certified_leaves_the_first_refusal_and_its_plan(monkeypatch):
    monkeypatch.delenv("CB_SEAT_RETRY", raising=False)
    want = loop(Seat()).ask(Q)
    monkeypatch.setenv("CB_SEAT_RETRY", "sample")
    rec = loop(Seat(samples=[None, ("jean", ["head of state"])])).ask(Q)
    assert not rec["verified"] and rec["reason"] == want["reason"]
    assert rec["plan"] == ["capital"] and rec["seed"] == "jean" and rec["answer"] is None
    assert rec["retry"]["answered_by"] is None and [t["reason"] is not None for t in rec["retry"]["tries"]] == [True, True]


def test_a_plan_is_disposed_of_once_and_the_first_certified_wins():
    walked = []

    def dispose(rels, seed):
        walked.append((tuple(rels), seed))
        return rels == ["b"], None if rels == ["b"] else "retrieval_exhausted", "got"
    log = []
    raws = [program(("s", ["a"])), program(("s", ["c"])), program(("S", ["C"])), program(("s", ["b"])),
            program(("s", ["d"]))]
    assert SR.first_certified(raws, (["a"], "s"), dispose, log) == (4, ["b"], "s", "got")
    assert walked == [(("c",), "s"), (("b",), "s")]                 # the first, a repeat and what follows the win: never
    assert [t["try"] for t in log] == [1, 2, 3, 4] and log[2]["reason"] == "repeat"


@pytest.mark.parametrize("reason,retry", [("plan_does_not_cover_question", True), ("retrieval_exhausted", True),
                                          ("unknown_relation", True), ("ambiguous_relation", False),
                                          ("ambiguous_hop", False), ("time_mismatch", False), (None, False)])
def test_an_ambiguity_the_asker_must_settle_is_not_retried(reason, retry):
    assert SR.retryable(reason) is retry


def test_a_seat_that_cannot_sample_proposes_nothing():
    class Greedy:
        def emit(self, prompt, **kw):
            return program(RIGHT)
    assert SR.proposals(Greedy(), Q, Q, ["capital"], "retrieval_exhausted", "sample", 96) == []
