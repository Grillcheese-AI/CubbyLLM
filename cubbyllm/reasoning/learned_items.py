"""cubbyllm/reasoning/learned_items.py -- the items a learned fact was fetched with (order 0147, Cowork 2026-12-24 (a)).

Behind ``CB_FACT_ITEMS=1`` (``fact_items``'s flag). When the ask loop learns a fact from a source that resolved an
item, the store it writes the fact into keeps the fetch's items beside it:

- the subject's item, the one the source resolved for the entity it was asked (``WikidataSource.last["qid"]``);
- the value's items, the source's link for that fact's text (``WikidataSource.links``).

``fact_items`` reads them when no world's own statements say the fact: the learned world records what it learned
from. 0147's after read (2026-12-24): a question asked again walked the fact the first ask had learned, which carried
no items, and the claim check, matching by item, refused the repeat (5 of the 7 claims that split).

The items are kept in memory, beside the store's facts (like its ``times``). No stored record changes its format:
the loop's record already has ``fact_items``. A fact learned before this (in an earlier session, or made durable by
the sleep cycle) has no items until a source states it again. Until then its items are unknown, and the claim check
refuses (``value_unresolved``); it never guesses. A source that resolves no item (the web, a test source) records
nothing. Off, nothing is written or read.

Wired: WIRED (``learn.learn_and_answer`` notes each fetched fact; ``fact_items.items`` reads).
"""
from __future__ import annotations

from .fact_items import on

__wiring__ = "WIRED"

KEPT = 200_000                                           # the facts whose items are remembered (oldest dropped)
ATTR = "_learned_items"


def _key(subj: str, rel: str, obj: str) -> str:
    from .planner import normalize
    return normalize(f"{obj} is the {rel} of {subj}")


def note(store, triple, src, last: dict | None) -> None:
    """Keep what the source fetched ``triple`` with, on ``store``: the subject's item and the value's items."""
    if not on() or store is None or not hasattr(triple, "subj"):
        return
    from .planner import normalize
    q = (last or {}).get("qid")
    vals = list(((getattr(src, "links", None) or {}).get(normalize(f"{triple.obj} is the {triple.rel} of {triple.subj}"))
                 or ()))
    if not q and not vals:
        return
    try:
        got = vars(store).setdefault(ATTR, {})
    except TypeError:                                    # a store with no __dict__ keeps nothing
        return
    e = got.setdefault(_key(triple.subj, triple.rel, triple.obj),
                       {"subject": [], "value": [], "world": getattr(src, "name", type(src).__name__)})
    for k, ids in (("subject", [q] if q else []), ("value", vals)):
        e[k] = sorted(set(e[k]) | set(ids))             # two fetches behind one fact text: both items, never one chosen
    while len(got) > KEPT:
        got.pop(next(iter(got)))


def of(world, subj: str, rel: str, obj: str) -> dict | None:
    """``{"subject", "value", "world"}`` the fact (subj, rel, obj) was learned with in ``world``, or None."""
    d = vars(world) if hasattr(world, "__dict__") else {}
    got = (d.get(ATTR) or {}).get(_key(subj, rel, obj))
    return dict(got) if got else None


__all__ = ["ATTR", "KEPT", "note", "of"]
