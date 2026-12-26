"""cubbyllm/reasoning/end_dates.py -- a value whose source gave only an end has ended; it is not undated (order 0147 (b),
under order 0152's flag ``CB_STATEMENT_TIME=1``; off, nothing here runs and the walk is unchanged).

Order 0147's after read, c018 (2026-12-24): "Ngerulmud is the capital of Palau, isn't it?" refused on a repeat. The
first world held Ngerulmud (``start`` 2006-10-07) and Koror (``end`` 2006-10-06, no start). The hop's tie-break,
``pipeline._latest_dated``, counted Koror as undated, because it has no point and no start, before its rule that drops
the values whose end the source stated; so the set was "unordered" and the hop refused. On, a value with an end that
has come is an ended value whatever else it lacks, and drops out with the others; an end later than today has not come.
A value with no point, no start and no end still leaves the set unordered.

Wired: WIRED (``pipeline._latest_dated``).
"""
from __future__ import annotations

import os
import time

__wiring__ = "WIRED"


def on() -> bool:
    """Order 0152's flag (``statement_time.on()`` where that module is): the statements' own dates."""
    return os.environ.get("CB_STATEMENT_TIME") == "1"


def today() -> str:
    return time.strftime("%Y-%m-%d")


def ended(when: dict) -> bool:
    """On: the source stated an end, and it has come (a BCE end, "-0044...", sorts before any year of ours)."""
    end = when.get("end")
    return bool(end) and str(end)[:10] <= today()
