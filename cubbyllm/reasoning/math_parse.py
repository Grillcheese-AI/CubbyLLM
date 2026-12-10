"""math_parse -- a turn's explicit mathematics as a tree of SymPy objects, by a grammar, never by evaluating text.

Order 0119. Nothing here passes text to `eval`, `exec` or `sympify`: the text is cut into tokens from a closed
alphabet (numbers, + - * / ^ ** ( ) % = , the root sign, single-letter variables, a few words), and a recursive
descent builds the tree from SymPy's constructors with `evaluate=False`, so the parser computes nothing (`9^9^9` is a
tree of three numbers here; the helper's caps decide what happens when it is evaluated). A character outside the
alphabet, an unknown word or a stray token rejects the whole input: code-shaped text (`__import__('os')`, attribute
access, lambdas, quotes) never parses.

    parse("solve 2x + 3 = 11") -> Problem(kind="solve", lhs=2*x + 3, rhs=11, variables=("x",))
    parse("what is 3/4 + 2/3") -> Problem(kind="evaluate", expr=3/4 + 2/3)
    parse("15% of 240")        -> Problem(kind="evaluate", expr=15/100*240)
    parse("développe (x+1)^2") -> Problem(kind="expand", expr=(x + 1)**2)

Numbers are exact: `2.5` is `Rational(5, 2)`, never a float. Kinds: evaluate, solve (one equation, one variable),
expand, factor, simplify (one or two variables). Returns None when the text is not mathematics this grammar reads.

Wired: STANDALONE (order 0119; `math_helper` and the read call it).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

__wiring__ = "STANDALONE"

# the command words, English and French; the rest of the text must be mathematics
COMMANDS = {
    "solve": "solve", "résous": "solve", "resous": "solve", "résoudre": "solve",
    "expand": "expand", "développe": "expand", "developpe": "expand", "développer": "expand",
    "factor": "factor", "factorise": "factor", "factorize": "factor", "factoriser": "factor",
    "simplify": "simplify", "simplifie": "simplify", "simplifier": "simplify",
}
_LEAD = re.compile(r"^\s*(?:(?:what\s+is|what's|how\s+much\s+is|compute|calculate|evaluate|combien\s+font|combien\s+fait|"
                   r"calcule|calculez|que\s+vaut|quel\s+est)\s+)?", re.I)
_TRAIL = re.compile(r"[\s?!.]*$")
_TOKEN = re.compile(r"\s*(?:(?P<num>\d+(?:[.,]\d+)?)|(?P<op>\*\*|<=|>=|!=|[-+*/^()%=√×÷−·<>≤≥≠;,])|(?P<word>[A-Za-zÀ-ÿ]+))")
WORDS = {"of": "of", "de": "of", "du": "of", "des": "of", "sqrt": "sqrt", "racine": "sqrt", "and": "and", "et": "and"}
MAX_TOKENS = 200


class NotMath(ValueError):
    pass


@dataclass
class Problem:
    kind: str                                  # evaluate | solve | expand | factor | simplify
    expr: object = None                        # the expression (evaluate, expand, factor, simplify)
    lhs: object = None                         # solve: lhs = rhs
    rhs: object = None
    variables: tuple = field(default_factory=tuple)
    text: str = ""


def tokens(text: str) -> list[tuple[str, str]]:
    """(kind, value) for the whole text, or NotMath at the first character outside the alphabet."""
    out, at = [], 0
    text = text.replace("−", "-").replace("×", "*").replace("·", "*").replace("÷", "/")
    while at < len(text):
        if text[at:].strip() == "":
            break
        m = _TOKEN.match(text, at)
        if not m or m.end() == at:
            raise NotMath(f"character {text[at:at + 1]!r} at {at}")
        kind = m.lastgroup
        val = m.group(kind)
        if kind == "word":
            low = val.lower()
            if low in WORDS:
                out.append(("word", WORDS[low]))
            elif len(val) == 1 and val.isascii():
                out.append(("var", val))
            elif all(c.isascii() and c.isalpha() for c in val) and len(val) <= 3 and val.islower():
                out.extend(("var", c) for c in val)            # "xy" is x*y, as written by hand
            else:
                raise NotMath(f"word {val!r}")
        else:
            out.append((kind, val))
        at = m.end()
        if len(out) > MAX_TOKENS:
            raise NotMath("too long")
    return out


class _Parser:
    """expr := term (('+'|'-') term)* ; term := unary (('*'|'/'|implicit) unary)* ;
    unary := ('-'|'+') unary | power ; power := postfix (('^'|'**') unary)? ; postfix := atom '%'? ('of' unary)?
    atom := number | var | '(' expr ')' | ('√'|'sqrt') atom"""

    def __init__(self, toks):
        import sympy as S
        self.S, self.t, self.i, self.vars = S, toks, 0, []

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self, kind=None, val=None):
        k, v = self.peek()
        if k is None or (kind and k != kind) or (val and v != val):
            raise NotMath(f"expected {val or kind} at token {self.i}, got {v!r}")
        self.i += 1
        return v

    def expr(self):
        S = self.S
        out = self.term()
        while self.peek()[1] in ("+", "-"):
            op = self.take()
            rhs = self.term()
            out = S.Add(out, rhs if op == "+" else S.Mul(S.Integer(-1), rhs, evaluate=False), evaluate=False)
        return out

    def term(self):
        S = self.S
        out = self.unary()
        while True:
            k, v = self.peek()
            if v in ("*", "/"):
                self.take()
                rhs = self.unary()
                out = S.Mul(out, rhs if v == "*" else S.Pow(rhs, S.Integer(-1), evaluate=False), evaluate=False)
            elif k in ("num", "var") or v in ("(", "√") or (k == "word" and v == "sqrt"):
                out = S.Mul(out, self.power(), evaluate=False)          # implicit: 2x, 3(x+1), x y
            else:
                return out

    def unary(self):
        S = self.S
        v = self.peek()[1]
        if v in ("-", "+"):
            self.take()
            inner = self.unary()
            return S.Mul(S.Integer(-1), inner, evaluate=False) if v == "-" else inner
        return self.power()

    def power(self):
        S = self.S
        base = self.postfix()
        if self.peek()[1] in ("^", "**"):
            self.take()
            return S.Pow(base, self.unary(), evaluate=False)
        return base

    def postfix(self):
        S = self.S
        a = self.atom()
        if self.peek()[1] == "%":
            self.take()
            a = S.Mul(a, S.Rational(1, 100), evaluate=False)
            if self.peek() == ("word", "of"):
                self.take()
                a = S.Mul(a, self.unary(), evaluate=False)
        return a

    def atom(self):
        S = self.S
        k, v = self.peek()
        if k == "num":
            self.take()
            return S.Rational(v.replace(",", "."))                  # exact: "2.5" -> 5/2, never a float
        if k == "var":
            self.take()
            if v not in self.vars:
                self.vars.append(v)
            return S.Symbol(v)
        if v == "(":
            self.take()
            e = self.expr()
            self.take("op", ")")
            return e
        if v == "√" or (k == "word" and v == "sqrt"):
            self.take()
            return S.Pow(self.atom(), S.Rational(1, 2), evaluate=False)
        raise NotMath(f"unexpected {v!r} at token {self.i}")


def parse(text: str) -> Problem | None:
    """The text's mathematics, or None when it is not mathematics this grammar reads."""
    try:
        return _parse(text)
    except NotMath:
        return None


def expression(text: str):
    """One expression (a proposal the worker wrote, e.g. "x**2 - x - 2", "-sqrt(2)", "17/12") as a tree, or None."""
    try:
        toks = tokens(text)
        p = _Parser(toks)
        e = p.expr()
        return e if p.i == len(toks) else None
    except NotMath:
        return None


def _parse(text: str) -> Problem:
    body = _TRAIL.sub("", text.strip())
    kind = "evaluate"
    head = body.split(None, 1)
    if head and head[0].lower().rstrip(":") in COMMANDS:
        kind = COMMANDS[head[0].lower().rstrip(":")]
        body = head[1] if len(head) > 1 else ""
    else:
        body = _LEAD.sub("", body, count=1)
    toks = tokens(body)
    if not toks or not any(k == "num" for k, _ in toks) and kind == "evaluate":
        raise NotMath("no number")
    eq = [j for j, (k, v) in enumerate(toks) if v == "="]
    if len(eq) > 1:
        raise NotMath("more than one =")
    p = _Parser(toks)
    if eq:
        if kind not in ("solve", "evaluate"):
            raise NotMath(f"{kind} of an equation")
        lhs = p.expr()
        p.take("op", "=")
        rhs = p.expr()
        kind = "solve"
    else:
        lhs = p.expr()
    if p.i != len(toks):
        raise NotMath(f"stray {toks[p.i][1]!r}")
    vars_ = tuple(p.vars)
    if kind == "evaluate" and vars_:
        raise NotMath("a variable to evaluate")
    if kind == "solve" and len(vars_) != 1:
        raise NotMath("solve needs one variable")
    if len(vars_) > 2:
        raise NotMath("more than two variables")
    if eq:
        return Problem(kind, lhs=lhs, rhs=rhs, variables=vars_, text=text)
    return Problem(kind, expr=lhs, variables=vars_, text=text)
