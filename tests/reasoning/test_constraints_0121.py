"""Order 0121: a word problem stated as constraints (`cubbyllm.reasoning.constraints`). The rule conversion keeps the
VM's left-to-right order; the grammar refuses what is not a set; the host fills slots and nothing else; Z3 (0119's
sandboxed worker) solves over the rationals; the VM certifies every equation and uniqueness (defined in order, or a
square linear set with a non-zero determinant), and refuses the rest with its cause. The VM checks run on the real
VM where it is configured."""
from fractions import Fraction

import pytest

from cubbyllm.reasoning import constraints as K

PROGRAM = """    public function solve(input: Input): Output {
        create s0 : quantity;   # step 0
        assign s0 = $N1;
        add s0, $N2;
        mul s0, $N3;
        create s1 : quantity;   # step 1
        assign s1 = 0;
        add s1, s0;
        div s1, 4;
        sub s1, $N1;
        sum s1;
        query s1;
        return s1;
    }"""


def test_from_program_keeps_the_vms_order():
    f = K.from_program(PROGRAM)
    assert f.unknowns == ("s0", "s1") and f.asked == "s1"
    assert f.lines == ["s0 = ($N1 + $N2) * $N3", "s1 = s0 / 4 - $N1"]       # left to right, as the VM applies them
    assert K.read(K.render(f)) == f


@pytest.mark.parametrize("text", [
    "s0 = $N1\nFind: s0",                                       # no Unknowns line
    "Unknowns: s0\ns0 = $N1\nFind: s1",                         # asks an undeclared unknown
    "Unknowns: s0, s1\ns0 = $N1\nFind: s0",                     # s1 never used
    "Unknowns: s0\ns0 = $N1 + t\nFind: s0",                     # t not declared
    "Unknowns: s0\ns0 == $N1\nFind: s0",                        # two '='
    "Unknowns: s0\ns0 = $N1 ^ 2\nFind: s0",                     # outside the alphabet
    "Unknowns: s0, s0\ns0 = $N1\nFind: s0",                     # a name twice
])
def test_read_refuses_what_is_not_a_set(text):
    assert K.read(text) is None


def test_read_ignores_the_tail_after_find():
    f = K.read("Unknowns: a, b\na = b + $N2\na + b = $N1\nFind: b\n</s> Question: more")
    assert f.unknowns == ("a", "b") and f.lines == ["a = b + $N2", "a + b = $N1"] and f.asked == "b"


def test_fill_puts_the_hosts_values_and_nothing_else():
    f = K.read("Unknowns: a\na = $N1 * $N2 - 60\nFind: a")
    assert K.fill(f, {"N1": 3.5, "N2": 4}) == "Unknowns: a\na = 3.5 * 4 - 60\nFind: a\n"
    assert K.fill(f, {"N1": 3.5}) is None                       # $N2 is not the host's
    assert K.fill(f, {"N1": -2, "N2": 4}) is None               # a slot is a plain number


def test_system_keeps_the_arithmetic_for_the_vm():
    sys_, asked = K.system("Unknowns: a\na = 10 - 2\nFind: a\n")
    _, lhs, op, rhs, said = sys_.constraints[0]
    assert asked == "a" and op == "=" and said == "a = 10 - 2"
    assert not rhs.is_Number                                    # unevaluated: 10 - 2 is the VM's to compute


def test_defined_in_order_needs_one_definition_each_and_no_cycle():
    def ok(text):
        return K.defined_in_order(K.system(text)[0])
    assert ok("Unknowns: a, b\nb = a * 2\na = 3 + 1\nFind: b\n")              # any order of lines
    assert not ok("Unknowns: a, b\na = b + 1\nb = a - 1\nFind: a\n")         # a cycle
    assert not ok("Unknowns: a, b\na = b + 100\na + b = 110\nFind: b\n")     # a relation, not a definition
    assert not ok("Unknowns: a\na = 3\na = 4\nFind: a\n")                    # defined twice


def _z3():
    """z3, or a skip: `importorskip` catches only ImportError, and a libz3 that will not load raises Z3Exception."""
    try:
        import z3
    except Exception as e:                                       # noqa: BLE001
        pytest.skip(f"z3 does not load here: {e}")
    return z3


def test_solve_is_exact_over_the_rationals():
    _z3()
    got = K.solve("Unknowns: bat, ball\nbat = ball + 1\nbat + ball = 1.1\nFind: ball\n")
    assert got["sat"] and Fraction(got["model"]["ball"]) == Fraction(1, 20) and got["asked"] == "ball"
    bad = K.solve("Unknowns: a\na = 3\na = 4\nFind: a\n")
    assert bad["ok"] and not bad["sat"] and bad["core"]


@pytest.fixture(scope="module")
def vm():
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.reasoning.math_turn import session_vm
    try:
        session = cc.CubelangSession()
    except Exception as e:                                       # noqa: BLE001 -- no VM configured here
        pytest.skip(f"no VM: {e}")
    yield session_vm(session)
    session.close()


def _certify(vm, text):
    got = K.solve(text)
    sys_, asked = K.system(text)
    return K.certify(vm, sys_, got["model"], asked)


def test_certify_a_chain_and_the_bat_and_the_ball(vm):
    _z3()
    assert _certify(vm, "Unknowns: s0, s1\ns0 = (10 + 2) * 3\ns1 = s0 / 4 - 10\nFind: s1\n") == ("-1", "defined in order")
    v, how = _certify(vm, "Unknowns: bat, ball\nbat = ball + 100\nbat + ball = 110\nFind: ball\n")
    assert v == "5" and "determinant" in how


def test_certify_refuses_what_it_cannot_show_unique(vm):
    _z3()
    v, how = _certify(vm, "Unknowns: a, b\na * b = 6\na = b + 1\nFind: a\n")       # nonlinear, not definitional
    assert v is None and how.startswith("not shown unique")


def test_certify_refuses_a_model_that_does_not_hold(vm):
    sys_, asked = K.system("Unknowns: a\na = 10 - 2\nFind: a\n")
    v, how = K.certify(vm, sys_, {"a": "9"}, asked)                              # a lying proposer
    assert v is None and how.startswith("does not hold")


def test_the_worker_routes_a_constraint_set():
    _z3()
    from cubbyllm.reasoning.math_helper import MathHelper
    with MathHelper() as h:
        got = h.propose(K.ROUTE + "Unknowns: s0, s1\ns0 = 10 - 2\ns1 = s0 - 4\nFind: s1\n")
        assert got["ok"] and got["sat"] and got["model"] == {"s0": "8", "s1": "4"}
        assert h.propose("x + y = 3, x - y = 1")["model"] == {"x": "2", "y": "1"}       # 0119's systems unchanged


def test_a_z3_that_will_not_load_is_a_refusal_never_a_crash(monkeypatch, capsys):
    """Bitdefender denied libz3.dll (2026-12-11): `import z3` raised Z3Exception, not ImportError. Stubbed here."""
    import builtins
    import sys
    from cubbyllm.reasoning import math_worker as W

    class Z3Exception(Exception):
        pass

    real = builtins.__import__

    def blocked(name, *a, **k):
        if name == "z3" or name.startswith("z3."):
            print("Could not find libz3.dll")                    # what z3core prints, to stdout, before it raises
            raise Z3Exception("libz3.dll not found.")
        return real(name, *a, **k)

    for m in [m for m in sys.modules if m == "z3" or m.startswith("z3.")]:
        monkeypatch.delitem(sys.modules, m)
    monkeypatch.setattr(builtins, "__import__", blocked)
    text = "Unknowns: a\na = 2 + 3\nFind: a\n"
    for got in (K.solve(text), W.answer(K.ROUTE + text), W.answer("x + y = 3, x - y = 1")):
        assert got == {"ok": False, "why": "no Z3 here (z3-solver): Z3Exception"}
    W.warm()                                                     # the other kinds still warm, and nothing is printed
    assert W.answer("1/3 + 1/6")["value"] == "1/2"
    assert capsys.readouterr().out == ""
