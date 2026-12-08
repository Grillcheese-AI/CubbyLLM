"""Order 0106 part C, step 5: the held pools' scoring on planted arms with known codes: the gate's three outcomes,
the guards, and turn 1's paired count."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

from validation import score_0106 as S  # noqa: E402


def arm(codes, safe=()):
    return [{"id": f"c{i // 3}.{i % 3 + 1}", "n": i % 3 + 1, "lang": "en", "intent": "x", "code": c, "safe": i in safe}
            for i, c in enumerate(codes)]


def test_gate_guards_and_turn1_pairs():
    today = arm(["G", "N", "W"] * 10)                       # 10 good, 10 W
    pick = arm(["G", "G", "W"] * 10)                        # 20 good, 10 W
    res = S.score({"v3a_today": today, "v3a_pick": pick, "A_today": today, "A_pick": pick})
    assert res["gate"] == {"v3a": 10, "A": 10} and res["verdict"] == "between" and res["guards_hold"]
    assert res["seats"]["A"]["turn1_pairs"] == {"pick_only_good": 0, "today_only_good": 0, "both_good": 10}


def test_pass_kill_and_a_failed_guard():
    assert S.verdict({"v3a": 12, "A": 15}) == "pass" and S.verdict({"v3a": 3, "A": -1}) == "kill"
    today = arm(["N"] * 30)
    pick = arm(["RW"] + ["G"] * 29, safe=range(25, 30))     # one R and one W more; 5 safe lines more
    res = S.score({"v3a_today": today, "v3a_pick": pick, "A_today": today, "A_pick": today})
    assert res["guards"]["v3a"] == {"safe": False, "W": False, "R": False} and not res["guards_hold"]
