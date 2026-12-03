"""Order 0093's read, its card-free part: the report counts what the gate reads (news answered with a kept claim,
"could not confirm", evergreen questions sent to the web and changed, searches and pages spent, the median time) and
writes the hand-check sheet beside the rows, untracked."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import exp_0093_read as R  # noqa: E402

KEPT = [{"names": ["SpaceX", "FCC"], "numbers": ["1000000"], "witnesses": 2}]


def test_the_report_counts_the_gates_lines(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "LOGS", tmp_path)
    monkeypatch.setattr(R, "ROWS", tmp_path / "_rows.jsonl")
    rows = [{"head": {"date": "2026-12-03", "n": 4}},
            {"id": "n1", "kind": "news", "q": "a", "facts": ["x"], "s": 4.0, "spent": {"search": 1, "page": 3},
             "routed": True, "reply": "As of ...", "report": {"how": "talk seat", "kept": KEPT, "held_n": 2}},
            {"id": "n2", "kind": "news", "q": "b", "facts": ["y"], "s": 6.0, "spent": {"search": 1, "page": 5},
             "routed": True, "reply": "I couldn't confirm", "report": {"how": "not confirmed", "kept": [], "held_n": 1}},
            {"id": "e1", "kind": "evergreen", "q": "c", "s": 1.0, "spent": {"search": 0, "page": 0}, "routed": False,
             "unchanged": True},
            {"id": "e2", "kind": "evergreen", "q": "d", "s": 2.0, "spent": {"search": 1, "page": 2}, "routed": True,
             "unchanged": False}]
    R.ROWS.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    rep = R.report(None)
    assert rep["news"]["with_a_kept_claim"] == 1 and rep["news"]["share_with_a_kept_claim"] == 0.5
    assert rep["news"]["could_not_confirm"] == 1 and rep["news"]["kept_claims"] == 1 and rep["news"]["held_claims"] == 3
    assert rep["news"]["said_by"] == {"talk seat": 1, "own words": 0, "not confirmed": 1}
    assert rep["evergreen"] == {"n": 2, "sent_to_the_web": 1, "answers_unchanged": 1, "changed": ["e2"]}
    assert rep["brave_calls"] == 3 and rep["pages_fetched"] == 10 and rep["median_s"] == 3.0
    assert (tmp_path / "exp_0093_read_2026-12-03.json").exists()
    sheet = (tmp_path / "_exp_0093_check.md").read_text(encoding="utf-8")
    assert "## n1: a" in sheet and "names ['SpaceX', 'FCC']" in sheet and "e1" not in sheet
