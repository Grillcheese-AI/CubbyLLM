"""cubbyllm/affect/stress_budget.py -- order 0130 step 1: how much Cubby deliberates, set by its stress
(``CB_STRESS_BUDGET=1``; off by default, and off nothing here acts).

Two arms, each a load in [0, 1) (``arms``):
- **SAM** (seconds to minutes; adrenaline and plasma noradrenaline when the chemistry carries the axes, ``CB_HPA=1``;
  else the ODE's noradrenaline above its rest) makes Cubby direct and fast: at ``LEAN`` or more, talk leans to
  direct (0118: the plain answer, no paraphrase computed; a user who switched to chatty keeps it), and the ask loop's
  striatum asks the fast proposer first (the hippocampus before the emitter, 0083).
- **HPA** (minutes to hours; cortisol above its rest) keeps it sparing with exploratory calls: the harness's
  ``tool_calls`` and ``vm_runs`` are scaled by ``1 - CUT * hpa``.
- **Wall time** reads the larger of the two: the harness's ``wall_s`` and the ask's deadline (0092's ``CB_ASK_BUDGET``,
  when set) are scaled by ``1 - CUT * load``.
``CUT`` is 0.5: at full load, at most half. Think mode's budget (0120) joins when it exists.

It never removes a check: every spoken answer is still the VM's, a refusal stays a refusal, and every line keeps at
least 1. ``CB_STRESS_LOAD=<0..1>`` forces both arms (a measurement's override: 0130's line runs 0118's set A at 0
and 1).

The chemistry is the chat's: ``watch(chem)`` (``ChatState.nudge``, on) names it for the parts that have no chat in
hand (the ask's deadline, the striatum's order, the harness).

Wired: WIRED (``ChatState.nudge``, ``talk_mode.of``, ``ask_budget.budget_s``, ``AskRecall._recall``,
``Harness.frame_for``).
"""
from __future__ import annotations

import math
import os
import weakref

__wiring__ = "WIRED"

CUT = 0.5                # at full load, each line is at most halved
LEAN = 0.5               # the SAM arm's load from which talk leans direct and the fast proposer goes first
TOP_C, TOP_NE = 0.80, 0.90   # the ODE's own clamps for cortisol and noradrenaline (without the axes)
EXPLORATORY = ("tool_calls", "vm_runs")

_chem = None


def on() -> bool:
    return os.environ.get("CB_STRESS_BUDGET") == "1"


def forced() -> float | None:
    try:
        v = os.environ.get("CB_STRESS_LOAD")
        return None if v in (None, "") else max(0.0, min(1.0, float(v)))
    except ValueError:
        return None


def watch(chem) -> None:
    """The chemistry the budget reads (the chat's)."""
    global _chem
    _chem = weakref.ref(chem) if chem is not None else None


def current():
    return _chem() if _chem is not None else None


def arms(chem=None) -> dict:
    """{"sam", "hpa", "load"}: each arm's load in [0, 1) and the larger. Forced by ``CB_STRESS_LOAD``; zeros with no
    chemistry."""
    f = forced()
    if f is not None:
        return {"sam": f, "hpa": f, "load": f}
    chem = chem if chem is not None else current()
    if chem is None:
        return {"sam": 0.0, "hpa": 0.0, "load": 0.0}
    axis = getattr(chem, "axis", None)
    if axis is not None:
        a = axis.arms()
    else:
        q = chem.quiescent()
        a = {"sam": max(0.0, chem.noradrenaline - q["NE"]) / (TOP_NE - q["NE"]),
             "hpa": max(0.0, chem.cortisol - q["C"]) / (TOP_C - q["C"])}
    a = {k: round(max(0.0, min(1.0, v)), 4) for k, v in a.items()}
    return dict(a, load=max(a["sam"], a["hpa"]))


def budget(base: dict, chem=None) -> dict:
    """A harness budget under stress (on): the exploratory lines by the HPA arm, ``wall_s`` by the larger load; each
    integer line at least 1; lines ``base`` lacks stay absent. Off: ``base`` unchanged."""
    if not on():
        return dict(base)
    a, out = arms(chem), dict(base)                        # the caller passes every line (the harness: its defaults)
    for line in EXPLORATORY:
        if line in out:
            out[line] = max(1, math.ceil(out[line] * (1 - CUT * a["hpa"])))
    if "wall_s" in out:
        out["wall_s"] = float(out["wall_s"]) * (1 - CUT * a["load"])
    return out


def seconds(s: float | None, chem=None) -> float | None:
    """A deadline in seconds under stress (on): scaled by the larger load. None stays None; off, unchanged."""
    if s is None or not on():
        return s
    return float(s) * (1 - CUT * arms(chem)["load"])


def direct(chem=None) -> bool:
    """On, the SAM arm at ``LEAN`` or more: talk leans to direct."""
    return on() and arms(chem)["sam"] >= LEAN


def fast_first(order: list[str], costs: dict[str, float], chem=None) -> list[str]:
    """The proposers cheapest first when the SAM arm is at ``LEAN`` or more (on); else ``order`` as given."""
    if not direct(chem):
        return order
    return sorted(order, key=lambda p: (costs.get(p, math.inf), order.index(p)))
