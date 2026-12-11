"""Order 0119: only what the VM checked is said; a wrong proposal is caught; the work shows the VM's values."""
from __future__ import annotations

import pytest

S = pytest.importorskip("sympy")

from cubbyllm.reasoning import math_check as C  # noqa: E402
from cubbyllm.reasoning.math_parse import expression, parse  # noqa: E402
from cubbyllm.reasoning.math_render import latex, plain, work  # noqa: E402


@pytest.fixture(scope="module")
def vm():
    from cubbyllm.bridges import cubelang_client as cc
    try:
        session = cc.CubelangSession()
    except Exception as e:                                       # noqa: BLE001
        pytest.skip(f"no VM here: {e}")
    from cubbyllm.reasoning.math_turn import session_vm
    yield session_vm(session)
    session.close()


@pytest.fixture(scope="module")
def turn(vm):
    from cubbyllm.reasoning.math_turn import MathTurn
    t = MathTurn(vm)
    yield t
    t.helper.close()


@pytest.mark.parametrize("text,right,wrong", [("what is 3/4 + 2/3", "17/12", "17/13"), ("15% of 240", "36", "35"),
                                              ("√16 + 1", "5", "4"), ("-3 + -4", "-7", "7"), ("2^10 / 4", "256", "255")])
def test_the_vm_confirms_the_right_value_and_refuses_a_wrong_one(vm, text, right, wrong):
    e = parse(text).expr
    assert C.check_value(vm, e, right)[0] is True
    assert C.check_value(vm, e, wrong)[0] is False


def test_a_root_is_checked_by_substitution(vm):
    p = parse("solve x^2 - 5x + 6 = 0")
    assert C.check_root(vm, p.lhs, p.rhs, "x", 2)[0] and C.check_root(vm, p.lhs, p.rhs, "x", 3)[0]
    assert not C.check_root(vm, p.lhs, p.rhs, "x", 4)[0]


def test_forms_are_equal_at_points_and_a_near_miss_is_not(vm):
    e = parse("expand (x+1)(x-2)").expr
    assert C.check_same(vm, e, expression("x**2 - x - 2"), ["x"]) == (True, "equal at 16 points")
    assert C.check_same(vm, e, expression("x**2 - x + 2"), ["x"])[0] is False
    assert C.check_same(vm, parse("simplify (x^2-1)/(x-1)").expr, expression("x + 1"), ["x"])[0]


def test_what_the_vm_cannot_check_is_refused(turn):
    r = turn.answer("solve x^2 = 2")
    assert r["ok"] is False and r["refused"] == "an irrational root" and "answer" not in r
    big = turn.answer("what is 9^9^9")
    assert big["ok"] is False and "cap" in big["refused"]
    with pytest.raises(C.Uncheckable):
        C.check_value(lambda src: (True, "0"), parse("what is 99999999999^3").expr, "1")     # past the VM's range


def test_all_the_roots_only_when_the_vm_shows_the_product(turn):
    r = turn.answer("résous x^2 - 5x + 6 = 0")
    assert r["ok"] and r["answer"] == "x = 2 or x = 3" and r["all"] is True
    r = turn.answer("solve x^2 - 4x + 4 = 0")                  # a double root: count with multiplicity is the degree
    assert r["answer"] == "x = 2" and r["all"] is True


def test_a_lying_vm_means_a_refusal_never_an_answer(turn):
    from cubbyllm.reasoning.math_turn import MathTurn
    liar = MathTurn(lambda src: (True, "1"), helper=turn.helper)   # every check comes back non-zero
    for t in ("what is 3/4 + 2/3", "solve 2x + 3 = 11", "expand (x+1)(x-2)"):
        assert liar.answer(t)["ok"] is False


def test_the_work_is_the_tree_as_written_and_the_vms_value(turn):
    r = turn.answer("what is 3/4 + 2/3")
    assert work(r["steps"]) == ["3/4 + 2/3 = 17/12"]
    assert work(r["steps"], tex=True) == [r"\frac{3}{4} + \frac{2}{3} = \frac{17}{12}"]
    r = turn.answer("solve 2x + 3 = 11")
    assert work(r["steps"]) == ["x = 4: 2x + 3 - 11 = 2(4) + 3 - 11 = 0"]


@pytest.mark.parametrize("text,want", [("x**2 - x - 2", "x^2 - x - 2"), ("2*x**2 + 5*x - 12", "2x^2 + 5x - 12"),
                                       ("(x - 3)*(x - 2)", "(x - 3)(x - 2)"), ("(x - 1)/(x + 1)", "(x - 1)/(x + 1)"),
                                       ("-sqrt(2)", "-√2"), ("17/12", "17/12")])
def test_plain_forms(text, want):
    assert plain(expression(text)) == want
    assert latex(expression("17/12")) == r"\frac{17}{12}"


# ---- paneer.logic (Z3) ------------------------------------------------------------------------------------------
def _z3():
    """A skip when z3 is absent or its libz3 will not load (Z3Exception, which `importorskip` does not catch)."""
    try:
        import z3  # noqa: F401
    except Exception as e:                                       # noqa: BLE001
        pytest.skip(f"z3 does not load here: {e}")


def test_a_unique_system_is_the_solution_checked_in_the_vm(turn):
    _z3()
    r = turn.answer("solve 2x + 3y = 12, x - y = 1")
    assert r["ok"] and r["answer"] == "x = 3, y = 2" and r["unique"] is True
    r = turn.answer("w + x + y + z = 10, w - x = 1, y - z = 1, w + z = 5")      # singular: a solution, not the
    assert r["ok"] and r["unique"] is False


def test_no_solution_is_a_refusal_naming_the_conflict(turn):
    _z3()
    r = turn.answer("x + y = 3, x + y = 4")
    assert r["ok"] is False and r["conflict"] == ["c1", "c2"] and "x + y = 3; x + y = 4" in r["refused"]


def test_a_wrong_model_is_never_said(vm):
    from cubbyllm.reasoning.math_logic import check_model, parse_system, unique
    s = parse_system("2x + 3y = 12, x - y = 1")
    assert check_model(vm, s, {"x": "3", "y": "2"})[0] is True
    assert check_model(vm, s, {"x": "2", "y": "3"})[0] is False
    assert unique(vm, s)[0] is True
    assert check_model(vm, parse_system("x > 2, x < 4"), {"x": "4"})[0] is False


@pytest.mark.parametrize("text", ["__import__('z3')", "x + y = 3, eval('1')", "x = 1; import os", "x == 1, y = 2",
                                  "lambda x: x = 1, y = 2"])
def test_code_shaped_systems_never_parse(text):
    from cubbyllm.reasoning.math_logic import parse_system
    assert parse_system(text) is None


# ---- the host: CubbyBrain, behind CB_MATH_HELPER=1 ----------------------------------------------------------------
class _Talk:
    name = "fake"

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        return "Nice to hear from you."

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        return ["Nice to hear from you."] * n


def test_the_brain_says_only_what_the_vm_checked(vm, monkeypatch):
    from cubbyllm.brain import CubbyBrain
    from cubbyllm.reasoning import math_turn
    brain = CubbyBrain(_Talk(), lambda q, k=3: [(0.0, "berlin is the capital of germany")],
                       ["berlin is the capital of germany"], route_tau=0.9)
    monkeypatch.delenv("CB_MATH_HELPER", raising=False)
    assert brain.turn("what is 3/4 + 2/3")["kind"] != "math"                    # off: as before
    monkeypatch.setenv("CB_MATH_HELPER", "1")
    rec = brain.turn("what is 3/4 + 2/3")
    assert rec["kind"] == "math" and rec["reply"] == "3/4 + 2/3 = 17/12" and not rec["dont_know"]
    rec = brain.turn("solve x^2 = 2")                                               # irrational: refused
    assert rec["kind"] == "math" and rec["dont_know"] and rec["math"]["refused"] == "an irrational root"
    assert brain.turn("hello, how are you?")["kind"] != "math"
    assert math_turn._DOOR is None
