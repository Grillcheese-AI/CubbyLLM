"""Order 0092, addendum 2's read, its card-free part: a reply's checks (the sheet's, 0079's length check, an end
mid-sentence) and the report's gate lines from rows (the early arm against today's)."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

import exp_0092_talkcap as R  # noqa: E402


def test_a_replys_checks():
    ok = R.checks("Sounds lovely. What did you cook?", "I made dinner.", [], {})
    assert ok == {"words": 6, "sheet": None, "too_long": None, "mid_sentence": False}
    cut = R.checks("I love that and the way it", "hi", [], {})
    assert cut["mid_sentence"]
    long = R.checks(" ".join(["word"] * 35) + ".", "hi", [], {})
    assert long["too_long"] and not R.checks(" ".join(["word"] * 35) + ".", "Why is that?", [], {})["too_long"]


def _row(c, j, s, reply, sec, steps, mid=False, larger=None):
    return {"conv": c, "turn": j, "setting": s, "user": "u", "reply": reply, "cortex": "talk", "kind": "chat", "s": sec,
            "times": {"decode:talk": {"s": sec / 2, "steps": steps, "rows": 4, "n": 1}},
            "draws": {"cap": 64, "larger": larger}, "tokens": 7,
            "checks": {"words": 5, "sheet": None, "too_long": None, "mid_sentence": mid}}


def test_the_report_reads_the_gate(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "rows_file", lambda arm: tmp_path / f"_{arm}.rows.jsonl")
    monkeypatch.setattr(R, "LOGS", tmp_path)
    rows = [{"head": {"date": "2026-12-04"}}]
    for c in range(2):
        for j in range(3):
            rows += [_row(c, j, "today", f"r{c}{j}", 4.5, 200), _row(c, j, "cap", f"r{c}{j}", 2.0, 64),
                     _row(c, j, "early", f"r{c}{j}" if j else "other", 1.2, 30, larger=160 if j == 2 else None),
                     _row(c, j, "one", "x", 0.9, 25)]
    R.rows_file("talkcap").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    rep = R.report(None)
    e = rep["early"]
    assert e["talk"] == 6 and e["talk_median_s"] == 1.2 and e["steps_median"] == 30 and e["larger_cap"] == 2
    assert e["same_reply_as_today"] == 4 and e["pass_all_checks"] == 6 and rep["cap"]["same_reply_as_today"] == 6
    assert rep["gate"] == {"talk_median_s<=1.5": True, "talk_p90_s<=3": True, "passes_at_most_1_fewer": True,
                           "no_mid_sentence": True, "kill": False}
    assert rep["tokens_a_word"] == {"today": 1.4, "30 words in tokens": 42.0, "fits_64": True,
                                    "90 words in tokens": 126.0, "fits_160": True}
    assert (tmp_path / "exp_0092_talkcap_2026-12-04.json").exists()
