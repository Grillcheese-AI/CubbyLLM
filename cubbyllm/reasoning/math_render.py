"""math_render -- the working shown as a mathematician writes it, `x = expression = substituted = value` (order 0119).

The order named latexexpr (Nick's link) on one condition: that it passes the VM's values through unchanged. It does
not: `Variable(value=...)` stores `float(value)` and prints with `%g` (17/12 becomes 1.41667), so it is not used and
this renderer writes the same form. It prints the trees the parser built, as the user wrote them (nothing evaluated:
`3/4 + 2/3`, not `17/12`), and the values the VM checked, exactly (fractions stay fractions).

`plain(e)` is the reply's form (`x^2 - x - 2`, `3/4 + 2/3`, `√16`); `latex(e)` the audit view's and "show the work"'s
(`\\frac{3}{4} + \\frac{2}{3}`); `work(steps)` the lines, one per certified step, each `name = expression = value`.

Wired: STANDALONE (order 0119; `math_turn` calls it).
"""
from __future__ import annotations

__wiring__ = "STANDALONE"


def _neg(e):
    """(True, t) when e is -1 * t as the parser builds a subtraction or a negative."""
    if e.is_Mul and e.args and e.args[0] == -1:
        rest = e.args[1:]
        import sympy as S
        return True, rest[0] if len(rest) == 1 else S.Mul(*rest, evaluate=False)
    if e.is_Rational and e < 0:
        return True, -e
    return False, e


def _inv(e):
    """(True, b) when e is b^-1 (a division as the parser builds it)."""
    return (True, e.base) if e.is_Pow and e.exp == -1 else (False, e)


def _p(e, tex: bool, wrap_add: bool = True, wrap_mul: bool = False) -> str:
    s = _r(e, tex)
    if (e.is_Add and wrap_add) or (wrap_mul and (e.is_Mul or (e.is_Rational and not e.is_Integer and not tex))) \
            or (e.is_Rational and e < 0) or (e.is_Mul and _neg(e)[0]):
        return (r"\left(" + s + r"\right)") if tex else f"({s})"
    return s


def _r(e, tex: bool) -> str:
    if e.is_Integer:
        return str(int(e))
    if e.is_Rational:
        return (r"\frac{%d}{%d}" % (e.p, e.q)) if tex else f"{e.p}/{e.q}"
    if e.is_Symbol:
        if e.name in _AT:                                 # a root substituted: written in brackets, as checked
            v = _AT[e.name]
            return (r"\left(" if tex else "(") + _r(v, tex) + (r"\right)" if tex else ")")
        return e.name
    if e.is_Add:
        out = []
        for i, a in enumerate(_flat(e, "is_Add")):
            neg, t = _neg(a)
            s = _p(t, tex, wrap_add=True)
            out.append((" - " if i else "-") + s if neg else (" + " if i else "") + s)
        return "".join(out)
    if e.is_Mul:
        neg, t = _neg(e)
        if neg:
            return "-" + _p(t, tex, wrap_add=True)
        num, den = [], []
        for a in _flat(e, "is_Mul"):
            inv, b = _inv(a)
            (den if inv else num).append(b)
        if not den:
            return _join(num, tex)
        if tex:
            return r"\frac{%s}{%s}" % (_side(num, tex, False), _side(den, tex, False))
        return f"{_side(num, tex, True)}/{_side(den, tex, True)}"
    if e.is_Pow:
        import sympy as S
        if e.exp == S.Rational(1, 2):
            return (r"\sqrt{%s}" % _r(e.base, tex)) if tex else "√" + _p(e.base, tex, wrap_mul=True)
        if e.exp == -1:
            return (r"\frac{1}{%s}" % _r(e.base, tex)) if tex else "1/" + _p(e.base, tex, wrap_mul=True)
        base = _p(e.base, tex, wrap_mul=True)
        return (f"{base}^{{{_r(e.exp, tex)}}}" if tex else f"{base}^{_p(e.exp, tex, wrap_mul=True)}")
    raise ValueError(f"no form for {type(e).__name__}")


def _flat(e, kind: str) -> list:
    """The parser nests left to right (((a + b) + c)); a sum or a product is written flat. A negated or divided
    part stays a part (its own Mul or Pow), so its brackets stay."""
    out = []
    for a in e.args:
        if getattr(a, kind) and not (kind == "is_Mul" and _neg(a)[0]):
            out.extend(_flat(a, kind))
        else:
            out.append(a)
    return out


def _side(parts, tex: bool, bracket: bool) -> str:
    """One side of a division: bracketed (plain form) when it is a sum or more than one factor."""
    if not parts:
        return "1"
    s = _r(parts[0], tex) if len(parts) == 1 else _join(parts, tex)
    many = len(parts) > 1 or parts[0].is_Add or (parts[0].is_Mul and not tex)
    return f"({s})" if bracket and many else s


def _join(parts, tex: bool) -> str:
    """A product: a number after anything is written with a sign (2 × 3, x × 2), the rest side by side (2x, 3(x + 1))."""
    out = ""
    for i, a in enumerate(parts):
        s = _p(a, tex, wrap_add=True)
        out = s if not i else out + ((r" \cdot " if tex else " × ") + s if a.is_Number else s)
    return out


_AT: dict = {}


def plain(e, at: dict | None = None) -> str:
    """The plain form; `at` writes a variable as its value in brackets (a root substituted)."""
    return _with(e, False, at)


def latex(e, at: dict | None = None) -> str:
    return _with(e, True, at)


def _with(e, tex: bool, at: dict | None) -> str:
    import sympy as S
    _AT.clear()
    _AT.update({k: S.Rational(v) for k, v in (at or {}).items()})
    try:
        return _r(e, tex)
    finally:
        _AT.clear()


def work(steps: list[dict], tex: bool = False) -> list[str]:
    """Each certified step, one line: `name = expression = substituted = value` (the parts it has).
    A step: {"name": str, "expr": tree, "at": {var: value} or None, "value": tree} -- the value the VM checked;
    a name ending in ":" is a label ("x = 4:"), any other is the step's own name ("x = ...")."""
    f = latex if tex else plain
    lines = []
    for st in steps:
        parts = [f(st["expr"])]
        if st.get("at"):
            parts.append(f(st["expr"], st["at"]))
        parts.append(f(st["value"]))
        name = st.get("name") or ""
        head = "" if not name else (name + " " if name.endswith(":") else name + " = ")
        lines.append(head + " = ".join(parts))
    return lines
