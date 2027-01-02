"""cubbyllm/reasoning/fetched_for.py -- which item a certified value was read for (order 0186, item 1's third piece).

0186's count found 95 certified values that weren't the store's. 69 could be told to be about the row's own item:
45 by `id_read`'s item, 24 by the fetched fact's name. 26 couldn't, because their records named no item: 22 had
neither an id read nor a fetched fact, and the 4 cut seeds named only the cut name. On every certified row the record
now says it, flag or no flag (Cowork, 2026-12-31 11:29: "it is a record, not a behaviour"):

    rec["fetched_for"] = {"subject": the last hop's subject, "items": [item ids], "how": ...}

`how` is where the item comes from:
- `"id_read"`: the walk was placed and read by its ids (order 0157; `rec["id_read"]["qid"]`);
- `"fetch"`: the fact was fetched this turn, and `items` are what the source resolved for the name it was asked
  (`learn.Provenance.item`, the fetch's `last["qid"]`); two fetches behind one fact give both items, never one chosen;
- a world's name: the store's own items for the fact (`fact_items.items`: its statements, or what a fact learned
  earlier was fetched with, which 0147's `CB_FACT_ITEMS=1` keeps);
- `None`: nothing recorded it, and `items` is empty: unknown, never a guess.

Record only: nothing the loop says depends on it, and a refused row gets nothing.

Wired: WIRED (`ask.AskLoop.ask`'s record, after the walk and on the loci reader's return).
"""
from __future__ import annotations

__wiring__ = "WIRED"


def record(lr, rec: dict, world) -> dict:
    """``{"fetched_for": {...}}`` for a certified ``rec`` (module doc); ``{}`` when it isn't certified."""
    if not rec.get("verified"):
        return {}
    trace = [h for h in (getattr(getattr(lr, "result", None), "trace", None) or []) if getattr(h, "triple", None)]
    last = trace[-1] if trace else None
    subj = last.triple.subj if last is not None else None

    def out(items, how) -> dict:
        return {"fetched_for": {"subject": subj, "items": sorted(set(items)), "how": how}}

    qid = (rec.get("id_read") or {}).get("qid")
    if qid:
        return out([qid], "id_read")
    if last is None:
        return out([], None)
    from .planner import normalize
    key = normalize(last.fact)
    got = [p.item for p in (getattr(lr, "learned", None) or []) if getattr(p, "item", None) and normalize(p.fact) == key]
    if got:
        return out(got, "fetch")
    if world is not None:
        from .fact_items import _worlds, items
        e = items(_worlds(world), last.triple.subj, last.triple.rel, last.triple.obj, last.fact)
        if e["subject"]:
            return out(e["subject"], e["world"])
    return out([], None)


__all__ = ["record"]
