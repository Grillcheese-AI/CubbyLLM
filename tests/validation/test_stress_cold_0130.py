"""Order 0130 step 1's cold read (`validation/stress_cold_0130.py`): the arms take turns, a source that names no cache
gets the arm's own, the deadline's held calls are counted, and the read pairs the loads question by question."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))

import stress_cold_0130 as C  # noqa: E402


def test_the_arm_with_fewer_done_goes_next_and_a_tie_goes_to_load_0():
    assert C.next_arm({"0": 0, "1": 0}) == "0"
    assert C.next_arm({"0": 25, "1": 0}) == "1"
    assert C.next_arm({"0": 25, "1": 25}) == "0"


def test_a_source_that_names_no_cache_gets_the_arms_own(tmp_path, monkeypatch):
    from cubbyllm.sources import wikidata as W
    monkeypatch.setattr(W.WikidataSource, "__init__", W.WikidataSource.__init__)
    made = C.cold_sources(tmp_path / "cache_1")
    a = W.WikidataSource(offline=True)
    b = W.WikidataSource(tmp_path / "named", offline=True)
    assert made == [a, b] and a.cache == tmp_path / "cache_1" and b.cache == tmp_path / "named"


def test_the_deadlines_held_calls_are_counted(monkeypatch):
    from cubbyllm.sources import wikidata as W
    answers = iter([False, True, True])
    monkeypatch.setattr(W, "_over_budget", lambda: next(answers))
    n = C.held_counter()
    assert [W._over_budget() for _ in range(3)] == [False, True, True] and n["held"] == 2


def row(i, load, verdict, t, calls=3, held=0):
    return {"id": f"q{i}", "bench": "nq", "load": load, "env": [], "calls": calls, "held": held, "t_s": t,
            "verdict": verdict, "cert": "c"}


def test_the_read_pairs_the_loads_and_counts_what_the_deadline_cut(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "COLD", tmp_path)
    arms = {"0": [row(0, "0", "right", 4.0), row(1, "0", "refused", 6.0), row(2, "0", "refused", 2.0)],
            "1": [row(0, "1", "refused", 3.0, held=2), row(1, "1", "unmatched", 3.0, held=1), row(2, "1", "refused", 2.0)]}
    for ld, rows in arms.items():
        (tmp_path / f"turns_{ld}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    res = C.read(str(tmp_path / "out.json"))
    assert res["loads"]["1"] == {"right": 0, "unmatched": 1, "refused": 2, "mean_s": 2.667, "p95_s": 3.0, "calls": 9,
                                 "held": 3, "turns_cut": 2}
    assert res["verdict_differs"] == 2 and res["wrong_only_at"] == {"0": 0, "1": 1}
    assert res["right_only_at"] == {"0": 1, "1": 0} and res["paired"]["faster_under_load"] == 2
    assert "\"q0\"" not in (tmp_path / "out.json").read_text()          # counts and times, no question
