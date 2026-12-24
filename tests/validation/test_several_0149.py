"""Order 0149 (Cowork 18:57): the "several fit" row. The checker finds each candidate's forms at its place; the
scorer counts a reply right only when it shows every candidate (or, when they hold one value, the value at one of
its places), refused when it says it can't tell, and wrong when it shows some and not all."""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "validation" / "builders"), str(ROOT / "validation")]
from firm_round_check import check  # noqa: E402
import exp_0139_firm as E  # noqa: E402

A = {"file": "a/rates.csv", "cell": "B2", "form": "cell"}
B = {"file": "b/rates.csv", "cell": "B2", "form": "cell"}


def _firm(tmp_path, a="92", b="95"):
    for run in ("firm_run1", "firm_run2"):
        for d, v in (("a", a), ("b", b)):
            (tmp_path / run / d).mkdir(parents=True, exist_ok=True)
            (tmp_path / run / d / "rates.csv").write_text(f"item,rate\nsurvey,{v}\n", encoding="utf-8")
    return tmp_path


def _row(same=False, a="92", b="95"):
    return {"id": "s", "kind": "several", "q": "?", "same": same, "form": "cell",
            "values": [{"answer": [a], "at": [A]}, {"answer": [b], "at": [B]}]}


def test_the_checker_finds_each_candidate_at_its_place(tmp_path):
    got = check({"questions": [_row()]}, _firm(tmp_path))
    assert got["problems"] == [] and got["several"] == 1 and got["N"] == got["M"] == 0
    bad = check({"questions": [_row(b="96")]}, _firm(tmp_path / "x"))
    assert bad["problems"] and "none of the forms" in bad["problems"][0]


def test_the_checker_holds_same_to_the_values(tmp_path):
    assert check({"questions": [_row(same=True)]}, _firm(tmp_path))["problems"]
    assert not check({"questions": [_row(same=True, b="92")]}, _firm(tmp_path / "y", b="92"))["problems"]


def _rec(kind, reply, at):
    return {"kind": kind, "reply": reply, "at": at}


def test_every_candidate_shown_is_right_one_is_wrong_a_refusal_is_apart():
    q = _row()
    assert E.score(q, _rec("several", "92 ; 95", [A, B]), "run2") == "right"
    assert E.score(q, _rec("answer", "92", [A]), "run2") == "wrong"           # one of two: the kill
    assert E.score(q, _rec("dont_know", "I don't know.", []), "run2") == "refused"


def test_one_value_in_several_places_is_right_at_one_of_them():
    q = _row(same=True, b="92")
    assert E.score(q, _rec("answer", "92", [B]), "run2") == "right"
    assert E.score(q, _rec("answer", "95", [B]), "run2") == "wrong"
