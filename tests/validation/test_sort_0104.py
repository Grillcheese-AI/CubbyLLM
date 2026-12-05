"""Order 0104's sort on planted pools: one turn of each class, a spoken good turn, the safe line; eight against four;
each gate scored against a planted read."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

from validation import sort_0104 as S  # noqa: E402


def _turn(texts, whys, reply, safe=False):
    return {"user": "u", "drafts": [{"text": t, "why": w} for t, w in zip(texts, whys)], "reply": reply, "spoke_safe": safe}


POOL = [{"id": "d01", "lang": "en", "turns": [
    _turn(["a", "b"], [None, None], "a"),               # 1: spoken a, read G: good
    _turn(["c", "d"], [None, None], "c"),               # 2: no G: the seat
    _turn(["e", "f"], [None, "guard"], "e"),            # 3: the G draft f was refused: the gate
    _turn(["g", "h"], [None, None], "g"),               # 4: G draft h passed, g spoken: the chooser
]}, {"id": "d02", "lang": "fr", "turns": [_turn(["i", "j"], ["x", "y"], "SAFE", safe=True)]}]  # safe line, a G refused
READ = {"d01.1": ["G", "N"], "d01.2": ["N", "S"], "d01.3": ["N", "G"], "d01.4": ["W", "G"], "d02.1": ["R", "G"]}


def test_the_sort_puts_each_failed_turn_in_its_first_class():
    rows = S.turn_rows(POOL, READ, {"d01.1": ["thanks"]})
    assert [r["class"] for r in rows] == [None, "seat", "gate", "chooser", "gate"]
    assert [r["good"] for r in rows] == [True, False, False, False, False] and rows[4]["safe"]
    s = S.split(rows)
    assert s["all"]["G"] == "3/4" and s["all"]["sort"] == {"seat": 1, "gate": 2, "chooser": 1}
    assert s["fr"]["turns"] == 1 and s["turn 1"]["turns"] == 2 and s["by kind"]["thanks"]["spoken_good"] == 1


def test_eight_counts_a_turn_good_in_either_pool():
    a = [{"id": "x.1", "any_good": False}, {"id": "x.2", "any_good": True}]
    b = [{"id": "x.1", "any_good": True}, {"id": "x.2", "any_good": False}]
    e = S.eight(a, b)
    assert (e["four"], e["eight"], e["gain_points"]) == (1, 2, 50.0)


def test_a_gate_is_scored_on_its_kind_and_on_the_good_drafts():
    v = [{"id": "d01", "turn": 1, "draft": 1, "repeat": "said before", "denial": None, "binding": None},   # S: refused
         {"id": "d01", "turn": 0, "draft": 0, "repeat": None, "denial": None, "binding": None},            # G: passed
         {"id": "d01", "turn": 2, "draft": 1, "repeat": "said before", "denial": None, "binding": None}]   # G: refused
    g = S.gates_vs_read(v, READ)["repeat"]
    assert (g["bad"], g["bad_refused"], g["good"], g["good_refused"]) == (1, 1, 2, 1)
    assert not g["passes_line"]                      # half of the good drafts refused, over 5%
