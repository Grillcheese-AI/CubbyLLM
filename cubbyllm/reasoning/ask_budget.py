"""ask_budget -- the slow tail is opt-in (order 0092, addendum step 8; ``CB_ASK_BUDGET=<seconds>``, unset: off).

On, a first answer uses the store and Wikidata inside the budget (6 s in the order): a Wikidata call that would start
after it is a miss, as offline (the cache still answers; a call already in flight finishes), so the walk ends with
what it has and the reply is what it has, or that it has no record yet -- with 0079's offer to look it up. The web
and its page reader run only on an ask that carries the user's yes to that offer (``with yes():`` around the ask:
the board's chat turn when its route carries the offer's question, ``POST /ask`` with ``"yes": true``; 0093's news
route when it lands). Off: no deadline, the web as before.

Per thread: an ask's deadline is its own; the source's worker threads (``CB_WD_PARALLEL``) finish the calls they
were handed.

Wired: WIRED (``AskLoop.ask``, ``AskRecall._walk_setup``, ``WikidataSource._get``, ``cubby_serve.post``;
``unbounded``: ``reasoning/practice.py``, order 0132).
"""
from __future__ import annotations

import contextlib
import os
import threading
import time

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED

_local = threading.local()


def budget_s() -> float | None:
    """The budget in seconds; None when off (unset, empty or not a positive number) or inside ``unbounded()``. Under
    order 0130's stress budget (``CB_STRESS_BUDGET=1``), scaled down by the load, at most by half."""
    if getattr(_local, "unbounded", False):
        return None
    try:
        v = float(os.environ.get("CB_ASK_BUDGET") or 0)
    except ValueError:
        return None
    if v <= 0:
        return None
    from ..affect import stress_budget
    return stress_budget.seconds(v) if stress_budget.on() else v


@contextlib.contextmanager
def clock():
    """One ask's deadline on this thread (nothing when off); yields a dict that says whether the budget ran out."""
    b = budget_s()
    if b is None:
        yield None
        return
    old = getattr(_local, "deadline", None), getattr(_local, "state", None)
    _local.deadline, _local.state = time.perf_counter() + b, {"over": False, "web_held": False}
    try:
        yield _local.state
    finally:
        _local.deadline, _local.state = old


def over() -> bool:
    """True when this thread's ask is past its budget (and says so on its state); False off or outside an ask."""
    d = getattr(_local, "deadline", None)
    if d is None or time.perf_counter() < d:
        return False
    _local.state["over"] = True
    return True


@contextlib.contextmanager
def unbounded():
    """Order 0132: the asks inside run with no deadline on this thread (practice in a nap has no turn budget)."""
    old = getattr(_local, "unbounded", False)
    _local.unbounded = True
    try:
        yield
    finally:
        _local.unbounded = old


@contextlib.contextmanager
def yes(given: bool = True):
    """The asks inside run with the user's yes: the web may run."""
    old = getattr(_local, "yes", False)
    _local.yes = bool(given) or old
    try:
        yield
    finally:
        _local.yes = old


def fallbacks(tiers: list) -> list:
    """The tiers after Wikidata (the web) for this ask: all of them off or with a yes; none on without one."""
    if budget_s() is None or getattr(_local, "yes", False) or not tiers:
        return tiers
    if getattr(_local, "state", None) is not None:
        _local.state["web_held"] = True
    return []
