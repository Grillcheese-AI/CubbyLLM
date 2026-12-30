"""cubby_serve/harness_think.py -- a turn's frames as the harness runs them: one attempt (the thalamus's route), or,
in think mode (order 0120, ``CB_THINK=1``), the routes the emitter seat proposed, tried in order.

The model proposes the route; the harness decides whether it runs. Each proposed item is checked against the closed
menu (`cubbyllm.reasoning.think_route`) and becomes a route the brain already takes, framed by that kind's own grant,
so a proposal never widens what a kind may do. When an attempt ends refused, the next item runs (after a refused
check -- facts, math, plans, web, record -- only another check: talk or memory never answers where a check said no):
at most 3 routes,
all under ONE budget (the turn's tool calls, tokens and wall, the proposer's tokens charged to it first). A refused
attempt's exchange is taken back out of the chat's history, so the next one starts from the same conversation.
Every attempt is on the turn's ledger row (``think``). No valid item, or no proposer: the thalamus's route runs,
as with the flag off.

Off: `attempt` runs the thalamus's route exactly as `Harness.turn` did before (the same frame, events and row).

Wired: WIRED (``cubby_serve/harness.py``: ``Harness.turn``).
"""
from __future__ import annotations

import time

from .harness_rules import GRANTS, Exhausted, Refused

__wiring__ = "WIRED"

KINDS = {"talk": "chat", "reasoning": "task", "memory": "learn", "help": "help",
         "own": "chat"}                                 # order 0173: about the person, refused; no store, no fetch


def on() -> bool:
    from cubbyllm.reasoning import think_route
    return think_route.on()


def attempt(h, user_text: str, feedback: str | None, turn_id: str, route: dict, budget=None, k: int = 0, body=None):
    """One frame for ``route``: framed by its kind's grant, run, judged. -> (frame, rec). ``body(frame) -> rec`` (a
    door's own work, order 0140) runs in place of the brain's turn; a body that ran the ask loop sets
    ``frame.door_judge`` (``cubby_serve.doors.mark_loop``), and the frame is judged by it."""
    from .harness import _current, _takes_frame
    kind = KINDS.get(route.get("cortex"), route.get("cortex"))
    plugin = None if kind in GRANTS else route.get("cortex")
    frame = h.frame_for("plugin" if plugin else kind, user_text, turn_id, plugin=plugin, budget=budget)
    if k:
        frame.frame_id = f"{turn_id}/r{k + 1}"            # a later route of the same turn: its own frame id
    frame.route = route
    h.on_event({"kind": "frame", "turn": turn_id, "frame": frame.frame_id, "turn_kind": frame.kind,
                "allowed": sorted(frame.allowed), "generation": frame.generation})
    _current.frame = frame
    try:
        try:
            if body is not None:
                rec = body(frame)
            else:
                rec = h.brain.turn(user_text, feedback, frame=frame) if _takes_frame(h.brain.turn) \
                    else h.brain.turn(user_text, feedback)
            frame.status = getattr(frame, "door_judge", frame.judge)(rec)
        except Exhausted as e:
            rec = {"reply": None, "kind": "exhausted", "reason": str(e)}
            frame.status = "exhausted"
        except Refused as e:
            rec = {"reply": None, "kind": "refused", "reason": e.reason}
            frame.status = "refused"
    finally:
        _current.frame = None
    return frame, rec


def run(h, user_text: str, feedback: str | None, turn_id: str, base: dict):
    """Think mode: propose, check, try up to 3 routes. -> (frame, rec, thought) for the last attempt that ran."""
    from cubbyllm.reasoning import think_route as TR
    budget = h.budget()
    thought: dict = {"thalamus": TR.thalamus_item(base), "menu": list(TR.served()), "attempts": []}
    proposer = getattr(h, "proposer", None)
    items: list[str] = []
    if proposer is None:
        thought["proposer"] = "none"
    else:
        got = proposer.propose(user_text)
        thought.update({k: got[k] for k in ("items", "rejected", "ms") if k in got})
        if got.get("error"):
            thought["error"] = got["error"]
        try:
            if got.get("tokens"):
                budget.spend("gen_tokens", n=int(got["tokens"]))
            items = list(got.get("items") or [])[:TR.max_routes()]
        except Exhausted:
            thought["exhausted"] = "gen_tokens"
    chat = getattr(h.brain, "chat", None)
    history = getattr(chat, "history", None)
    frame = rec = None
    n0 = 0
    for item in items:
        refused = [a["item"] for a in thought["attempts"] if a["status"] == "refused"]
        if not TR.may_follow(item, refused):             # no unchecked answer where a check said no
            thought["attempts"].append({"item": item, "status": "skipped", "why": "a check refused before it"})
            continue
        route, why = TR.item_route(h.brain, item, user_text, base)
        if route is None:                                # refused before anything ran: the next item
            thought["attempts"].append({"item": item, "status": "refused", "why": why})
            continue
        if frame is not None and frame.status == "refused" and isinstance(history, list):
            del history[n0:]                             # the refused exchange leaves the conversation
        n0 = len(history) if isinstance(history, list) else 0
        t0 = time.perf_counter()
        frame, rec = attempt(h, user_text, feedback, turn_id, route, budget=budget,
                             k=sum("frame" in a for a in thought["attempts"]))
        thought["attempts"].append({"item": item, "frame": frame.frame_id, "kind": frame.kind, "status": frame.status,
                                    "wall_ms": round((time.perf_counter() - t0) * 1000)})
        if frame.status != "refused":
            break
    if frame is None:                                    # nothing proposed ran: the thalamus routes, as off
        thought["fallback"] = "thalamus"
        frame, rec = attempt(h, user_text, feedback, turn_id, base, budget=budget)
    ran = [a for a in thought["attempts"] if "frame" in a]
    thought["rescued"] = frame.status == "answered" and len(thought["attempts"]) > 1 and \
        any(a["status"] == "refused" for a in thought["attempts"][:-1])
    thought["routes_run"] = len(ran)
    return frame, rec, thought


__all__ = ["on", "attempt", "run"]
