"""cubbyllm/reasoning/think_route.py -- think mode (order 0120, ``CB_THINK=1``): Cubby proposes where a request goes,
the harness decides whether it runs, the VM still certifies.

The emitter seat writes the route in its own program form, an ordered list of up to 3 items bound in a frame::

    bind frame, ROUTE1, "facts";
    bind frame, ROUTE2, "talk";

Every item is checked against the closed menu before anything runs; an item off the menu, or one whose backend is
not served here, is rejected and counted, never run. Each served item is a route the brain already takes
(``frame.route``), so its turn is framed by its own kind's grant: a proposal cannot widen what a kind may do (the
grants, ``NEVER_LIVE`` and ``NO_EXTERNAL`` are the harness's, unchanged). A wrong route costs time or a refusal,
never a fact the VM did not certify.

The menu (the order's): ``facts`` (the store, then the VM), ``math`` (0119's helper, then the VM), ``plans`` (the step
loop), ``web`` (0093), ``memory`` (the memory cortex: a statement kept), ``record`` (what Cubby saw and heard),
``talk``. Served today: ``facts``, ``plans`` (the step loop under 0078's vote, `plan_turn`), ``memory``, ``talk``, and
``math`` only with 0119's ``CB_MATH_HELPER=1``; ``web`` and ``record`` are rejected as not served (the Report of order
0120 says why).

Off (the flag unset): nothing here runs; the harness routes by the thalamus alone.

The seat: ``CB_THINK_ADAPTER`` names the route LoRA, added to the 450M trunk as its ``route`` role (``cubby_serve/
build.py``), handed to the harness as its proposer (``cubby_serve/harness_wiring.py``).

Wired: WIRED (``cubby_serve/harness_think.py``, ``build.py``, ``harness_wiring.py``; the rows builder and the read in
``validation/`` import it).
"""
from __future__ import annotations

import os
import re
import time

__wiring__ = "WIRED"

MENU = ("facts", "math", "plans", "web", "memory", "record", "talk")
MAX_ROUTES = 3
ROUTE = re.compile(r'bind\s+frame\s*,\s*ROUTE(?P<k>[1-9])\s*,\s*"(?P<item>(?:[^"\\]|\\.)*)"\s*;', re.I)
THALAMUS = {"reasoning": "facts", "talk": "talk", "memory": "memory"}     # today's cortex -> its menu item
# the items whose answer a check certifies (the VM, the store, the report's tier). Once one of them refused, only
# another of them may answer: talk (nothing verifies it) or memory after a refused check would put an unchecked
# answer where the check said no -- a wrong route must cost a refusal, never a fact the VM did not certify.
CHECKED = frozenset({"facts", "math", "plans", "web", "record"})


def may_follow(item: str, refused: list[str]) -> bool:
    """Whether ``item`` may run after the items in ``refused`` ended refused (see `CHECKED`)."""
    return item in CHECKED or not any(r in CHECKED for r in refused)


def on() -> bool:
    return os.environ.get("CB_THINK", "") == "1"


def max_routes() -> int:
    """The routes a turn may try: 3 (P+R, the default); ``CB_THINK_ROUTES=1`` is the read's P arm (one route)."""
    try:
        return max(1, min(MAX_ROUTES, int(os.environ.get("CB_THINK_ROUTES", MAX_ROUTES))))
    except ValueError:
        return MAX_ROUTES


def served() -> tuple[str, ...]:
    """The menu items with a backend in this process, in the menu's order."""
    from . import math_turn
    have = {"facts", "plans", "memory", "talk"} | ({"math"} if math_turn.on() else set())
    return tuple(i for i in MENU if i in have)


def parse(program: str, menu: tuple[str, ...] | None = None) -> tuple[list[str], list[str]]:
    """(items to try, items rejected), read off the program's ``ROUTEk`` bindings in k's order. An item is kept
    once (its first k), at most ``MAX_ROUTES``; one outside ``menu`` (default: `served`) is rejected, not run."""
    menu = served() if menu is None else menu
    seen: dict[int, str] = {}
    for m in ROUTE.finditer(program or ""):
        seen.setdefault(int(m.group("k")), m.group("item").strip().lower())
    items, rejected = [], []
    for _, item in sorted(seen.items()):
        if item in items or item in rejected:
            continue
        (items if item in menu else rejected).append(item)
    return items[:MAX_ROUTES], rejected


def program(items: list[str]) -> str:
    """The route as the seat writes it (the training target): ``ROUTEk`` bound in a frame, recovered at ROUTE1."""
    binds = "".join(f'        bind frame, ROUTE{k}, "{item}";\n' for k, item in enumerate(items[:MAX_ROUTES], 1))
    return ("use vsa;\n\nprogram Route implements IRoute {\n    public function route(request: str): str {\n"
            "        create frame: number;\n" + binds + "        return recover(frame, ROUTE1);\n    }\n}\n")


def thalamus_item(route: dict) -> str:
    """Today's route as a menu item (``help`` and a plugin's name are not menu items: they stay as they are)."""
    if (route or {}).get("plan"):
        return "plans"
    c = (route or {}).get("cortex", "talk")
    return THALAMUS.get(c, c)


def item_route(brain, item: str, text: str, base: dict) -> tuple[dict | None, str]:
    """The route that runs ``item`` for ``text``: (route, why), or (None, why) when the item cannot even start
    (``memory`` with no statement to keep, ``math`` with no mathematics in it): a refusal before anything runs.
    ``base`` is the thalamus's route for the same text: reused when it already names the item."""
    if thalamus_item(base) == item and item in THALAMUS.values():
        return dict(base, proposed=item), "the thalamus's route"
    if item == "talk":
        return {"cortex": "talk", "score": float(base.get("score", 0.0)), "needs_facts": False, "why": "proposed",
                "proposed": item}, "proposed"
    if item == "memory":
        from ..brain_memory import MemoryCortex
        fact = MemoryCortex.detect(text)
        if fact is None:
            return None, "no statement to keep"
        return {"cortex": "memory", "fact": fact, "score": 1.0, "needs_facts": True, "proposed": item}, "proposed"
    if item == "facts":
        from ..worlds.base import route_world
        tau = float(base.get("tau_eff", 0.0)) or float(brain.chat.chem.modulate_threshold(brain.route_tau))
        hit = brain.lookup_world(text)
        if hit is not None:
            return {"cortex": "reasoning", "world": hit, "score": 1.0, "tau_eff": round(tau, 3), "needs_facts": True,
                    "why": "lookup", "proposed": item}, "proposed"
        world, score = route_world(brain.worlds, text, brain.oracle)
        return {"cortex": "reasoning", "world": world, "score": score, "tau_eff": round(tau, 3), "needs_facts": True,
                "why": "proposed", "proposed": item}, "proposed"
    if item == "math":
        from . import math_turn                         # the grammar's test only: the helper runs in the turn
        if math_turn.parse(text) is None and math_turn._system(text) is None:
            return None, "no mathematics in it"
        return {"cortex": "talk", "score": 1.0, "needs_facts": False, "why": "math", "proposed": item}, "proposed"
    if item == "plans":
        from . import plan_turn                         # the step loop under 0078's vote (brain.py runs it)
        if not plan_turn.has_quantities(text):
            return None, "no quantities to work with"
        return {"cortex": "reasoning", "plan": True, "world": "facts", "score": 1.0, "needs_facts": True,
                "why": "plans", "proposed": item}, "proposed"
    return None, "not served here"


def seat(trunk):
    """The route seat on the 450M trunk: ``CB_THINK_ADAPTER`` (the route LoRA's folder) added as the trunk's
    ``route`` role, behind the emitter's own prompt form (``Question:`` / ``Program:``). None when the flag is off
    or no adapter is named; an adapter the trunk refuses (another base, another layout) raises with the reason."""
    path = os.environ.get("CB_THINK_ADAPTER", "")
    if not on() or not path:
        return None
    from ..emit.seats_450m import Cubby450mEmitter
    if "route" not in trunk.adapter_dirs:
        trunk.add_role("route", path)
    return Cubby450mEmitter(trunk, role="route")


class Proposer:
    """The emitter seat proposing a route: ``emitter.emit(text)`` (the route role) -> the program -> `parse`.
    Any object with ``emit(text, max_new_tokens=...)`` serves (the 450M's route LoRA in the server)."""

    def __init__(self, emitter, max_new_tokens: int = 64):
        self.emitter, self.max_new = emitter, int(max_new_tokens)

    def propose(self, text: str) -> dict:
        t0 = time.perf_counter()
        try:
            raw = self.emitter.emit(text, max_new_tokens=self.max_new)
            raw, error = raw if isinstance(raw, str) else str(raw), None
        except Exception as e:                           # a seat that fails proposes nothing: the thalamus routes
            raw, error = "", f"{type(e).__name__}: {e}"
        items, rejected = parse(raw)
        out = {"items": items, "rejected": rejected, "ms": round((time.perf_counter() - t0) * 1000, 1),
               "tokens": max(1, len(raw) // 4) if raw else 0}
        if error:
            out["error"] = error
        return out


__all__ = ["MENU", "MAX_ROUTES", "CHECKED", "may_follow", "on", "max_routes", "served", "parse", "program", "thalamus_item", "item_route",
           "seat", "Proposer"]
