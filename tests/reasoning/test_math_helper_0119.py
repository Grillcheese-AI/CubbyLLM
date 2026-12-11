"""Order 0119: the parser reads mathematics into an exact tree and nothing else; the helper is capped and sandboxed."""
from __future__ import annotations

import json
import subprocess
import sys

import pytest

sympy = pytest.importorskip("sympy")

from cubbyllm.reasoning.math_parse import parse  # noqa: E402

CODE = ["__import__('os')", "__import__(\"os\").system('dir')", "x.__class__", "().__class__.__bases__",
        "lambda: 1", "lambda x: x", "'abc'", "\"2+2\"", "eval('1')", "exec('1')", "open('f')", "1; import os",
        "[1, 2]", "{1: 2}", "x[0]", "f(2)", "os.system", "2 if 1 else 3", "x @ y", "~1", "1 and 2", "sympify(1)",
        "print(1)", "globals()", "2 + 2 # rm", "`ls`", "$(ls)", "x := 3"]


@pytest.mark.parametrize("text", CODE)
def test_code_shaped_input_never_parses(text):
    assert parse(text) is None


def test_numbers_are_exact_and_the_parser_computes_nothing():
    p = parse("what is 2.5 + 1/3")
    assert p.kind == "evaluate" and p.expr.doit() == sympy.Rational(17, 6)
    assert all(a.is_Rational or a.is_Add or a.is_Mul or a.is_Pow for a in sympy.preorder_traversal(p.expr))
    big = parse("9^9^9")
    assert big.expr.is_Pow and big.expr.exp.is_Pow                 # still a tree: nothing was raised to a power


@pytest.mark.parametrize("text,kind,want", [
    ("solve 2x + 3 = 11", "solve", None), ("résous 3x - 4 = 8", "solve", None),
    ("what is 3/4 + 2/3", "evaluate", sympy.Rational(17, 12)), ("15% of 240", "evaluate", 36),
    ("combien font 12 × 7 ?", "evaluate", 84), ("√16 + 1", "evaluate", 5), ("2(3+4)", "evaluate", 14),
    ("-3 + -4", "evaluate", -7), ("expand (x+1)(x-2)", "expand", None), ("développe (x+1)^2", "expand", None),
    ("factor x^2 - 5x + 6", "factor", None), ("simplify (x^2 - 1)/(x - 1)", "simplify", None),
])
def test_the_kinds_english_and_french(text, kind, want):
    p = parse(text)
    assert p is not None and p.kind == kind
    if want is not None:
        assert p.expr.doit() == want


@pytest.mark.parametrize("text", ["hello there", "how are you?", "what is love", "solve x + y = 3", "solve 2 = 2",
                                  "expand a + b + c + d", "1 = 2 = 3"])
def test_what_is_not_this_grammar_is_none(text):
    assert parse(text) is None


@pytest.fixture(scope="module")
def helper():
    from cubbyllm.reasoning.math_helper import MathHelper
    h = MathHelper()
    yield h
    h.close()


def test_the_helper_proposes_exactly(helper):
    assert helper.propose("what is 3/4 + 2/3")["value"] == "17/12"
    s = helper.propose("solve x^2 - 5x + 6 = 0")
    assert s["roots"] == [["2", 1], ["3", 1]] and s["degree"] == 2
    assert helper.propose("factor x^2 - 5x + 6")["form"] == "(x - 3)*(x - 2)"


def test_a_runaway_hits_the_cap_and_the_next_request_runs(helper):
    out = helper.propose("9^9^9")
    assert out["ok"] is False and out["why"].startswith("cap")
    assert helper.propose("1 + 2")["value"] == "3"


PROBE = """
import socket, subprocess, sys
sys.path.insert(0, ROOT)
from cubbyllm.reasoning import math_worker as W
def w(): open(TARGET, "w").write("x")
def s(): socket.socket()
def p(): subprocess.run(["cmd", "/c", "echo"], capture_output=True)
def r(): return W.answer("1/3 + 1/6")["value"]
W.warm(); sys._sandboxed = False; sys.addaudithook(W._audit); sys._sandboxed = True
out = []
for f in (w, s, p):
    try:
        f(); out.append("ran")
    except RuntimeError as e:
        out.append("refused" if str(e).startswith("sandbox") else "other")
out.append(r())
print(out)
"""


def test_the_worker_opens_no_file_for_writing_and_no_socket_and_still_computes(tmp_path):
    import pathlib
    root = str(pathlib.Path(__file__).resolve().parents[2])
    target = tmp_path / "x.txt"
    code = f"ROOT = {root!r}; TARGET = {str(target)!r}" + PROBE
    got = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    assert got.stdout.strip() == str(["refused", "refused", "refused", "1/2"]), got.stderr[-800:]
    assert not target.exists()
