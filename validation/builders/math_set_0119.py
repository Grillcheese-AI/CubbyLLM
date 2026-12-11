"""Order 0119's held set: rule-generated maths questions, seeded, English and French, with gold computed here in
Python's exact `Fraction` (never by the helper, never by a model). 500 of each kind:

  arith_int, arith_dec (2 to 5 numbers, + - * and brackets), fraction, percent, linear, quadratic (integer roots),
  expand (a product of two binomials), system (square linear, 2 to 4 integer unknowns, one solution),
  system_none (the same with a constraint that contradicts the others: no solution).

    python validation/builders/math_set_0119.py --out validation/logs/math_set_0119.jsonl [--n 500 --seed 119]

Each row: {"id", "kind", "lang", "q", "gold"}; gold is a string fraction, a sorted root list, the expansion's
coefficients (x^2, x, 1), a {var: value} model, or the names of the constraints that conflict.
"""
from __future__ import annotations

import argparse
import json
import random
from fractions import Fraction as F

EN = {"what": "what is {e}", "solve": "solve {e}", "expand": "expand {e}", "pct": "what is {p}% of {n}",
      "system": "solve {e}"}
FR = {"what": "combien font {e}", "solve": "résous {e}", "expand": "développe {e}", "pct": "calcule {p} % de {n}",
      "system": "résous {e}"}
VARS = "xyzw"


def _num(r, dec: bool) -> tuple[str, F]:
    if dec and r.random() < 0.6:
        v = F(r.randint(1, 999), 10 ** r.randint(1, 2))
        s = f"{float(v):.2f}".rstrip("0").rstrip(".")
        return s, F(s)
    v = r.randint(1, 99)
    return str(v), F(v)


def arith(r, dec: bool):
    n = r.randint(2, 5)
    txt, val = _num(r, dec)
    for _ in range(n - 1):
        op = r.choice("+-*")
        s, v = _num(r, dec)
        if op == "*":                                           # a bracketed product of what came before
            txt, val = (f"({txt}) * {s}" if any(o in txt for o in "+-*") else f"{txt} * {s}"), val * v
        else:
            txt, val = f"{txt} {op} {s}", (val + v if op == "+" else val - v)
    return txt, str(val)


def fraction(r):
    a, b = F(r.randint(1, 12), r.randint(2, 12)), F(r.randint(1, 12), r.randint(2, 12))
    op = r.choice("+-*")
    v = a + b if op == "+" else a - b if op == "-" else a * b
    fa = f"{a.numerator}/{a.denominator}" if a.denominator > 1 else str(a)
    fb = f"{b.numerator}/{b.denominator}" if b.denominator > 1 else str(b)
    return f"{fa} {op} {fb}", str(v)


def _lin(coefs: list[int], vs: str) -> str:
    out = ""
    for c, v in zip(coefs, vs):
        if c == 0:
            continue
        term = (v if abs(c) == 1 else f"{abs(c)}{v}")
        out += (("-" if c < 0 else "") + term) if not out else ((" - " if c < 0 else " + ") + term)
    return out or "0"


def linear(r):
    a, root = r.choice([i for i in range(-9, 10) if i]), F(r.randint(-30, 30), r.choice([1, 1, 1, 2, 3]))
    b = r.randint(-20, 20)
    c = a * root + b
    if c.denominator != 1:
        return linear(r)
    lhs = _lin([a], "x") + (f" + {b}" if b > 0 else f" - {-b}" if b < 0 else "")
    return f"{lhs} = {c}", [str(root)]


def quadratic(r):
    p, q = r.randint(-9, 9), r.randint(-9, 9)
    b, c = -(p + q), p * q
    e = "x^2" + (f" + {b}x" if b > 0 else f" - {-b}x" if b < 0 else "") + (f" + {c}" if c > 0 else f" - {-c}" if c < 0 else "")
    return f"{e} = 0", sorted({str(p), str(q)}, key=lambda s: int(s))


def expand(r):
    a, b, c, d = (r.choice([i for i in range(-6, 7) if i]) for _ in range(4))
    def bi(k, m):
        return f"({_lin([k], 'x')} {'+' if m > 0 else '-'} {abs(m)})"
    return f"{bi(a, b)}{bi(c, d)}", [a * c, a * d + b * c, b * d]


def system(r, none: bool):
    n = r.randint(2, 4)
    vs = VARS[:n] if n < 4 else "wxyz"
    while True:
        m = [[r.randint(-5, 5) for _ in range(n)] for _ in range(n)]
        if _det(m) != 0 and all(any(row) for row in m):
            break
    sol = [r.randint(-9, 9) for _ in range(n)]
    rhs = [sum(a * s for a, s in zip(row, sol)) for row in m]
    rows = list(zip(m, rhs))
    gold = {v: str(s) for v, s in zip(vs, sol)}
    if none:                     # the last row becomes a combination of the others with its right side off by one
        k = r.choice([-1, 1])
        rows[-1] = (([a + b for a, b in zip(m[0], m[1])], rhs[0] + rhs[1] + k) if n > 2
                    else ([2 * a for a in m[0]], 2 * rhs[0] + k))
        gold = "conflict"
    return ", ".join(f"{_lin(row, vs)} = {c}" for row, c in rows), gold


def _det(m):
    if len(m) == 1:
        return m[0][0]
    return sum((-1) ** j * m[0][j] * _det([row[:j] + row[j + 1:] for row in m[1:]]) for j in range(len(m)))


def rows(n: int, seed: int):
    r = random.Random(seed)
    kinds = ["arith_int", "arith_dec", "fraction", "percent", "linear", "quadratic", "expand", "system", "system_none"]
    out = []
    for kind in kinds:
        for i in range(n):
            lang = "fr" if i % 2 else "en"
            T = FR if lang == "fr" else EN
            if kind.startswith("arith"):
                e, g = arith(r, kind == "arith_dec")
                q = T["what"].format(e=e if lang == "en" else e.replace(".", ","))
            elif kind == "fraction":
                e, g = fraction(r)
                q = T["what"].format(e=e)
            elif kind == "percent":
                p, base = r.choice([5, 10, 12, 15, 20, 25, 30, 40, 50, 75]), r.randint(1, 400)
                q, g = T["pct"].format(p=p, n=base), str(F(p, 100) * base)
            elif kind in ("linear", "quadratic"):
                e, g = (linear if kind == "linear" else quadratic)(r)
                q = T["solve"].format(e=e)
            elif kind == "expand":
                e, g = expand(r)
                q = T["expand"].format(e=e)
            else:
                e, g = system(r, kind == "system_none")
                q = T["system"].format(e=e if lang == "en" else e.replace(", ", " et ", 1))
            out.append({"id": f"0119:{kind}:{i:03d}", "kind": kind, "lang": lang, "q": q, "gold": g})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--seed", type=int, default=119)
    a = ap.parse_args(argv)
    got = rows(a.n, a.seed)
    with open(a.out, "w", encoding="utf-8") as f:
        for row in got:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{len(got)} rows -> {a.out}")


if __name__ == "__main__":
    main()
