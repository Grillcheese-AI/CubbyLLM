"""Order 0153 (added 2026-12-24, item 3): a question's shared name, counted in the store.

For the asked name and relation:
- `named`: how many items the store holds with that name exactly (a label or an alias, EN or FR);
- `carrying`: how many of them hold a truthy statement on the relation;
- `differ`: whether those that carry it give different values. Two items agree when their sets of truthy values
  are the same: an item by its id, a date by its day (0043 item 6: "the same item, or the same literal").
- the same three by label only (`named_label`, `carrying_label`, `differ_label`): the items whose label, not an
  alias, is the name. 0043 never offers an item matched only through an alias when its label is another name
  (Thailand for "Siam"). Which of the two the rule takes is Cowork's to say; both are recorded until then.

The set builder records the three on every question. The scorer reads them, or counts them itself for a set built
before this (0150's and 0152's).

Wired: STANDALONE (validation).
"""
from __future__ import annotations

__wiring__ = "STANDALONE"


def exact_hits(st, name: str) -> list:
    """The store's exact hits for the name, not its one-letter-off ones: (id, by label)."""
    hits = (st.ask({"op": "name", "text": name}) or {}).get("hits", [])
    return [(h["id"], h.get("kind") == 0) for h in hits if h.get("how") == "exact"]


def value_key(s: dict):
    """A statement's value as two namesakes are compared on it: an item's id, a date's day, else the raw value."""
    v = s.get("value") or {}
    if "entity" in v:
        return v["entity"]
    if "typed" in v:
        return str(v["typed"][0])[:11]
    return repr(v)


def _three(vals: dict) -> tuple:
    carry = {q: v for q, v in vals.items() if v}
    return len(vals), len(carry), len(set(carry.values())) > 1


def count(st, name: str, pid: int) -> dict:
    hits = exact_hits(st, name)
    items = sorted({q for q, _ in hits})
    labelled = {q for q, by_label in hits if by_label}
    vals = {q: frozenset(value_key(s) for s in st.truthy(q, pid)) for q in items}
    n, c, d = _three(vals)
    nl, cl, dl = _three({q: v for q, v in vals.items() if q in labelled})
    return {"named": n, "carrying": c, "differ": d, "named_label": nl, "carrying_label": cl, "differ_label": dl}


def shared(counts: dict, by_label: bool = False) -> bool:
    """More than one namesake carries the relation, and their values differ: the case the added line is about."""
    k = "_label" if by_label else ""
    return counts[f"carrying{k}"] > 1 and counts[f"differ{k}"]
