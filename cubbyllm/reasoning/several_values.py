"""several_values -- several standing values are said together where the property holds several (order 0155's
item 2d, under CB_PLACE_SUBJECT=1, CB_PLACE_RELATION=1 and CB_STATEMENT_TIME=1; any of them off: nothing here runs,
and the walk refuses a hop with several values as before, ``ambiguous_hop``).

Only on the read by id (`id_read.walker`): the subject placed on one item, the relation on one property, the item's
statements read from the live source with their ranks and dates. Asked now:

1. **The source's rank first** (`statement_time.pick`): where it marks statements preferred, only those stand. One
   value left: that value, as today.
2. **Several values still stand at the best rank.** The property's own constraint, read from the property's item in
   the source (`constraint`), tells a property that holds several values from one that holds one:
   - **neither the single-value constraint (Q19474404) nor the single-best-value one (Q52060874):** the property
     holds several. Every standing value at the best rank is said, in the source's order. Nothing is asked back.
   - **the single-value constraint:** the property holds one. Two standing values are said together only when the
     item is one of the constraint's exceptions (P2303), or when each standing statement carries one of its
     separators (P4155) that is not a time: a time qualifier doesn't tell apart two statements standing now.
     Otherwise they are a conflict, refused as today.
   - **the single-best-value constraint:** as today (`SINGLE_BEST_AS_TODAY`).
   - **the constraint can't be read:** a conflict, refused as today.
3. **Each value said is certified** as its own branch of the hop (`pipeline._explore`), within the walk's own
   budget of branches. Every branch certified: said together (`say`). A branch not certified, or more values than
   the budget: refused as today.

The live source can't be read (the store's statements, `id_read` rule 3): no rank and no dates beside the facts, so
nothing here applies.

Wired: WIRED (``id_read.walker`` sets the verdict for the walk it runs; ``pipeline._walk`` keeps the values,
``pipeline.answer`` says them).
"""
from __future__ import annotations

import contextvars

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED

SINGLE, SINGLE_BEST = "Q19474404", "Q52060874"
CONSTRAINT, EXCEPTION, SEPARATOR = "P2302", "P2303", "P4155"
TIME_QUALIFIERS = ("P580", "P582", "P585")             # start, end, point in time: they part statements in time only
SINGLE_BEST_AS_TODAY = True                             # 2d's text: the single-best-value constraint is as today
# The id read's verdict for the walk it runs: "several" (said together) or "one"; None outside it
HOLDS: contextvars.ContextVar[str | None] = contextvars.ContextVar("several_values_holds", default=None)


def on() -> bool:
    from . import id_read, statement_time
    return id_read.on() and statement_time.on()


def _id(snak: dict) -> str | None:
    v = ((snak or {}).get("datavalue") or {}).get("value")
    return v.get("id") if isinstance(v, dict) else None


def constraint(source, pid: str) -> dict | None:
    """The property's own constraint, from its item in the live source: {kind, exceptions, separators}, kind None
    for neither constraint; None when the property's item can't be read."""
    claims = source._claims(pid) if hasattr(source, "_claims") else None
    if not claims:
        return None
    for st in claims.get(CONSTRAINT, []):
        kind = _id(st.get("mainsnak")) if st.get("rank") != "deprecated" else None
        if kind in (SINGLE, SINGLE_BEST):
            q = st.get("qualifiers") or {}
            return {"kind": "single value" if kind == SINGLE else "single best value",
                    "exceptions": sorted({x for x in map(_id, q.get(EXCEPTION, [])) if x}),
                    "separators": sorted({x for x in map(_id, q.get(SEPARATOR, [])) if x})}
    return {"kind": None, "exceptions": [], "separators": []}


def standing_best(statements: list, end_of_item) -> list:
    """The statements standing now at the best rank, in the source's order."""
    from . import statement_time as T
    from ..sources.wikidata_times import WikiTimes
    now = [st for st in statements if T.standing(T.read(st, WikiTimes._qual_times(st), end_of_item))]
    return [st for st in now if st.get("rank") == "preferred"] or now


def verdict(c: dict | None, qid: str, statements: list, end_of_item=None) -> str:
    """'several' where the property holds several values for this item, 'one' where two standing values conflict."""
    if c is None:
        return "one"
    if c["kind"] is None:
        return "several"
    if c["kind"] == "single best value" and SINGLE_BEST_AS_TODAY:
        return "one"
    if qid in c["exceptions"]:
        return "several"
    seps = set(c["separators"]) - set(TIME_QUALIFIERS)
    now = standing_best(statements, end_of_item)
    return "several" if len(now) > 1 and all(seps & set(st.get("qualifiers") or {}) for st in now) else "one"


def prepare(source, qid: str, pid: str, statements: list | None):
    """The verdict for the walk the id read runs (a token to reset after it); None when nothing here applies."""
    if not on() or not statements:
        return None
    from . import statement_time as T
    claims = source._claims(qid) if hasattr(source, "_claims") else {}
    return HOLDS.set(verdict(constraint(source, pid), qid, statements, T.item_end(claims or {})))


def done(token) -> None:
    if token is not None:
        HOLDS.reset(token)


def kept(cands: list, times) -> list | None:
    """At a hop the walk would refuse: the standing values at the best rank, one fact each, in the source's order,
    when the property holds several and the question asks about now; None otherwise."""
    from . import statement_time as T
    from .planner import normalize
    if HOLDS.get() != "several" or not T.ASKED_NOW.get() or not times:
        return None
    ws = [(f, t, T._when(times, f)) for f, t in cands]
    if not all("rank" in w for _f, _t, w in ws):
        return None
    now = [x for x in ws if T.standing(x[2])]
    now = [x for x in now if x[2]["rank"] == "preferred"] or now
    out, seen = [], set()
    for f, t, _w in now:
        if normalize(t.obj) not in seen:
            seen.add(normalize(t.obj))
            out.append((f, t))
    return out if len(out) > 1 else None


def say(branches: list, overflow: bool) -> list | None:
    """The branches to say together, in the source's order: every one finished and certified, each with a value of
    its own; None otherwise (the refusal stands)."""
    if overflow or len(branches) < 2 or any(b["status"] != "verified" for b in branches):
        return None
    keys = [" ".join(str(b["answer"] or "").lower().split()) for b in branches]
    return branches if len(set(keys)) == len(keys) else None
