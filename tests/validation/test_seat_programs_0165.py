"""tests/validation/test_seat_programs_0165.py -- probe (b) reads a refused program off SlotEmitter.last."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import seat_programs_0165 as P  # noqa: E402
from cubbyllm.reasoning.slots import NameIndex, SlotEmitter  # noqa: E402

__wiring__ = "TEST"
PROGRAM = 'create frame: person;\nbind frame, SEED, "$E1";\nask frame, "date of death";\nfilter frame, YEAR, $N1;\n'


class Seat:
    name = "fixed"

    def __init__(self):
        self.prompts = []

    def emit(self, prompt, max_new_tokens=300, **kw):
        self.prompts.append(prompt)
        return PROGRAM


def test_a_refused_program_and_its_lines_naming_the_missing_slot(monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    monkeypatch.delenv("CB_PLACE_SUBJECT", raising=False)
    inner = Seat()
    got = P.one(SlotEmitter(inner, NameIndex(["Danny Kay"])), "What is Danny Kay's date of death?", {})
    assert not got["ok"] and got["reason"] == "unknown slot $N1" and got["missing"] == ["$N1"]
    assert got["lines_naming_missing"] == ["filter frame, YEAR, $N1;"] and got["raw"] == PROGRAM
    assert inner.prompts == [got["annotated"]] and "[E1: Danny Kay's]" in got["annotated"]   # off: the possessive held


def test_the_flags_are_restored_after_the_call(monkeypatch):
    monkeypatch.delenv("CB_FIRST_ASK", raising=False)
    P.one(SlotEmitter(Seat(), NameIndex([])), "Where did Ann Lee pass away?", {"CB_FIRST_ASK": "1"})
    import os
    assert "CB_FIRST_ASK" not in os.environ


def test_pause_is_masters_with_or_without_card_locks_helper(tmp_path, monkeypatch):
    master, wt = tmp_path / "m", tmp_path / "wt"
    (master / ".git" / "worktrees" / "wt").mkdir(parents=True)
    wt.mkdir()
    (wt / ".git").write_text(f"gitdir: {master / '.git' / 'worktrees' / 'wt'}", encoding="utf-8")
    assert P._pause(wt) == master / "PAUSE-CARD"
    import cubbyllm.card_lock as cl
    monkeypatch.delattr(cl, "pause_path")                 # a --code checkout from before the helper
    assert P._pause(wt) == master / "PAUSE-CARD"


def test_family_and_the_summary_keep_the_kinds_apart():
    assert P.family(PROGRAM.replace("create frame: person;", "use program public;")) == "lookup"
    arith = "create s0 : quantity;   # step 0: $E1 - $N1\nassign s0 = $E1;\nsub s0, $N1;\n"
    assert P.family(arith) == "arithmetic" and P.family("ask x;") == "other"
    one = {"annotated": "x [E1: A B] y", "raw": arith, "ok": False, "reason": "unknown slot $N1", "missing": ["$N1"],
           "lines_naming_missing": ["sub s0, $N1;"]}
    rows = [{"question": "q", "kind": "plain", "off": one, "first_ask": one}]
    s = P.summary(rows, 1)
    assert s["plain"]["off"]["family"] == {"arithmetic": 1} and s["numbered"]["questions"] == 0
    assert s["plain"]["first_ask"]["family_by_e_spans"] == {"1 E": {"arithmetic": 1}}
