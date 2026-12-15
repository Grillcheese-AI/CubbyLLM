"""Order 0130 step 1's line read (`validation/stress_line_0130.py read`): the kill on any differing verdict or certified
part, the line on a lower mean turn time under load, and counts and times only in the log."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import stress_line_0130 as L  # noqa: E402


def row(i, v0, v1, t0, t1, c0="a", c1="a"):
    return {"id": f"q{i}", "bench": "nq", "order": ["0", "1"], "warm_s": 1.0, "env": [],
            "loads": {"0": {"t_s": t0, "verdict": v0, "cert": c0, "talk_calls": 0},
                      "1": {"t_s": t1, "verdict": v1, "cert": c1, "talk_calls": 0}}}


def read(tmp_path, monkeypatch, rows):
    monkeypatch.setattr(L, "OUT", tmp_path)
    (tmp_path / "turns_a.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return L.read(str(tmp_path / "out.json"))


def test_the_line_holds_when_nothing_differs_and_load_is_faster(tmp_path, monkeypatch):
    res = read(tmp_path, monkeypatch, [row(0, "right", "right", 2.0, 1.5), row(1, "refused", "refused", 3.0, 2.0),
                                       row(2, "unmatched", "unmatched", 1.0, 1.0)])
    assert not res["kill"] and res["line"]
    assert res["loads"]["1"] == {"right": 1, "unmatched": 1, "refused": 1, "other": 0, "mean_s": 1.5, "p95_s": 2.0,
                                 "talk_calls": 0}
    assert "\"q0\"" not in (tmp_path / "out.json").read_text()          # counts and times, no question


def test_any_differing_verdict_or_certified_part_is_the_kill(tmp_path, monkeypatch):
    assert read(tmp_path, monkeypatch, [row(0, "right", "refused", 2.0, 1.0)])["kill"]
    res = read(tmp_path, monkeypatch, [row(0, "right", "right", 2.0, 1.0, c1="b")])
    assert res["kill"] and not res["line"] and res["certified_differs"] == 1


def test_no_faster_under_load_misses_the_line_without_a_kill(tmp_path, monkeypatch):
    res = read(tmp_path, monkeypatch, [row(0, "right", "right", 1.0, 1.0)])
    assert not res["kill"] and not res["line"]


def test_the_paired_difference_and_its_interval_sit_beside_the_line():
    got = L.paired([-0.5, -0.5, -0.5, -0.5])
    assert got == {"mean_s": -0.5, "median_s": -0.5, "ci95_s": [-0.5, -0.5], "faster_under_load": 4, "of": 4}
    mixed = L.paired([-1.0, 1.0] * 50)
    assert mixed["ci95_s"][0] < 0 < mixed["ci95_s"][1] and mixed["faster_under_load"] == 50


def test_the_harness_line_needs_the_mean_lower_beyond_the_noise(tmp_path, monkeypatch):
    """Cowork's ruling of 2026-12-15: under ``--harness`` the records are the harness folder's, and a lower mean whose
    interval reaches 0 misses the line (as the plain read would not); every turn faster meets it."""
    monkeypatch.setattr(L, "OUT", tmp_path)
    (tmp_path / "harness").mkdir()
    steady = [row(i, "refused", "refused", 2.0, 1.8) for i in range(40)]
    (tmp_path / "harness" / "turns_a.jsonl").write_text("".join(json.dumps(r) + "\n" for r in steady), encoding="utf-8")
    res = L.read(str(tmp_path / "out.json"), harness=True)
    assert res["harness"] and not res["kill"] and res["line"]
    wide = [row(i, "refused", "refused", 2.0, 1.0 if i % 4 else 4.5) for i in range(40)]
    (tmp_path / "harness" / "turns_a.jsonl").write_text("".join(json.dumps(r) + "\n" for r in wide), encoding="utf-8")
    res = L.read(str(tmp_path / "out.json"), harness=True)
    assert res["loads"]["1"]["mean_s"] < res["loads"]["0"]["mean_s"] and res["paired"]["ci95_s"][1] >= 0
    assert not res["line"]


def test_the_budget_report_is_the_harness_last_turn():
    class H:
        turns = {"t000001": {"row": {"budget": {"spent": {"tool_calls": 1}, "bound": [], "elapsed_s": 0.5,
                                                "limits": {"tool_calls": 8, "vm_runs": 16, "wall_s": 30.0, "reads": 9}}}},
                 "t000002": {"row": {"budget": {"spent": {"vm_runs": 2}, "bound": ["wall_s"], "elapsed_s": 15.2,
                                                "limits": {"tool_calls": 4, "vm_runs": 8, "wall_s": 15.0, "reads": 9}}}}}

    class Brain:
        harness = H()
    assert L.budget(Brain()) == {"spent": {"vm_runs": 2}, "bound": ["wall_s"], "elapsed_s": 15.2,
                                 "limits": {"tool_calls": 4, "vm_runs": 8, "wall_s": 15.0}}
    assert L.budget(object()) is None
