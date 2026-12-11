"""constraints -- order 0121: a word problem stated as constraints; Z3 (0119's helper) solves, the VM certifies.

The emitter reads the question with its numbers as the host's slots (``[N1: 10]``, as `emitter_data.slot_record`
places them) and writes, after ``Constraints:``, the unknowns, one equation a line over unknowns and slots, and the
unknown asked for (`render`):

    Unknowns: s0, s1
    s0 = $N1 - $N2
    s1 = s0 - $N3
    Find: s1

No digit of the question is copied by the model; a unit fact the arithmetic world holds is a slot too
(``[K1 = 60 minutes per hour]``); a constant neither holds (halving's 2) is written.
The host fills the slots (`fill`), 0119's sandboxed worker solves the filled set with Z3 over the rationals
(`solve`, routed by ``constraints:`` at the head of the text), and the VM certifies (`certify`): every equation with
the model's values substituted is computed in the VM's exact integers (`math_logic.check_model`), and the answer is
**the** answer only when the set is shown unique: every unknown defined by exactly one equation ``v = f(others)``
whose definitions have no cycle (a value computed from the slots in order: the step loop's certificate, as a set),
or a square linear set whose determinant the VM computes non-zero (`math_logic.unique`, the bat and the ball).
Anything else is refused, with its cause. Certified is not correct: a set the emitter wrote wrong can hold.

`from_program` converts one of TinyGSM's slot-form step programs by rule: each block is one equation, its ops
applied left to right as the VM applies them (brackets where the order needs them; ``assign 0; add s0`` is ``s0``),
its returned register the unknown asked for.

Wired: STANDALONE (order 0121's rows, `validation/builders/constraints_0121.py`, and its read,
`validation/exp_0121_read.py`; `math_worker` routes ``constraints:`` texts here).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

__wiring__ = "STANDALONE"

HEAD, TAIL, ROUTE = "Question:\n", "\nConstraints:\n", "constraints:\n"
MAX_UNKNOWNS = 12
_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_TOKEN = re.compile(r"\s*(?:(?P<num>\d+(?:\.\d+)?)|(?P<slot>\$[A-Z]\d+)|(?P<var>[a-z][a-z0-9_]*)|"
                    r"(?P<op>[-+*/()=]))")
_RETURN = re.compile(r"^\s*return\s+(?P<reg>s\d+)\s*;", re.M)
_SYM = {"add": "+", "sub": "-", "mul": "*", "div": "/"}


@dataclass
class Form:
    unknowns: tuple
    lines: list                     # the equations as written (slots kept)
    asked: str


def render(form: Form) -> str:
    return f"Unknowns: {', '.join(form.unknowns)}\n" + "".join(f"{ln}\n" for ln in form.lines) + f"Find: {form.asked}\n"


def _toks(line: str) -> list[tuple[str, str]] | None:
    out, at = [], 0
    while at < len(line):
        if not line[at:].strip():
            break
        m = _TOKEN.match(line, at)
        if not m or m.end() == at:
            return None
        out.append((m.lastgroup, m.group(m.lastgroup)))
        at = m.end()
    return out


def read(text: str) -> Form | None:
    """The emission (after ``Constraints:``) -> its form, or None when it is not one: an ``Unknowns:`` line of
    distinct names (1 to `MAX_UNKNOWNS`), equations (one ``=`` each) over declared names, slots and numbers, every
    unknown used, and ``Find:`` naming one of them. Text after the ``Find:`` line is ignored (the decode's tail)."""
    lines = [ln.strip() for ln in (text or "").strip().splitlines() if ln.strip()]
    if len(lines) < 3 or not lines[0].startswith("Unknowns:"):
        return None
    names = tuple(n.strip() for n in lines[0][len("Unknowns:"):].split(","))
    if not 1 <= len(names) <= MAX_UNKNOWNS or len(set(names)) != len(names) or not all(_NAME.match(n) for n in names):
        return None
    eqs, asked, used = [], None, set()
    for ln in lines[1:]:
        if ln.startswith("Find:"):
            asked = ln[len("Find:"):].strip()
            break
        toks = _toks(ln)
        if toks is None or sum(t == ("op", "=") for t in toks) != 1:
            return None
        used |= {v for k, v in toks if k == "var"}
        eqs.append(ln)
    if asked not in names or not eqs or not used <= set(names) or set(names) - used:
        return None
    return Form(names, eqs, asked)


def from_program(program: str) -> Form | None:
    """A slot-form step program (TinyGSM's, after `slot_record`) -> its form by rule; None when it has no block or
    returns no block's register."""
    from .step_loop import blocks_of
    blocks, ret = blocks_of(program), _RETURN.search(program or "")
    if not blocks or ret is None or ret.group("reg") not in {b.reg for b in blocks}:
        return None
    lines = []
    for b in blocks:
        ops = list(b.ops)
        if len(ops) >= 2 and ops[0] == ("assign", "0") and ops[1][0] == "add":
            ops = [("assign", ops[1][1])] + ops[2:]                  # the chaining idiom: 0 + s0 is s0
        if not ops or ops[0][0] != "assign":
            return None
        expr, prec = ops[0][1], 0
        for op, v in ops[1:]:
            if op in ("mul", "div") and prec == 1:
                expr = f"({expr})"
            expr, prec = f"{expr} {_SYM[op]} {v}", (1 if op in ("add", "sub") else 2)
        lines.append(f"{b.reg} = {expr}")
    return Form(tuple(b.reg for b in blocks), lines, ret.group("reg"))


def fill(form: Form, values: dict) -> str | None:
    """The form with each slot replaced by its value as the host reads it (`values`: slot id without ``$`` -> a
    number; written as `slots.canon` writes it, so 3.50 is 3.5); None when a slot is not the host's. A value is a
    literal of the set: any arithmetic on it is the VM's."""
    from .slots import canon
    out = []
    for ln in form.lines:
        bad = []

        def put(m):
            v = values.get(m.group(0)[1:])
            if v is None or not re.fullmatch(r"\d+(?:\.\d+)?", canon(v)):
                bad.append(m.group(0))
                return m.group(0)
            return canon(v)
        out.append(re.sub(r"\$[A-Z]\d+", put, ln))
        if bad:
            return None
    return render(Form(form.unknowns, out, form.asked))


def system(filled: str):
    """A filled form -> (`math_logic.System` of its equations, the unknown asked), or None."""
    from .math_logic import System
    from .math_parse import NotMath, _Parser
    f = read(filled)
    if f is None:
        return None
    out = System()
    for k, ln in enumerate(f.lines):
        toks = _toks(ln)
        if toks is None or any(t == "slot" for t, _ in toks):
            return None
        j = toks.index(("op", "="))
        try:
            a, b = _Parser(toks[:j]), _Parser(toks[j + 1:])
            lhs, rhs = a.expr(), b.expr()
            if a.i != j or b.i != len(toks) - j - 1:
                return None
        except (NotMath, ValueError, ZeroDivisionError):
            return None
        out.constraints.append((f"c{k + 1}", lhs, "=", rhs, ln))
    out.variables = tuple(f.unknowns)
    return out, f.asked


def _z3(e, env):
    """A tree as a Z3 real term (exact rationals; a division is a real division)."""
    import z3
    if e.is_Rational:
        return z3.Q(int(e.p), int(e.q)) if e.q != 1 else z3.RealVal(int(e.p))
    if e.is_Symbol:
        return env[e.name]
    if e.is_Add or e.is_Mul:
        out = _z3(e.args[0], env)
        for a in e.args[1:]:
            out = out + _z3(a, env) if e.is_Add else out * _z3(a, env)
        return out
    if e.is_Pow and e.exp == -1:
        return 1 / _z3(e.base, env)
    raise ValueError(f"no Z3 term for {type(e).__name__}")


def solve(filled: str, timeout_ms: int = 1500) -> dict:
    """Z3 over the filled set (in the worker): a model ({unknown: "p/q"}), or the unsat core by line; refused, with
    the reason, when z3 will not load (`math_logic.z3_missing`)."""
    from .math_logic import z3_missing
    why = z3_missing()
    if why:
        return {"ok": False, "why": why}
    import z3
    got = system(filled)
    if got is None:
        return {"ok": False, "why": "not a constraint set the grammar reads"}
    sys_, asked = got
    env = {v: z3.Real(v) for v in sys_.variables}
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    for name, lhs, _, rhs, _ in sys_.constraints:
        s.assert_and_track(_z3(lhs, env) == _z3(rhs, env), name)
    r = s.check()
    if r == z3.sat:
        m = s.model()
        val = {v: m.eval(env[v], model_completion=True) for v in sys_.variables}
        if not all(z3.is_rational_value(x) for x in val.values()):
            return {"ok": False, "why": "an irrational solution"}
        return {"ok": True, "kind": "constraints", "sat": True, "asked": asked,
                "model": {v: x.as_fraction().__str__() for v, x in val.items()}}
    if r == z3.unsat:
        return {"ok": True, "kind": "constraints", "sat": False, "core": sorted(str(c) for c in s.unsat_core())}
    return {"ok": False, "why": f"Z3: {r}"}


def defined_in_order(sys_) -> bool:
    """Every unknown is defined by exactly one equation ``v = f(...)`` (v alone on one side, not in f), and the
    definitions have no cycle: the set has one solution wherever its divisions are defined (the VM checks those)."""
    defs = {}
    for _, lhs, _, rhs, _ in sys_.constraints:
        side = next(((s.name, o) for s, o in ((lhs, rhs), (rhs, lhs)) if s.is_Symbol and s not in o.free_symbols),
                    None)
        if side is None or side[0] in defs:
            return False
        defs[side[0]] = {x.name for x in side[1].free_symbols}
    if set(defs) != set(sys_.variables):
        return False
    done: set = set()
    while len(done) < len(defs):
        ready = [v for v, deps in defs.items() if v not in done and deps <= done]
        if not ready:
            return False
        done |= set(ready)
    return True


def certify(vm, sys_, model: dict, asked: str) -> tuple[str | None, str]:
    """The VM's part: (the asked value, canonical) when every equation holds in the VM and the set is shown unique;
    (None, the cause) otherwise."""
    from . import math_check as C
    from .math_logic import check_model, unique
    from .slots import canon
    try:
        ok, why = check_model(vm, sys_, model)
        if not ok:
            return None, f"does not hold: {why}"
        if defined_in_order(sys_):
            how = "defined in order"
        else:
            ok, why = unique(vm, sys_)
            if not ok:
                return None, f"not shown unique: {why}"
            how = why
    except C.Uncheckable as e:
        return None, f"uncheckable: {e}"
    return canon(Fraction(model[asked])), how
