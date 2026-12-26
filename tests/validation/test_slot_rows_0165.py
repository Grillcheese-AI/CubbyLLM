"""tests/validation/test_slot_rows_0165.py -- 0165 item 0's count: a read's last row per id, dated reads only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import slot_rows_0165 as S  # noqa: E402

__wiring__ = "TEST"
SLOT = {"answer": None, "reason": "emit_error: unknown slot $N1"}


def _read(path: Path, rows) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_counts_the_last_row_per_id_in_dated_reads(tmp_path):
    _read(tmp_path / "acc0164_served_2026-12-26.jsonl", [
        {"id": "dod_poss_000", "text": "What is A's date of death?", "rec": SLOT},
        {"id": "dod_poss_001", "text": "What is B's date of death?", "rec": SLOT},
        {"id": "dod_poss_001", "text": "What is B's date of death?", "rec": {"answer": "1999", "reason": None}},
        {"id": "dob_000", "text": "What is C's birthday?", "rec": {"answer": "1950", "reason": None}}])
    _read(tmp_path / "acc0164_served_2026-12-26.history.jsonl", [{"id": "x", "rec": SLOT}])     # not a row file
    _read(tmp_path / "acc0150_served_2026-12-23.jsonl", [{"id": "old_000", "text": "Q", "rec": SLOT}])  # before
    _read(tmp_path / "reg0164_2026-12-26.jsonl", [{"id": "dod_poss_000", "text": "What is A's date of death?",
                                                   "rec": {"answer": None, "reason": "no_plan"}}])
    got = S.scan([tmp_path], texts=True)
    assert (got["reads"], got["rows"], got["slot_rows"], got["reads_with_slot_rows"]) == (2, 4, 1, 1)
    assert got["by_family_and_slot"] == [{"family": "dod_poss", "slot": "$N1", "rows": 1,
                                          "texts": ["What is A's date of death?"]}]
    assert (got["slot_questions"], got["slot_in_every_read"]) == (1, 0)
    assert got["by_question"] == {"What is A's date of death?": {"slot": 1, "no_plan": 1}}
    assert "texts" not in S.scan([tmp_path])["by_family_and_slot"][0]
