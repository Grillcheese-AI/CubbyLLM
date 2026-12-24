"""cubbyllm/reasoning/claim_prominent.py -- a claim's short name taken as its one far-ahead item, or asked back (0147, item 4).

``CB_CLAIM_PROMINENT=1`` (off by default; off, a shared name is asked back as before). Read only by the claim check
(``claim_turn``), never by the ask loop or a question.

**Nick's decision (2026-12-24), for claims only:** 0043's rule (fame, sitelinks, search order decide nothing; two of a
kind are never separated) is set aside here. Everywhere else it stands.

- **The measure:** in-links, the number of statements in the Wikidata store whose value is the item (the store's
  ``pointing_at`` total), over every item the name labels or aliases (EN, FR, mul). The store's own graph: nothing
  fetched.
- **The margin:** the top item has at least ``RATIO`` times the runner-up's in-links and at least ``FLOOR`` of its own;
  past ``CANDIDATES_MAX`` items, none is taken. The item must also be one of the loop's own namesakes, so the walk can
  be pinned to it.
- **The reply names the item in full** (its store label in the claim's language): "Wolfgang Amadeus Mozart was born in
  Salzburg". The namesake check (``claim_items.namesake_holds``) still guards every "no".

Probe (not a read): Mozart 58x, Picasso 70x, Paris 154x the runner-up, taken; Georgia, Victoria, Einstein ~5x, Brueghel
2.7x, John Smith (402 items) asked back (``validation/logs/prominence_probe_0147_2026-12-23.json``).

Wired: WIRED (``claim_turn.turn`` builds ``picker``; ``claim_turn._settle`` calls it on a shared name).
"""
from __future__ import annotations

import os

__wiring__ = "WIRED"

FLAG = "CB_CLAIM_PROMINENT"
RATIO = 20
FLOOR = 100
CANDIDATES_MAX = 400


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


def top(links: dict) -> str | None:
    """The item far ahead of the next (``RATIO``x and ``FLOOR``), from ``{item: in-links}``; else None."""
    if not links or len(links) > CANDIDATES_MAX:
        return None
    ranked = sorted(links.items(), key=lambda kv: (-kv[1], kv[0]))
    first = ranked[0][1]
    second = ranked[1][1] if len(ranked) > 1 else 0
    return ranked[0][0] if first >= FLOOR and first >= RATIO * second else None


def _store(worlds):
    from .claim_store import _store_ask
    return _store_ask(worlds)


def picker(worlds, pin_to):
    """``(name, the loop's items for it, lang) -> (item, full label, pin)`` or None; None when off or no store is
    mounted. ``pin_to(item) -> (S -> a context pinning S to item)`` (the board's own pin, ``ask_namesakes.seed_for``)."""
    ask = _store(worlds) if on() else None
    if ask is None or pin_to is None:
        return None
    seen: dict = {}

    def links(q: str) -> int:
        if q not in seen:
            seen[q] = int((ask({"op": "pointing_at", "value": q, "limit": 1}) or {}).get("total", 0))
        return seen[q]

    def pick(name: str, items, lang: str = "en"):
        got = ask({"op": "name", "text": str(name)}) or {}
        if "too_many" in got:
            return None
        cands = {h["id"] for h in got.get("hits", []) if h.get("id") and h.get("how") in ("exact", "folded")
                 and h.get("kind") in (0, 1) and h.get("lang") in ("en", "fr", "mul")}
        if len(cands) > CANDIDATES_MAX:
            return None
        q = top({c: links(c) for c in cands})
        if q is None or q not in set(items or ()):
            return None
        return q, label(ask, q, lang) or name, pin_to(q)
    return pick


def label(ask, q: str, lang: str) -> str | None:
    """The item's store label in ``lang``, else English, else ``mul``."""
    names = (ask({"op": "get", "id": q}) or {}).get("names", [])
    by = {n[0]: n[2] for n in names if len(n) > 2 and n[1] == 0}
    return by.get(lang) or by.get("en") or by.get("mul")


__all__ = ["CANDIDATES_MAX", "FLAG", "FLOOR", "RATIO", "label", "on", "picker", "top"]
