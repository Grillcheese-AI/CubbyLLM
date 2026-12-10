"""math_check -- the VM checks what `paneer.math` proposed (order 0119); only a checked answer is said.

The VM is exact only on 64-bit integers (add, sub, mul; the inventory in 0119's Report: `quantity` is i64 or f64, no
rationals, no power, no root, and the served build truncates decimals in comparisons). So every check is an integer
program: each node of the expression tree becomes two registers, its numerator and its denominator
(a/b + c/d = (ad + cb)/bd, a/b * c/d = ac/bd, a power by repeated products, 1/x by swapping), and the program returns
one integer the host compares with "0" or with "not 0". The host mirrors the same integers in Python only to refuse a
check that would leave the VM's range (|x| > 2^62: the VM wraps silently); the verdict is the VM's result.

- **evaluate:** the tree's N and D in the VM; the proposal p/q holds when N*q - D*p is 0 and D is not 0. A square
  root is checked by squaring: the host proposes the exact root of a perfect square, the VM checks r*r against it;
  an irrational root is refused (the VM cannot check it).
- **solve:** each rational root substituted makes lhs - rhs 0 in the VM; the roots are "all" only when their count
  with multiplicity is the degree and lhs - rhs equals c * prod (x - r)^m at degree + 1 points in the VM (two
  polynomials of degree n that agree at n + 1 points are the same, so this is exact). An irrational root: refused.
- **expand, factor, simplify:** the given and the proposed forms agree at 16 rational points in the VM (cross
  products, no zero denominator): "equal at points" (0086's name), said as such.

Wired: STANDALONE (order 0119; `math_turn` calls it behind `CB_MATH_HELPER=1`).
"""
from __future__ import annotations

import random
from fractions import Fraction
from math import isqrt

__wiring__ = "STANDALONE"

LIMIT = 1 << 62
POINTS = 16


class Uncheckable(ValueError):
    """The VM cannot check this (an irrational root, a value past its range, a node it has no step for)."""


class _Program:
    """Registers s0, s1, ... of integer steps the VM runs; `val` mirrors each for the range guard."""

    def __init__(self):
        self.lines, self.val, self.k = [], {}, 0

    def _new(self, v: int) -> str:
        if abs(v) > LIMIT:
            raise Uncheckable("past the VM's integer range")
        r = f"s{self.k}"
        self.k += 1
        self.val[r] = v
        return r

    def lit(self, v: int) -> str:
        r = self._new(v)
        self.lines.append(f"create {r} : quantity;")
        self.lines.append(f"assign {r} = {v};" if v >= 0 else f"assign {r} = 0;\n        sub {r}, {-v};")
        return r

    def _op(self, op: str, a: str, b: str, v: int) -> str:
        r = self._new(v)
        self.lines += [f"create {r} : quantity;", f"assign {r} = 0;", f"add {r}, {a};", f"{op} {r}, {b};"]
        return r

    def add(self, a, b):
        return self._op("add", a, b, self.val[a] + self.val[b])

    def sub(self, a, b):
        return self._op("sub", a, b, self.val[a] - self.val[b])

    def mul(self, a, b):
        return self._op("mul", a, b, self.val[a] * self.val[b])

    def source(self, out: str) -> str:
        from .step_loop import PROGRAM_HEAD, INDENT
        body = "".join(f"{INDENT}{l}\n" for l in "\n".join(self.lines).split("\n"))
        return (PROGRAM_HEAD.format(name="MATHCHECK") + body +
                f"{INDENT}sum {out};\n{INDENT}query {out};\n{INDENT}return {out};\n    }}\n}}\n")


def _frac(p: _Program, e, at: dict) -> tuple[str, str]:
    """The node as (numerator register, denominator register)."""
    import sympy as S
    if e.is_Symbol:
        if e.name not in at:
            raise Uncheckable(f"no value for {e.name}")
        return _frac(p, S.Rational(at[e.name]), at)
    if e.is_Rational:
        return p.lit(int(e.p)), p.lit(int(e.q))
    if e.is_Add:
        n, d = _frac(p, e.args[0], at)
        for a in e.args[1:]:
            n2, d2 = _frac(p, a, at)
            n, d = p.add(p.mul(n, d2), p.mul(n2, d)), p.mul(d, d2)
        return n, d
    if e.is_Mul:
        n, d = _frac(p, e.args[0], at)
        for a in e.args[1:]:
            n2, d2 = _frac(p, a, at)
            n, d = p.mul(n, n2), p.mul(d, d2)
        return n, d
    if e.is_Pow and e.exp.is_Integer:
        k = int(e.exp)
        if abs(k) > 64:
            raise Uncheckable("an exponent past 64")
        bn, bd = _frac(p, e.base, at)
        n, d = p.lit(1), p.lit(1)
        for _ in range(abs(k)):
            n, d = p.mul(n, bn), p.mul(d, bd)
        return (n, d) if k >= 0 else (d, n)
    if e.is_Pow and e.exp == S.Rational(1, 2):
        return _root(p, e.base, at)
    raise Uncheckable(f"no step for {type(e).__name__}")


def _root(p: _Program, base, at: dict) -> tuple[str, str]:
    """The exact square root of a rational base, proposed by the host and squared back by the VM."""
    import sympy as S
    b = Fraction(str(base.subs({S.Symbol(k): S.Rational(v) for k, v in at.items()}).doit()))
    if b < 0:
        raise Uncheckable("the root of a negative number")
    rn, rd = isqrt(b.numerator), isqrt(b.denominator)
    if rn * rn != b.numerator or rd * rd != b.denominator:
        raise Uncheckable("an irrational root")
    bn, bd = _frac(p, base, at)
    n, d = p.lit(rn), p.lit(rd)
    p.pending.append((p.sub(p.mul(p.mul(n, n), bd), p.mul(p.mul(d, d), bn)), "zero"))   # r^2 * bd - rd^2 * bn = 0
    return n, d


def _run(vm, p: _Program, out: str) -> int | None:
    ok, res = vm(p.source(out))
    try:
        return int(str(res)) if ok else None
    except ValueError:
        return None


WANTS = {"zero": lambda v: v == 0, "nonzero": lambda v: v != 0, "pos": lambda v: v > 0, "neg": lambda v: v < 0,
         "nonneg": lambda v: v >= 0, "nonpos": lambda v: v <= 0}


def _checks(vm, build) -> tuple[bool, str]:
    """Run `build(p) -> [(register, want)]` and every pending root check, each a VM run; `want` is one of `WANTS`,
    read off the integer the VM returned."""
    p = _Program()
    p.pending = []
    wants = build(p) + p.pending
    for reg, want in wants:
        got = _run(vm, p, reg)
        if got is None:
            return False, "the VM did not run the check"
        if not WANTS[want](got):
            return False, f"the VM's check gave {got}, wanted {want}"
    return True, f"{len(wants)} VM checks"


def check_value(vm, expr, value) -> tuple[bool, str]:
    """`expr` (a tree, no variables) equals the rational `value`, in the VM."""
    import sympy as S
    v = S.Rational(value)

    def build(p):
        n, d = _frac(p, expr, {})
        return [(p.sub(p.mul(n, p.lit(int(v.q))), p.mul(d, p.lit(int(v.p)))), "zero"), (d, "nonzero")]
    return _checks(vm, build)


def check_root(vm, lhs, rhs, var: str, root) -> tuple[bool, str]:
    """`root` substituted for `var` makes lhs and rhs equal, in the VM."""
    import sympy as S
    diff = S.Add(lhs, S.Mul(S.Integer(-1), rhs, evaluate=False), evaluate=False)

    def build(p):
        n, d = _frac(p, diff, {var: S.Rational(root)})
        return [(n, "zero"), (d, "nonzero")]
    return _checks(vm, build)


def points(variables, n: int = POINTS, seed: int = 119) -> list[dict]:
    rng = random.Random(seed)
    return [{v: Fraction(rng.randint(-9, 9), rng.randint(1, 4)) for v in variables} for _ in range(n)]


def check_same(vm, a, b, variables, n: int = POINTS) -> tuple[bool, str]:
    """Forms `a` and `b` agree at `n` rational points (no zero denominator at a point; such a point is skipped and
    another drawn), each in the VM: a_n * b_d - b_n * a_d is 0."""
    done, tries = 0, 0
    for at in points(variables, n * 4):
        tries += 1
        try:
            p = _Program()
            p.pending = []
            an, ad = _frac(p, a, at)
            bn, bd = _frac(p, b, at)
        except Uncheckable:
            raise
        if p.val[ad] == 0 or p.val[bd] == 0:
            continue                                      # a pole of either form: not a point to compare at

        def build(q, at=at):
            an, ad = _frac(q, a, at)
            bn, bd = _frac(q, b, at)
            return [(q.sub(q.mul(an, bd), q.mul(bn, ad)), "zero"), (ad, "nonzero"), (bd, "nonzero")]
        ok, why = _checks(vm, build)
        if not ok:
            return False, f"at {at}: {why}"
        done += 1
        if done == n:
            return True, f"equal at {n} points"
    return False, f"only {done} of {n} points without a pole in {tries}"
