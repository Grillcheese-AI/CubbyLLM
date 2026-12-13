"""cubbyllm/reasoning/store_guards.py -- order 0136: three faults that said nothing when they happened, behind
``CB_STORE_GUARDS=1`` (off by default; off, every turn is what it was).

- **A failed label batch is split, and an id that still fails is named** (`read_labels`). The store answers a
  ``labels`` batch whole or not at all: one id it cannot read (a cold chunk missing) fails the batch, and the store
  world kept only the strings it got back, so a large item lost every fact whose value is an item (Constantine the
  Great kept 4 facts of 78 while the cold tier was missing; 0101). On, a failed batch is asked again in halves, down
  to single ids; an id that still fails is kept on the world (`failed`) and named in the turn's record
  (``store_faults``, `mark` and `note`), never read as "no label".
- **A self-statement is not a fact** (`self_statement`, `self_value`). "Burundi is the country of Burundi" is a
  statement of the store (a country's own country), and the walk spoke it for "where is burundi country?" (webq:1746,
  0101 step 8). On, a fact whose value is its own subject -- the same id in the store, the same label once normalised
  in any world -- is not handed to a hop: the hop has found nothing.
- **The hedge reads the world a copied fact comes from** (`copied`, `holder`). A fact the store holds, restated by the
  live source, is copied into the first world (`learn.py`, 2026-10-24: so the walk sees it beside its siblings), its
  provenance left as the store's. `Stores.held_by` then answered "the first world's own", which has no date, so the
  time checks (`ask_memory._snapshot`, `_undated`, `_dates`; `ask_source_first`) lost the store's "as of 2025" and
  hedged it "at one point": webq:1746, "Burundi was a country of burundi at one point." (0101 step 8, replayed: the
  fact was in the store only until that turn's fetch restated it). On, such a copy answers for the world behind.
  The hedge itself is unchanged: an undated value that changes, in a world with no date, is still said at one point.
- The cold tier's check before a run is not here: it changes no answer, so it is always on, and it reads the store's
  folder (`cubby_serve/wd_world.cold_check`).

Wired: WIRED (`worlds/wd_store_world.WdStoreWorld._labels` and `_entity_rows`, `pipeline._walk`, `ask.AskLoop.ask`,
`learn.py`'s duplicate rule, `ask_memory`'s time checks, `ask_source_first`).
"""
from __future__ import annotations

import os

__wiring__ = "WIRED"

KEPT = 10_000                                            # the failed ids a world remembers (oldest dropped)


def on() -> bool:
    return os.environ.get("CB_STORE_GUARDS") == "1"


def read_labels(ask, ids: list[str], lang: str) -> tuple[dict, list[str]]:
    """({id: label}, [ids that failed alone]): the batch, and on an error answer its two halves, down to single ids."""
    got = ask({"op": "labels", "ids": list(ids), "lang": lang}) or {}
    if "error" not in got:
        return {k: v for k, v in got.items() if isinstance(v, str)}, []
    if len(ids) == 1:
        return {}, [ids[0]]
    half = len(ids) // 2
    a, fa = read_labels(ask, ids[:half], lang)
    b, fb = read_labels(ask, ids[half:], lang)
    return {**a, **b}, fa + fb


def failed(world, ids) -> None:
    """Keep ids the store could not read on ``world`` (``label_failures``, in order; ``label_failed_n``, a count)."""
    log = world.__dict__.setdefault("label_failures", [])
    log.extend(sorted(ids))
    world.label_failed_n = getattr(world, "label_failed_n", 0) + len(ids)
    if len(log) > KEPT:
        world.__dict__["_label_dropped"] = world.__dict__.get("_label_dropped", 0) + len(log) - KEPT
        del log[:len(log) - KEPT]


def _worlds(world) -> list:
    """The world and every world it stacks (`hdc_store.Stores`: ``primary`` and ``others``)."""
    subs = [getattr(world, "primary", None)] + list(getattr(world, "others", ()) or ())
    return [world] + [w for sub in subs if sub is not None and sub is not world for w in _worlds(sub)]


def mark(loop) -> dict:
    """Where each world's failed ids stand before a turn (its count so far)."""
    return {id(w): getattr(w, "label_failed_n", 0) for w in _worlds(loop.world)}


def note(loop, rec: dict | None, before: dict | None) -> None:
    """Name in the turn's record (``store_faults``) the ids the store failed to read during the turn."""
    if rec is None or before is None:
        return
    out = []
    for w in _worlds(loop.world):
        n = getattr(w, "label_failed_n", 0) - before.get(id(w), 0)
        if n > 0:
            out += [{"world": getattr(w, "name", type(w).__name__), "id": i, "op": "labels"}
                    for i in w.__dict__.get("label_failures", [])[-n:]]
    if out:
        rec["store_faults"] = out


def copied(store, fact: str) -> None:
    """On: remember that the first world holds ``fact`` only as a copy of a world behind (`learn.py`'s duplicate rule)."""
    if on():
        store.__dict__.setdefault("copied", set()).add(" ".join(fact.split()))


def holder(world, fact: str):
    """`held_by`, but on, a copy in the first world answers for the first world behind that holds the fact."""
    h = world.held_by(fact)
    if h is None and on() and " ".join(fact.split()) in world.__dict__.get("copied", ()):
        return next((o for o in getattr(world, "others", ()) if fact in o), None)
    return h


def self_statement(t) -> bool:
    """On: the triple's value is its subject, by label once normalised (any world)."""
    if not on() or t is None:
        return False
    from .planner import normalize
    return bool(t.subj) and normalize(t.subj) == normalize(t.obj)


def self_value(qid: str, s: dict) -> bool:
    """On: a store statement of ``qid`` whose value is ``qid`` itself (the same id)."""
    if not on():
        return False
    v = s.get("value")
    return isinstance(v, dict) and str(v.get("entity", "")).upper() == qid.upper()


__all__ = ["copied", "failed", "holder", "mark", "note", "on", "read_labels", "self_statement", "self_value"]
