"""Order 0132 step 2's line (H-A22), read on synthetic records: the share right tomorrow among the practised
refusals, the kill on any refusal answered wrong, the gate half as transfer; counts and times only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "validation"))
import practice_line_0132 as L  # noqa: E402


def lines(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def day(tmp_path, right_dev: int, wrong_gate: int):
    ids = [f"q{i}" for i in range(80)]
    dev = [i for i in ids if L.split_of(i) == "dev"][:20]
    gate = [i for i in ids if L.split_of(i) == "gate"][:20]
    lines(tmp_path / "items.jsonl", [{"id": i, "bench": "nq", "question": f"question {i}?", "golds": ["x"],
                                      "half": L.split_of(i)} for i in dev + gate])
    lines(tmp_path / "today.jsonl", [{"id": i, "verdict": "right" if i == dev[0] else "refused", "t_s": 1.0}
                                     for i in dev + gate])
    lines(tmp_path / "practised.jsonl", [{"id": i, "s": 10.0, "tries": 3, "voice": "samples" if n < right_dev else None}
                                         for n, i in enumerate(dev[1:])])
    lines(tmp_path / "tomorrow.jsonl",
          [{"id": i, "verdict": "right" if n - 1 < right_dev and n > 0 or n == 0 else "refused", "t_s": 1.0}
           for n, i in enumerate(dev)] +
          [{"id": i, "verdict": "unmatched" if n < wrong_gate else "refused", "t_s": 1.0} for n, i in enumerate(gate)])


@pytest.mark.parametrize("right,wrong,line", [(2, 0, True), (1, 0, False), (3, 1, False)])
def test_the_line(tmp_path, monkeypatch, right, wrong, line):
    monkeypatch.setattr(L, "OUT", tmp_path)
    day(tmp_path, right, wrong)
    res = L.read(str(tmp_path / "out.json"))
    d = res["halves"]["dev"]
    assert d["refused_today"] == 19 and d["practised"] == 19 and d["right_tomorrow"] == right
    assert res["halves"]["gate"]["unmatched_tomorrow"] == wrong and res["line"] is line
    assert res["certified_by"]["samples"] == right and res["practice_s"] == 190.0
    assert "question q" not in (tmp_path / "out.json").read_text()


def test_the_halves_are_0122s():
    assert L.split_of("x") in ("dev", "gate")
    assert {L.split_of(f"q{i}") for i in range(20)} == {"dev", "gate"}
