"""cubbyllm/reasoning/fact_items.py -- the items of every fact the loop hands out (order 0147, item 1).

Behind ``CB_FACT_ITEMS=1``: the ask loop's record gets ``fact_items``, one entry per hop the walk took, and
``value_items`` for the last hop's every value (``hop_values``):

    {"fact": the fact's text, "subject": [item ids], "rel": the relation's label, "value": [item ids], "world": name}

The items come from the worlds that handed the fact: a store world's statements (``statements_of``: the item and the
value's item each statement was read from) and, for the others, ``fact_items`` (``world_handed``: the subject's ids,
no value item), and for a fact the loop learned, the items its fetch came with (``learned_items``, 0147's
(a)). An entry whose world recorded nothing has empty lists: unknown, never a guess. Record only: nothing
the loop says depends on it; the claim check reads it (``claim_turn``: the value matched by item, the subject guard).
Off, the record is unchanged (``record`` returns ``{}``).

Wired: WIRED (``ask.AskLoop.ask``'s record).
"""
from __future__ import annotations

import os

__wiring__ = "WIRED"

FLAG = "CB_FACT_ITEMS"


def on() -> bool:
    return os.environ.get(FLAG) == "1"


def _worlds(world) -> list:
    """The world and, for a ``Stores`` world, its primary and its others."""
    d = vars(world) if hasattr(world, "__dict__") else {}
    return [world] + [x for x in [d.get("primary")] + list(d.get("others", [])) if x is not None]


def _ent(value) -> str | None:
    return value.get("entity") if isinstance(value, dict) else None


def items(worlds, subj: str, rel: str, obj: str, fact: str) -> dict:
    """The fact's entry: its subject's and value's items from the first world that recorded them."""
    for w in worlds:
        sts = w.statements_of(subj, rel, obj) if callable(getattr(w, "statements_of", None)) else []
        if sts:
            return {"fact": fact, "subject": sorted({s["item"] for s in sts if s.get("item")}), "rel": rel,
                    "value": sorted({v for s in sts for v in [_ent(s.get("value"))] if v}),
                    "world": getattr(w, "name", type(w).__name__)}
    for w in worlds:
        got = w.fact_items(fact) if callable(getattr(w, "fact_items", None)) else []
        if got:
            return {"fact": fact, "subject": list(got), "rel": rel, "value": [],
                    "world": getattr(w, "name", type(w).__name__)}
    from .learned_items import of                       # a fact the loop learned: the items its fetch came with
    for w in worlds:
        got = of(w, subj, rel, obj)
        if got:
            return {"fact": fact, "subject": got["subject"], "rel": rel, "value": got["value"], "world": got["world"]}
    return {"fact": fact, "subject": [], "rel": rel, "value": [], "world": None}


def record(lr, world) -> dict:
    """``{"fact_items": [...], "value_items": [...]}`` for the walk ``lr`` on ``world``; ``{}`` when off."""
    if not on() or world is None:
        return {}
    ws = _worlds(world)
    trace = [h for h in (getattr(getattr(lr, "result", None), "trace", None) or []) if getattr(h, "triple", None)]
    hops = [items(ws, h.triple.subj, h.triple.rel, h.triple.obj, h.fact) for h in trace]
    last = trace[-1] if trace else None
    vals = list(getattr(last, "values", None) or ()) if last is not None else []
    per = [items(ws, last.triple.subj, last.triple.rel, str(v), f"{last.triple.subj} {last.triple.rel} {v}")
           for v in vals] if last is not None else []
    return {"fact_items": hops, "value_items": [{**e, "label": str(v)} for e, v in zip(per, vals)]}


__all__ = ["FLAG", "items", "on", "record"]
