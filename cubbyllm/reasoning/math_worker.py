"""math_worker -- the sandboxed side of `paneer.math` (order 0119): one process, JSON lines in and out.

Run only by `math_helper.MathHelper`, never imported by the server. It reads `{"text": ...}` lines, parses each with
`math_parse` (a grammar: no `eval`, `exec` or `sympify` on any text) and answers with SymPy, exactly (rationals), as
strings `math_parse` reads back. Before the first request it warms SymPy's lazy imports, then installs an audit hook
that refuses opening a file for writing, sockets, subprocesses and `exec`/`compile` of new code, so the process
touches no file and no network while it computes; the helper caps its wall time and memory from outside.

Kinds: evaluate (a number), solve (one variable, a polynomial of degree 1 to 4: its roots with multiplicity, and the
degree), expand, factor, simplify (one or two variables), and `paneer.logic`'s systems (`math_logic`: Z3's model or
its unsat core), and order 0121's constraint sets (a text headed ``constraints:``, `constraints.solve`: Z3 over the
rationals). Anything else: `{"ok": false, "why": ...}`. The sandbox refuses loading a new library
(`ctypes.dlopen`) but not ctypes calls, which Z3 makes into the library it loaded while warming.

Wired: STANDALONE (spawned by `math_helper`).
"""
from __future__ import annotations

import contextlib
import json
import sys

__wiring__ = "STANDALONE"

MAX_DEGREE = 4
_BLOCKED = ("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile",
            "ctypes.dlopen", "winreg.", "urllib.", "http.", "ftplib.", "smtplib.", "shutil.")


def _audit(event: str, args) -> None:
    if event.startswith(_BLOCKED):
        raise RuntimeError(f"sandbox: {event}")
    if event == "open":
        mode = args[1] if len(args) > 1 and isinstance(args[1], str) else "r"
        if any(c in mode for c in "wax+"):
            raise RuntimeError("sandbox: open for writing")
    if event in ("exec", "compile") and sys._sandboxed:      # type: ignore[attr-defined]
        raise RuntimeError(f"sandbox: {event}")


def answer(text: str) -> dict:
    import sympy as S
    from cubbyllm.reasoning.math_parse import parse
    if text.startswith("constraints:\n"):                  # order 0121: a filled constraint set, Z3 over the rationals
        from cubbyllm.reasoning.constraints import solve
        return solve(text[len("constraints:\n"):])
    p = parse(text)
    if p is None:
        from cubbyllm.reasoning.math_logic import parse_system, solve_system
        sys_ = parse_system(text)
        if sys_ is not None:
            from cubbyllm.reasoning.math_logic import z3_missing
            why = z3_missing()                        # absent, or a libz3 the OS denies (Z3Exception): refused
            return {"ok": False, "why": why} if why else solve_system(sys_)
        return {"ok": False, "why": "not mathematics the grammar reads"}
    s = S.sstr
    if p.kind == "evaluate":
        v = p.expr.doit()
        return {"ok": True, "kind": "evaluate", "value": s(v), "rational": bool(v.is_Rational)}
    if p.kind == "solve":
        x = S.Symbol(p.variables[0])
        e = S.expand(p.lhs.doit() - p.rhs.doit())
        try:
            poly = S.Poly(e, x)
        except S.PolynomialError:
            return {"ok": False, "why": "not a polynomial equation"}
        deg = poly.degree()
        if not 1 <= deg <= MAX_DEGREE:
            return {"ok": False, "why": f"degree {deg} (1 to {MAX_DEGREE})"}
        roots = S.roots(poly)
        return {"ok": True, "kind": "solve", "variable": p.variables[0], "degree": deg,
                "lhs": s(p.lhs.doit()), "rhs": s(p.rhs.doit()),
                "roots": [[s(r), int(m)] for r, m in sorted(roots.items(), key=lambda rm: S.default_sort_key(rm[0]))]}
    form = p.expr.doit()
    out = {"expand": S.expand, "factor": S.factor, "simplify": S.simplify}[p.kind](form)
    return {"ok": True, "kind": p.kind, "given": s(form), "form": s(out), "variables": list(p.variables)}


def warm() -> None:
    """SymPy imports parts of itself lazily: run each kind once before the sandbox closes. A kind whose library will
    not load (a libz3 the OS denies) stays cold: its requests are refused with the reason, and the other kinds run."""
    for t in ("1/3 + 1/4", "solve x^2 - 1 = 0", "solve x^4 - 2 = 0", "expand (x+1)^2", "factor x^2 - 1",
              "simplify (x^2 - 1)/(x - 1)", "√2 + 1", "x + y = 3, x - y = 1", "x + y = 3, x + y = 4",
              "constraints:\nUnknowns: a, b\na = b + 2 / 4\na + b = 3\nFind: a\n"):
        try:
            with contextlib.redirect_stdout(sys.stderr):
                answer(t)
        except Exception:                             # noqa: BLE001 -- that kind is refused later, with its reason
            pass


def main() -> None:
    channel, sys.stdout = sys.stdout, sys.stderr      # a library's print (z3's "Could not find libz3") never reaches
    warm()                                            # the answers' channel
    from cubbyllm.reasoning import math_logic
    math_logic.DENIED = math_logic.z3_missing()       # why z3 is out, if it is: kept for the refusals
    sys._sandboxed = False                            # type: ignore[attr-defined]
    sys.addaudithook(_audit)
    sys._sandboxed = True                             # type: ignore[attr-defined]
    for line in sys.stdin:
        try:
            out = answer(json.loads(line)["text"])
        except Exception as e:                        # noqa: BLE001 -- a refusal, with its reason
            out = {"ok": False, "why": f"{type(e).__name__}: {str(e)[:120]}"}
        channel.write(json.dumps(out) + "\n")
        channel.flush()


if __name__ == "__main__":
    main()
