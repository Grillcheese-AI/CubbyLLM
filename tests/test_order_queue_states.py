"""tests/test_order_queue_states.py -- the queue reads an order's status words as the README's states.

A Verdict's closing words ("closed as read, not passed", "closed, killed", "passed (...)", "read, not passed") are
done; a claimed order whose status goes on after a comma ("in progress, step 1's ...") is in progress. Before
2026-12-26 both fell through to open (0147, 0154, 0155, 0156, 0160 and 0131 were listed as open).
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("order_queue_0147", ROOT / "tools" / "order_queue.py")
q = importlib.util.module_from_spec(_SPEC)              # loaded from its file: sys.path is never touched (the suite
_SPEC.loader.exec_module(q)                             # lock's guard, test_suite_lock_0144, forbids it)

__wiring__ = "TEST"


def test_a_verdicts_closing_words_are_done():
    for raw in ("closed as read, not passed (two lines missed); 0 wrong, no kill; taker: Code A",
                "closed, killed (Cowork, 2026-12-24: bench 3 is read)",
                "passed (every line held on the fresh 206); taker: Code C",
                "read, not passed, no kill (Verdict 2026-12-25, 20:12); taker: Code C",
                "done (Cowork, 2026-12-20)"):
        assert q._norm_state(raw) == "done", raw


def test_a_status_that_goes_on_after_a_comma_keeps_its_state():
    assert q._norm_state("in progress, step 1's second redo (Code B, 2026-12-16)") == "in_progress"
    assert q._norm_state("in progress (Code A, 2026-12-23); taker: Code A") == "in_progress"
    assert q._norm_state("review; pushed on agent-c") == "review"
    assert q._norm_state("blocked: waits on Nick's G: answer") == "blocked"


def test_approved_is_open_and_unknown_words_stay_open():
    assert q._norm_state("approved (step 2 opened by Nick, 2026-12-09)") == "open"
    assert q._norm_state("open; taker: Code C") == "open"
    assert q._norm_state("step 1 done (Cowork, 2026-12-11)") == "open"
