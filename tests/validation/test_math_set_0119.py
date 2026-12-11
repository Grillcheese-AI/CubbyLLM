"""Order 0119's held set: seeded, its gold exact, the no-solution systems truly without one; the read's grader."""
from __future__ import annotations

from fractions import Fraction as F

import pytest

S = pytest.importorskip("sympy")

from validation.builders.math_set_0119 import rows  # noqa: E402
from validation.read_math_0119 import grade  # noqa: E402


def test_seeded_and_every_kind_in_both_languages():
    a, b = rows(20, 119), rows(20, 119)
    assert a == b and len(a) == 9 * 20
    assert {(r["kind"], r["lang"]) for r in a} == {(k, l) for k in {r["kind"] for r in a} for l in ("en", "fr")}


def _system(q):
    body = q.split(" ", 1)[1].replace(" et ", ", ")
    eqs = []
    for part in body.split(", "):
        l, r = part.split(" = ")
        eqs.append(S.Eq(S.sympify(_star(l)), S.sympify(r)))
    return eqs


def _star(t):
    import re
    return re.sub(r"(\d)([a-z])", r"\1*\2", t)


def test_the_gold_is_right_by_an_independent_reckoning():
    for r in rows(40, 7):
        if r["kind"] == "system":
            eqs = _system(r["q"])
            assert all(e.subs({S.Symbol(k): int(v) for k, v in r["gold"].items()}) is S.true for e in eqs)
        elif r["kind"] == "system_none":
            eqs = _system(r["q"])
            assert S.linsolve(eqs, sorted(set().union(*(e.free_symbols for e in eqs)), key=str)) == S.EmptySet
        elif r["kind"] == "quadratic":
            x = S.Symbol("x")
            e = S.sympify(_star(r["q"].split(" ", 1)[1].split(" = ")[0].replace("^", "**")))
            assert sorted(str(v) for v in S.solve(e, x)) == sorted(r["gold"])


def test_the_grader_never_counts_a_wrong_answer_as_right():
    row = {"kind": "fraction", "gold": "17/12"}
    assert grade(row, {"ok": True, "answer": "17/12"})[0] == "right"
    assert grade(row, {"ok": True, "answer": "17/13"})[0] == "wrong"
    assert grade(row, {"ok": False, "refused": "x"})[0] == "refused" and grade(row, None)[0] == "refused"
    none = {"kind": "system_none", "gold": "conflict"}
    assert grade(none, {"ok": False, "conflict": ["c1", "c2"]})[0] == "right"
    assert grade(none, {"ok": True, "answer": "x = 1, y = 2"})[0] == "wrong"
    quad = {"kind": "quadratic", "gold": ["2", "3"]}
    assert grade(quad, {"ok": True, "roots": ["2", "3"], "all": True})[0] == "right"
    assert grade(quad, {"ok": True, "roots": ["2"], "all": False})[0] == "partial"
    assert grade(quad, {"ok": True, "roots": ["2", "4"], "all": True})[0] == "wrong"
    assert grade({"kind": "expand", "gold": [1, -1, -2]}, {"ok": True, "answer": "x^2 - x - 2"})[0] == "right"
