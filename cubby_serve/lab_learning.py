"""cubby_serve/lab_learning.py -- the Lab's learning view (order 0133 step 3, added by the taker of 0130 and 0132).

    GET /lab/api/learning   {"card", "naps", "dialogue", "stress"}

- **card:** who holds the card's lock (`cubbyllm/card_lock.py`) and since when, or None when it is free. The State tab
  shows it too (``state()["card"]``).
- **naps** (0132, ``CB_NAPS=1``): whether the napper is mounted and napping, its idle time and night hour, and its last
  naps and nights (start, end, steps, how each ended).
- **dialogue** (0132): the inner dialogue's last items (each question, its tries: voice, asked, verified, reason,
  seconds; what certified it). Owner only, as every /lab/api route: the record is the audit view's, never another
  user's.
- **stress** (0130, ``CB_HPA=1`` / ``CB_STRESS_BUDGET=1``): the axes' levels (fold changes) and the budget's arms.

Read-only: nothing here changes a nap, the lock or the chemistry.

Wired: WIRED (`cubby_serve/lab.py`: the route and the State tab's lock).
"""
from __future__ import annotations

__wiring__ = "WIRED"

DIALOGUE = 30            # the inner dialogue's last items shown
NAPS = 20                # the last naps and nights shown


def card() -> dict | None:
    from cubbyllm import card_lock
    got = card_lock.held_by()
    return None if got is None else {"holder": got.get("holder"), "since": got.get("since")}


def naps(brain) -> dict:
    from cubbyllm.reasoning import naps as N
    n = getattr(brain, "napper", None)
    if n is None:
        return {"on": N.on(), "mounted": False}
    at = n.at
    return {"on": True, "mounted": True, "napping": n.napping, "idle_s": n.idle, "turns": n.turns,
            "night_at": None if at is None else f"{at[0]:02d}:{at[1]:02d}", "log": list(n.log)[-NAPS:]}


def dialogue(brain) -> list:
    pr = getattr(brain, "practice", None)
    return [] if pr is None else list(pr.log)[-DIALOGUE:]


def stress(brain) -> dict:
    from cubbyllm.affect import stress_axis, stress_budget
    out = {"hpa": stress_axis.on(), "budget": stress_budget.on()}
    chem = getattr(getattr(brain, "chat", None), "chem", None)
    axis = getattr(chem, "axis", None)
    if axis is not None:
        out["levels"] = axis.levels()
    if chem is not None and (axis is not None or stress_budget.on()):
        out["arms"] = {k: round(v, 4) for k, v in stress_budget.arms(chem).items()}
    return out


def learning(brain) -> dict:
    return {"card": card(), "naps": naps(brain), "dialogue": dialogue(brain), "stress": stress(brain)}
