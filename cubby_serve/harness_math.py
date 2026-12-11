"""harness_math -- order 0119's two tools and the host's door to them (CB_MATH_HELPER=1; off, nothing is declared).

- `paneer.math` (effect `propose`, needs `calc`): the sandboxed helper's proposal (SymPy, or Z3 for a system). As a
  proposal it lands in the registry's quarantine; it is never an answer by itself.
- `vm.math` (effect `read`, needs `vm` and `calc`, spends one `vm_runs`): the VM's checks of one quarantined
  proposal (`MathTurn.certify`), run in this tool's own resident VM session. One call is one certified answer or one
  refusal, whatever the number of check programs it ran (a form's 16 points are 16 or more programs): the budget line
  counts certifications, not programs, so a maths turn is not refused by the 16-run default. Its record says how many
  checks it ran (`how`).

`install_math_door(harness)` points `math_turn.answer` at the two tools when a turn's frame is current. A refusal of
either tool (a frame without `calc`, a hormone rule that dropped it) is a refused maths answer, not a refused turn.

Wired: WIRED (`harness_wiring.wire` calls `install_math_door`).
"""
from __future__ import annotations

__wiring__ = "WIRED"


def install_math_door(harness) -> None:
    from cubbyllm.reasoning import math_turn
    if not math_turn.on():
        return
    from cubby_serve.harness import Refused, Tool, current_frame
    reg = harness.registry
    state: dict = {}

    def turn():
        if "turn" not in state:
            from cubbyllm.bridges import cubelang_client as cc
            state["session"] = cc.CubelangSession()
            state["turn"] = math_turn.MathTurn(math_turn.session_vm(state["session"]))
        return state["turn"]

    def propose(text: str):
        return turn().helper.propose(text)

    def check(text: str, proposal: str):
        q = reg.quarantine.get(proposal)
        if q is None or q.get("tool") != "paneer.math":
            raise Refused("no such maths proposal")
        return turn().certify(text, q["value"])

    reg.declare(Tool("paneer.math", "propose", frozenset({"calc"}), fn=propose,
                     doc="the sandboxed maths helper's proposal for a turn's explicit mathematics (order 0119)"))
    reg.declare(Tool("vm.math", "read", frozenset({"vm", "calc"}), fn=check, spends="vm_runs",
                     doc="the VM's checks of one paneer.math proposal: a certified answer or a refusal"))

    def door(text: str):
        frame = current_frame()
        if frame is None:
            return NotImplemented                        # outside a turn: math_turn's local path
        if math_turn.parse(text) is None and math_turn._system(text) is None:
            return None
        try:
            got = reg.call(frame, "paneer.math", text=text)
            return reg.call(frame, "vm.math", text=text, proposal=got["proposal"])
        except Refused as e:
            return {"kind": "math", "ok": False, "refused": f"not allowed here: {e.reason}"}

    math_turn._DOOR = door
