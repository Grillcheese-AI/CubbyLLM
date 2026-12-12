"""Order 0132 step 1's line, read on synthetic rows: the p95 rise against 200 ms, the differing turns and the stops;
the log holds counts and times only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "validation"))
import naps_line_0132 as L  # noqa: E402


def rows(rise: float):
    out = []
    for i in range(20):
        base = 1.0 + i * 0.1
        out.append({"id": f"q{i}", "bench": "nq", "order": ["off", "on"], "lead_s": 1.0, "arms": {
            "off": {"t_s": base, "verdict": "right" if i % 2 else "refused", "cert": f"c{i}"},
            "on": {"t_s": base + rise, "verdict": "right" if i % 2 else "refused", "cert": f"c{i}",
                   "nap": {"busy": True, "ended": "stopped by a turn", "steps": 0, "stop_s": 0.05}}}})
    return out


@pytest.mark.parametrize("rise,line", [(0.15, True), (0.25, False)])
def test_the_line_is_the_p95_rise(tmp_path, monkeypatch, rise, line):
    monkeypatch.setattr(L, "OUT", tmp_path)
    (tmp_path / "turns_a.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows(rise)), encoding="utf-8")
    res = L.read(str(tmp_path / "out.json"))
    assert res["p95_rise_s"] == pytest.approx(rise, abs=1e-3) and res["line"] is line and res["kill"] is not line
    assert res["arms"]["off"]["right"] == 10 and res["verdict_differs"] == 0 and res["certified_differs"] == 0
    assert res["naps"] == {"busy_when_the_turn_came": 20, "ended": {"stopped by a turn": 20}, "stop_s_p95": 0.05}
    assert '"q0"' not in (tmp_path / "out.json").read_text()                      # counts and times, no question
