"""math_logic -- `paneer.logic` (order 0119, step 6): integer constraint systems, Z3 proposes, the VM checks.

`parse_system(text)` reads a system by the same grammar as `math_parse` (no `eval`: Nick's example's
`eval(..., {"__builtins__": None})` is escapable, so nothing here touches Python's evaluator): constraints split by
`,`, `;`, "and" / "et", each `lhs op rhs` with op one of = != < <= > >= (and ≤ ≥ ≠), over one to four single-letter
integer unknowns. `solve_system(system)` runs in the sandboxed worker: the constraints become Z3 integer terms built
from the tree (never from text), each tracked by its name, so an unsatisfiable system comes back with Z3's unsat core.

The VM's part (`check_model`, `unique`): every constraint with the model's values substituted is computed in the VM's
exact integers (numerator and denominator, as `math_check`), and its sign read off the VM's result; a model is said
only when every constraint holds there. It is **the** solution only when the system is square and linear and the
VM computes a non-zero determinant of its coefficients (Laplace expansion in integer steps); otherwise **a** solution.
"No solution" is not something the VM can check: it is said as a refusal that names the conflicting constraints.

Wired: STANDALONE (order 0119; `math_worker` solves, `math_turn` checks behind `CB_MATH_HELPER=1`).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import math_check as C
from .math_parse import COMMANDS, NotMath, _Parser, tokens

__wiring__ = "STANDALONE"

OPS = {"=": "=", "!=": "!=", "≠": "!=", "<": "<", "<=": "<=", "≤": "<=", ">": ">", ">=": ">=", "≥": ">="}
WANT = {"=": "zero", "!=": "nonzero", "<": "neg", "<=": "nonpos", ">": "pos", ">=": "nonneg"}
MAX_UNKNOWNS = 4
_LEAD = {"find", "trouve", "trouver", "system", "système", "systeme"}


@dataclass
class System:
    constraints: list = field(default_factory=list)     # (name, lhs tree, op, rhs tree, the constraint as written)
    variables: tuple = field(default_factory=tuple)


def parse_system(text: str) -> System | None:
    """Two or more constraints, or one inequality, over 1 to 4 integer unknowns; None otherwise."""
    from .math_render import plain
    body = text.strip().rstrip("?!. ")
    head = body.split(None, 1)
    if head and (head[0].lower().rstrip(":") in COMMANDS or head[0].lower() in _LEAD):
        body = head[1] if len(head) > 1 else ""
    try:
        toks = tokens(body)
    except NotMath:
        return None
    parts, cur = [], []
    for t in toks:
        if t[1] in (",", ";") or t == ("word", "and"):
            parts.append(cur)
            cur = []
        else:
            cur.append(t)
    parts.append(cur)
    out, names = System(), []
    for k, part in enumerate(p for p in parts if p):
        cmp = [j for j, t in enumerate(part) if t[1] in OPS]
        if len(cmp) != 1:
            return None
        j = cmp[0]
        try:
            a, b = _Parser(part[:j]), _Parser(part[j + 1:])
            lhs, rhs = a.expr(), b.expr()
            if a.i != j or b.i != len(part) - j - 1:
                return None
        except NotMath:
            return None
        for v in a.vars + b.vars:
            if v not in names:
                names.append(v)
        op = OPS[part[j][1]]
        out.constraints.append((f"c{k + 1}", lhs, op, rhs, f"{plain(lhs)} {op} {plain(rhs)}"))
    if not out.constraints or not 1 <= len(names) <= MAX_UNKNOWNS:
        return None
    if len(out.constraints) == 1 and out.constraints[0][2] == "=":
        return None                                   # one equation: math_parse's solve
    out.variables = tuple(names)
    return out


NO_Z3 = "no Z3 here (z3-solver)"
DENIED: str | None = None   # the worker's verdict, taken before its sandbox closes (math_worker.main); else None


def z3_missing() -> str | None:
    """None when z3 loads; else the reason to refuse with. ImportError when z3-solver is absent, and any other error
    when its libz3 will not load (``Z3Exception``: an antivirus or the OS denying the DLL, as Bitdefender did on
    2026-12-11); z3's own print about it goes to stderr, never to the worker's answers."""
    if DENIED:                                              # a retry inside the sandbox would only name the sandbox
        return DENIED
    import contextlib
    import sys
    try:
        with contextlib.redirect_stdout(sys.stderr):
            import z3  # noqa: F401
    except Exception as e:                                  # noqa: BLE001 -- the refusal names it
        return f"{NO_Z3}: {type(e).__name__}"
    return None


def _z3(e, env):
    """A SymPy tree as a Z3 integer term; a rational coefficient keeps the term rational (Z3's ToReal), checked by
    the VM afterwards either way."""
    import z3
    if e.is_Integer:
        return z3.IntVal(int(e))
    if e.is_Rational:
        return z3.Q(int(e.p), int(e.q))
    if e.is_Symbol:
        return env[e.name]
    if e.is_Add:
        out = _z3(e.args[0], env)
        for a in e.args[1:]:
            out = out + _z3(a, env)
        return out
    if e.is_Mul:
        out = _z3(e.args[0], env)
        for a in e.args[1:]:
            out = out * _z3(a, env)
        return out
    if e.is_Pow and e.exp.is_Integer and 0 <= int(e.exp) <= 8:
        b, out = _z3(e.base, env), z3.IntVal(1)
        for _ in range(int(e.exp)):
            out = out * b
        return out
    if e.is_Pow and e.exp == -1:
        return 1 / z3.ToReal(_z3(e.base, env))
    raise C.Uncheckable(f"no Z3 term for {type(e).__name__}")


def solve_system(sys_: System, timeout_ms: int = 1500) -> dict:
    """Z3 over the system: a model ({var: int}), or the unsat core's constraints by name; in the worker."""
    import z3
    env = {v: z3.Int(v) for v in sys_.variables}
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    rel = {"=": lambda a, b: a == b, "!=": lambda a, b: a != b, "<": lambda a, b: a < b, "<=": lambda a, b: a <= b,
           ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}
    for name, lhs, op, rhs, _ in sys_.constraints:
        s.assert_and_track(rel[op](_z3(lhs, env), _z3(rhs, env)), name)
    got = s.check()
    if got == z3.sat:
        m = s.model()
        return {"ok": True, "kind": "logic", "sat": True,
                "model": {v: str(m.eval(env[v], model_completion=True)) for v in sys_.variables}}
    if got == z3.unsat:
        return {"ok": True, "kind": "logic", "sat": False, "core": sorted(str(c) for c in s.unsat_core())}
    return {"ok": False, "why": f"Z3: {got}"}


def check_model(vm, sys_: System, model: dict) -> tuple[bool, str]:
    """Every constraint holds with the model's values, in the VM (the sign of N*D read off the VM's integer)."""
    import sympy as S
    at = {v: S.Rational(model[v]) for v in sys_.variables}
    for name, lhs, op, rhs, said in sys_.constraints:
        diff = S.Add(lhs, S.Mul(S.Integer(-1), rhs, evaluate=False), evaluate=False)

        def build(p, diff=diff, op=op):
            n, d = C._frac(p, diff, at)
            return [(p.mul(n, d), WANT[op]), (d, "nonzero")]
        ok, why = C._checks(vm, build)
        if not ok:
            return False, f"{name} ({said}) does not hold: {why}"
    return True, f"{len(sys_.constraints)} constraints hold in the VM"


def unique(vm, sys_: System) -> tuple[bool, str]:
    """The system is square and linear and the VM's determinant of its coefficients is not 0."""
    import sympy as S
    xs = [S.Symbol(v) for v in sys_.variables]
    if len(sys_.constraints) != len(xs) or any(op != "=" for _, _, op, _, _ in sys_.constraints):
        return False, "not a square system of equations"
    rows = []
    for _, lhs, _, rhs, _ in sys_.constraints:
        e = S.expand(lhs.doit() - rhs.doit())
        try:
            poly = S.Poly(e, *xs)
        except S.PolynomialError:
            return False, "not linear"
        if poly.total_degree() > 1:
            return False, "not linear"
        coef = [poly.coeff_monomial(x) for x in xs]
        scale = S.ilcm(*[c.q for c in coef]) if coef else 1
        rows.append([int(c * scale) for c in coef])

    def build(p):
        return [(_det(p, [[p.lit(c) for c in r] for r in rows]), "nonzero")]
    ok, why = C._checks(vm, build)
    return (True, "the VM's determinant is not 0") if ok else (False, f"the determinant: {why}")


def _det(p, m: list) -> str:
    if len(m) == 1:
        return m[0][0]
    if len(m) == 2:
        return p.sub(p.mul(m[0][0], m[1][1]), p.mul(m[0][1], m[1][0]))
    total = None
    for j, a in enumerate(m[0]):
        minor = [r[:j] + r[j + 1:] for r in m[1:]]
        term = p.mul(a, _det(p, minor))
        total = term if total is None else (p.add(total, term) if j % 2 == 0 else p.sub(total, term))
    return total
