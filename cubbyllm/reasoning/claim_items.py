"""cubbyllm/reasoning/claim_items.py -- the claim check by items, from the loop's own record (order 0147, items 2-3).

When the loop's record carries ``fact_items`` (``CB_FACT_ITEMS=1``, ``fact_items.record``), the claim check reads
what the loop answered about and with, as items:

- ``value_match(rec, xs)``: the claim's X (``xs``: its items, through the store's labels and aliases in both
  languages) equals the loop's value when their item ids meet; False when both resolve and don't; None when either
  is unknown. Never by spelling: with the record, a value that resolves to no item gives "can't confirm".
- ``subject_ok(rec, names)``: the item the loop answered about is one the claim's subject can name (``names``: the
  subject's items). False: the verdict is "can't confirm", never "no" (nor "yes": a value about another item says
  nothing of this one). None when the record holds no subject item: the caller's older guard decides.

Without the record (the flag off) both return None and the claim check is as 0017 left it.

- ``namesake_holds(...)`` (Cowork 22:03, on its own: it ranks nothing): a "no" stands only when X is not S's value
  under R for any other item the subject's name labels or aliases (read from the store, up to ``NAMESAKES_MAX``;
  beyond, no "no"). The claim may have meant a smaller namesake for which it is true.

Wired: WIRED (``claim_turn.verdict``).
"""
from __future__ import annotations

__wiring__ = "WIRED"


def _last(rec: dict) -> dict | None:
    hops = rec.get("fact_items")
    return hops[-1] if isinstance(hops, list) and hops else None


def recorded(rec: dict) -> bool:
    return _last(rec) is not None


def value_items(rec: dict) -> set:
    last = _last(rec)
    return set(last.get("value") or ()) if last else set()


def subject_items(rec: dict) -> set:
    last = _last(rec)
    return set(last.get("subject") or ()) if last else set()


def value_match(rec: dict, xs: set | None) -> bool | None:
    vi = value_items(rec)
    if not vi or not xs:
        return None
    return bool(vi & set(xs))


def subject_ok(rec: dict, names: set | None) -> bool | None:
    si = subject_items(rec)
    if not si or names is None:
        return None
    return bool(si & set(names))


NAMESAKES_MAX = 60


def namesake_holds(names: set, loop_subject: set, rel: str, xs: set, store_vals) -> str | None:
    """Why no "no" may stand: ``"namesake_holds_x"`` when another item the name stands for holds X under R,
    ``"namesakes_too_many"`` past ``NAMESAKES_MAX``; None when the "no" may stand (or no store reads the others)."""
    if store_vals is None:
        return None
    others = sorted(set(names or ()) - set(loop_subject or ()))
    if len(others) > NAMESAKES_MAX:
        return "namesakes_too_many"
    for q in others:
        if set(store_vals(q, rel) or ()) & set(xs):
            return "namesake_holds_x"
    return None


def held_items(rec: dict) -> list[set]:
    """The last hop's every value as its items (``value_items`` of the record); an unresolved one is an empty set."""
    return [set(e.get("value") or ()) for e in rec.get("value_items") or []]


__all__ = ["NAMESAKES_MAX", "namesake_holds", "held_items", "recorded", "subject_items", "subject_ok", "value_items", "value_match"]
