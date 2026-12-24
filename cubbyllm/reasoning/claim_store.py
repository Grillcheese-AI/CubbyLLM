"""cubbyllm/reasoning/claim_store.py -- what order 0017's "no" reads from the Wikidata store and the worlds.

- ``store_ids(worlds)``: ``text -> {item ids}``, the store's name lookup (labels and aliases, EN, FR, mul), so X
  matches by item and never by its words (Erevan and Yerevan are Q1953);
- ``store_within(worlds)``: ``item -> {items it lies in}``, through the store's located-in relations, so a claim is
  never a "no" across containment (Malaga lies in Spain);
- ``_subject_items(worlds, fact)``: the items the worlds read a fact from (``world_handed.fact_items``), so a "no"
  stands only when the loop's subject is the claim's own item (the Brueghel and Bau errors).
Each is None or empty when nothing is mounted: then there is no "no". The store is a local pipe the server hands its
world (``cubby_serve.wd_world``); nothing here touches the network.

Wired: WIRED (``claim_turn``).
"""
from __future__ import annotations

__wiring__ = "WIRED"


def _flat(worlds) -> list:
    """The worlds and, for a ``Stores`` world, its primary and its others."""
    out = []
    for w in worlds:
        d = vars(w) if hasattr(w, "__dict__") else {}
        out += [w] + [x for x in [d.get("primary")] + list(d.get("others", [])) if x is not None]
    return out


def _store_ask(worlds):
    for w in _flat(worlds):
        if type(w).__name__ == "WdStoreWorld" and callable(getattr(w, "ask", None)):
            return w.ask
    return None


def store_ids(worlds):
    """``text -> {item ids}`` from a mounted Wikidata store world (its ``name`` lookup: English, French and ``mul``
    labels and aliases, exact or case-folded), or None when no world is one: then X matches only by its words, and
    there is no "no" (Cowork, 2026-12-23: never a "no" from words alone)."""
    ask = _store_ask(worlds)
    if ask is None:
        return None
    return lambda text: {h["id"] for h in (ask({"op": "name", "text": str(text)}) or {}).get("hits", [])
                         if h.get("how") in ("exact", "folded") and h.get("id")}


LOCATED = (131, 706, 17)                                 # located in the territory, in or on a feature, the country


def store_within(worlds, steps: int = 8):
    """``item -> {the items it lies in}`` through the store's located-in relations (``LOCATED``), or None."""
    ask = _store_ask(worlds)
    if ask is None:
        return None
    seen: dict = {}

    def up(q):
        if q not in seen:
            e = ask({"op": "get", "id": q}) or {}
            seen[q] = {s["value"]["entity"] for s in e.get("statements", []) if s.get("pid") in LOCATED
                       and isinstance(s.get("value"), dict) and s["value"].get("entity")}
        return seen[q]

    def within(q):
        out, front = set(), {q}
        for _ in range(steps):
            front = {p for f in front for p in up(f)} - out
            out |= front
        return out
    return within


def _subject_items(worlds, fact) -> set:
    """The items the worlds read ``fact`` from (``world_handed.fact_items``): the loop's own subject."""
    out = set()
    for w in _flat(worlds):
        f = getattr(type(w), "fact_items", None) and getattr(w, "fact_items")
        if callable(f):
            out |= set(f(fact) or ())
    return out


def store_values(worlds):
    """``(item, relation label) -> {value items}``: the store's own truthy statements of that relation for that item
    (``wd_store_values.kept``), or None when no store is mounted. For guard 1's fallback (Cowork, 2026-12-23): when the
    loop's fact records no item, the claim check reads R of S's one item from the store itself; the loop is unchanged."""
    from .planner import normalize
    ask = _store_ask(worlds)
    world = next((w for w in _flat(worlds) if type(w).__name__ == "WdStoreWorld"), None)
    labels = getattr(world, "_pid_label", None) or {}
    if ask is None or not labels:
        return None
    by_label = {normalize(lab): pid for pid, lab in labels.items()}
    changes = set(getattr(world, "_ts_pids", ()) or ())

    def values(item: str, rel: str) -> set:
        from cubbyllm.worlds import wd_store_values as vals
        pid = by_label.get(normalize(rel))
        if pid is None:
            return set()
        e = ask({"op": "get", "id": item}) or {}
        return {s["value"]["entity"] for s in e.get("statements", []) if s.get("pid") == pid
                and vals.kept(s, pid in changes) and isinstance(s.get("value"), dict) and s["value"].get("entity")}
    return values
