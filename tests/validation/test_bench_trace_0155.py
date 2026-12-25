"""Order 0155, from 0158's read: a turn where no placement runs writes no placement trace. The bench used to copy
``place_subject.LAST`` whatever the turn did, so a turn the everyday restate took (no placement) carried the previous
turn's placed name, and 0158's tenth class counted 10 English rows as placed that were not."""
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(ROOT / "validation") not in sys.path:
    sys.path.insert(0, str(ROOT / "validation"))

import bench_loop_wrongs_0150 as B  # noqa: E402
from cubbyllm.reasoning import place_subject  # noqa: E402


def test_a_turn_with_no_placement_writes_only_its_cost():
    ps = types.SimpleNamespace(LAST={"placed": ["Pierre Karleskind"], "how": "runs", "question": "an earlier turn"},
                               TOTAL={"placements": 4, "calls": 9, "ms": 12.0})
    trace = B.placement_trace(ps, dict(ps.TOTAL))
    assert trace == {"turn_placements": 0, "turn_calls": 0, "turn_ms": 0.0}
    assert "placed" not in trace and "question" not in trace


def test_a_turn_that_placed_writes_its_record(monkeypatch):
    monkeypatch.setenv("CB_PLACE_SUBJECT", "1")
    p0 = dict(place_subject.TOTAL)
    place_subject.place("What was the place of birth of Victor Hugo?", [], None)
    trace = B.placement_trace(place_subject, p0)
    assert trace["turn_placements"] == 1 and trace["question"] == "What was the place of birth of Victor Hugo?"
    p1 = dict(place_subject.TOTAL)                       # the next turn places nothing: the record above is not its own
    later = B.placement_trace(place_subject, p1)
    assert later["turn_placements"] == 0 and "placed" not in later and "question" not in later
