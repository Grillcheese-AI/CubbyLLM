"""math_turn -- a turn's explicit mathematics: parsed by the host, proposed by `paneer.math`, checked by the VM.

Order 0119, behind `CB_MATH_HELPER=1` (off: `on()` is False and nothing here runs). `MathTurn(vm).answer(text)`:
the grammar finds the mathematics (`math_parse`; the model never does), the sandboxed worker proposes
(`math_helper`), and `math_check` has the VM check the proposal; the record says only what the VM checked:

    {"ok": True, "kind": "solve", "answer": "x = 2 or x = 3", "all": True, "how": "...", "steps": [...]}
    {"ok": False, "kind": "solve", "refused": "an irrational root"}

A refusal names its reason; nothing unchecked is said. `steps` holds each certified step as (name, expression,
value) for the renderer (`math_render`), with the VM's values, never a value the renderer computes.

Wired: STANDALONE (order 0119; the read and the harness tool `paneer.math` call it).
"""
from __future__ import annotations

import os
import time

from . import math_check as C
from .math_parse import expression, parse

__wiring__ = "STANDALONE"


def on() -> bool:
    """`CB_MATH_HELPER=1`: a turn's explicit mathematics goes to the helper, then the VM. Off by default."""
    return os.environ.get("CB_MATH_HELPER", "") == "1"


def say(e) -> str:
    from .math_render import plain
    return plain(e)


def session_vm(session):
    """`vm(program) -> (ok, result)` over a resident `CubelangSession` (the ISolver shim, its answer function)."""
    from ..emit.format import answer_fn, shim_isolver

    def vm(src: str):
        src = shim_isolver(src)
        try:
            out = session.run(src, fn=answer_fn(src))
            return bool(out.get("ok")), out.get("result")
        except Exception as e:                                       # noqa: BLE001 -- the check did not run
            return False, str(e)[:200]
    return vm


_DOOR = None          # the harness's (cubby_serve.harness_doors.install_math_door): `door(text) -> rec | None`
_LOCAL = None         # outside a harness: one MathTurn over its own VM session, made on first use


def answer(text: str) -> dict | None:
    """The host's call (`CubbyBrain`, behind `on()`): through the harness's door when one is installed (the proposal
    is the `paneer.math` tool's, the checks the `vm.math` tool's), else a local MathTurn."""
    global _LOCAL
    if _DOOR is not None:
        got = _DOOR(text)
        if got is not NotImplemented:
            return got
    if parse(text) is None and _system(text) is None:
        return None
    if _LOCAL is None:
        import atexit
        from ..bridges import cubelang_client as cc
        session = cc.CubelangSession()
        _LOCAL = MathTurn(session_vm(session))
        atexit.register(lambda: (_LOCAL.helper.close(), session.close()))
    return _LOCAL.answer(text)


def line(rec: dict) -> str | None:
    """What Cubby says for a checked answer (None for a refusal): the work's one line for a value or a form, the roots
    or the model for an equation or a system."""
    if not rec or not rec.get("ok"):
        return None
    if rec["kind"] == "solve":
        return rec["answer"] if rec.get("all") else f"{rec['answer']} (there may be other roots)"
    if rec["kind"] == "logic":
        return rec["answer"] if rec.get("unique") else f"{rec['answer']} (one solution of several)"
    from .math_render import work
    return work(rec["steps"])[0]


def _system(text: str):
    from .math_logic import parse_system
    return parse_system(text)


class MathTurn:
    """`propose(text) -> proposal` is the helper's (default: a resident `MathHelper`); under the harness it is the
    `paneer.math` tool, so the proposal is quarantined there and only `certify`'s VM checks make it an answer."""

    def __init__(self, vm, helper=None, propose=None):
        self.vm, self._helper, self.propose = vm, helper, propose or (lambda text: self.helper.propose(text))

    @property
    def helper(self):
        if self._helper is None:
            from .math_helper import MathHelper
            self._helper = MathHelper()
        return self._helper

    def answer(self, text: str) -> dict | None:
        """The checked answer, a refusal with its reason, or None when the text holds no mathematics."""
        if parse(text) is None and _system(text) is None:
            return None
        t0 = time.perf_counter()
        prop = self.propose(text)
        helper_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {**self.certify(text, prop), "helper_ms": helper_ms}

    def certify(self, text: str, prop: dict) -> dict:
        """The VM's checks of a proposal for `text`: the answer it confirmed, or a refusal naming why."""
        t1 = time.perf_counter()
        prob = parse(text)
        if prob is None:
            rec = self._logic(_system(text), prop)
        else:
            rec = {"kind": prob.kind}
            if not prop.get("ok"):
                rec.update(ok=False, refused=f"the helper: {prop.get('why')}")
            else:
                try:
                    how = {"evaluate": self._evaluate, "solve": self._solve}.get(prob.kind, self._form)
                    rec.update(how(prob, prop))
                except C.Uncheckable as e:
                    rec.update(ok=False, refused=str(e))
                except (KeyError, TypeError, ValueError) as e:     # a proposal not of the kind asked: never said
                    rec.update(ok=False, refused=f"the helper's proposal does not fit: {type(e).__name__}")
        rec["check_ms"] = round((time.perf_counter() - t1) * 1000, 2)
        return rec

    def _logic(self, system, prop: dict) -> dict:
        """paneer.logic: Z3's model checked in the VM ("the" solution only when the VM shows it unique), or a refusal
        naming the conflicting constraints (the VM cannot check "no solution")."""
        from .math_logic import check_model, unique
        rec = {"kind": "logic"}
        names = {n: said for n, _, _, _, said in system.constraints}
        try:
            if not prop.get("ok"):
                rec.update(ok=False, refused=f"the helper: {prop.get('why')}")
            elif prop.get("kind") != "logic":
                rec.update(ok=False, refused="the helper did not read a system")
            elif not prop["sat"]:
                rec.update(ok=False, refused="no solution: these constraints conflict: " +
                           "; ".join(names.get(c, c) for c in prop["core"]), conflict=prop["core"])
            else:
                ok, how = check_model(self.vm, system, prop["model"])
                if not ok:
                    rec.update(ok=False, refused=f"the VM did not confirm Z3's model: {how}")
                else:
                    one, why = unique(self.vm, system)
                    said = ", ".join(f"{v} = {prop['model'][v]}" for v in system.variables)
                    rec.update(ok=True, answer=said, unique=one, how=f"{how}; {why if one else 'a solution: ' + why}")
        except C.Uncheckable as e:
            rec.update(ok=False, refused=str(e))
        return rec

    def _evaluate(self, prob, prop) -> dict:
        v = expression(prop["value"])
        if v is None or not v.doit().is_Rational:
            raise C.Uncheckable("not a rational value")
        ok, how = C.check_value(self.vm, prob.expr, prop["value"])
        if not ok:
            return {"ok": False, "refused": f"the VM did not confirm: {how}"}
        return {"ok": True, "answer": say(v.doit()), "how": how,
                "steps": [{"name": "", "expr": prob.expr, "value": v.doit()}]}

    def _solve(self, prob, prop) -> dict:
        import sympy as S
        x = prop["variable"]
        roots, mult = [], 0
        for r_text, m in prop["roots"]:
            r = expression(r_text)
            if r is None or not r.doit().is_Rational:
                raise C.Uncheckable("an irrational root")
            r = r.doit()
            ok, how = C.check_root(self.vm, prob.lhs, prob.rhs, x, r)
            if not ok:
                return {"ok": False, "refused": f"the VM did not confirm {x} = {say(r)}: {how}"}
            roots.append((r, m))
            mult += m
        if not roots:
            return {"ok": False, "refused": "no rational root"}
        all_ = False
        if mult == prop["degree"]:
            X = S.Symbol(x)
            diff = S.expand(prob.lhs.doit() - prob.rhs.doit())
            lc = S.Poly(diff, X).LC()
            prod = S.Mul(lc, *[S.Pow(S.Add(X, -r, evaluate=False), m, evaluate=False) for r, m in roots],
                         evaluate=False)
            all_, _ = C.check_same(self.vm, diff, prod, [x], n=prop["degree"] + 1)
        said = " or ".join(f"{x} = {say(r)}" for r, _ in roots)
        diff = prob.lhs if prob.rhs == 0 else S.Add(prob.lhs, S.Mul(S.Integer(-1), prob.rhs, evaluate=False),
                                                     evaluate=False)
        steps = [{"name": f"{x} = {say(r)}:", "expr": diff, "at": {x: r}, "value": S.Integer(0)} for r, _ in roots]
        return {"ok": True, "answer": said, "all": all_, "how": f"{len(roots)} roots checked in the VM" +
                ("; all of them (degree " + str(prop["degree"]) + ")" if all_ else "; not shown to be all"),
                "roots": [say(r) for r, _ in roots], "steps": steps}

    def _form(self, prob, prop) -> dict:
        form = expression(prop["form"])
        if form is None:
            raise C.Uncheckable("a form the grammar does not read")
        ok, how = C.check_same(self.vm, prob.expr, form, list(prob.variables))
        if not ok:
            return {"ok": False, "refused": f"the VM did not confirm the {prob.kind}: {how}"}
        return {"ok": True, "answer": say(form), "how": how, "equal_at_points": True,
                "steps": [{"name": "", "expr": prob.expr, "value": form}]}
