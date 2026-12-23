"""cubbyllm/reasoning/hop_values.py -- the loop's record of every value its last hop held (order 0017).

The walk (``pipeline._walk``) keeps, on each hop's ``HopTrace.values``, every object the lookup held there before any
narrowing; a hop found by search lists none (a search does not enumerate). ``record(lr)`` puts the last hop's on the
ask loop's record as ``hop_values`` (``[{"value": ...}]``), with ``CB_CLAIM_CHECK=1`` only: off, the record is
unchanged. Record only: nothing the loop says depends on it. The claim check reads it for "no" (``claim_turn``):
none listed, no "no". The values are labels; their items are resolved by the claim check's name lookup.

Wired: WIRED (``ask.AskLoop.ask``'s record).
"""
from __future__ import annotations

__wiring__ = "WIRED"


def record(lr) -> dict:
    from . import claim
    if not claim.on():
        return {}
    trace = list(getattr(getattr(lr, "result", None), "trace", None) or [])
    last = trace[-1] if trace else None
    vals = getattr(last, "values", None) if last is not None else None
    return {"hop_values": [{"value": v} for v in vals] if vals is not None else None}
