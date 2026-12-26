"""restate_place -- the everyday restate goes through the placement (order 0155's item 2c, under ``CB_PLACE_SUBJECT=1``
and ``CB_PLACE_RELATION=1`` both; either off: nothing here runs and the restate walks its own seed, as before).

The restate (`everyday.EverydayForms.restate`) reads a question's shape off its words ("What is the capital of X?",
"Quelle est la monnaie de X ?", "Where was X born?": 489 forms over 277 relations) and hands the loop a plan seeded
with the words the form captured. The seat is never called, so no placement ran on these questions: 0152's two kills
("Siam", "Gambie") and 0158's English tenth class were walked by the name as written. Here, with both flags:

1. **The subject is placed on the question as written,** through the slot table's own name index
   (`slots.NameIndex.spans`, which runs `place_subject.place`), as on any question the seat reads.
2. **A stopped placement is refused** (``placement_stopped``), as on the seat's path (`id_read.stopped`).
3. **The relation is placed on the restate's own wording,** "What is the <relation> of <the placed name>?"
   (`place_relation.apply`: 0154's rules, the store confirming; a conflict is refused as there).
4. **Both placed:** the plan is the placed property's label and the placed name, and the loop walks it by its ids
   (`id_read.walker`, order 0157).
5. **Either abstains** (several spans or none, a shared name, a relation the table doesn't place): the restate's own
   plan and seed, as today. Nothing changes on a shared name until the shared-name order.

Wired: WIRED (``AskLoop._ask``, where the restate's plan is read).
"""
from __future__ import annotations

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED


def on() -> bool:
    from . import id_read
    return id_read.on()


def _index(emitter, depth: int = 4):
    """The slot table's name index behind the loop's emitter (a ContextualEmitter's programs seat, a SlotEmitter)."""
    for _ in range(depth):
        if emitter is None:
            return None
        index = getattr(emitter, "index", None)
        if index is not None and hasattr(index, "spans"):
            return index
        adapters = getattr(emitter, "adapters", None)
        emitter = adapters.get(getattr(emitter, "default", "programs")) if isinstance(adapters, dict) else \
            getattr(emitter, "inner", None)
    return None


def wording(rel: str, name: str) -> str:
    return f"What is the {rel} of {name}?"


def plan(loop, question: str, ed: tuple, rec: dict) -> tuple:
    """(the plan, ([relation], seed), or None when the turn is refused (the reason in ``rec``); the restatement the
    walk is asked, with the placed name written as the question wrote it where both are placed)."""
    restated, rel, seed = ed
    if not on():
        return ([rel], seed), ed
    from . import id_read, place_relation, place_subject
    from .planner import normalize
    index = _index(getattr(loop, "emitter", None))
    spans = index.spans(question) if index is not None else place_subject.place(question, [], None)
    if id_read.stopped(question):
        rec["reason"] = "placement_stopped"
        return None, ed
    if len(spans) != 1:
        return ([rel], seed), ed
    name = spans[0][0]
    placed = id_read.seed_norm(question, normalize)(name)       # the placed name as placed (0157's rule 4)
    rels = place_relation.apply(loop, wording(rel, name), [rel], placed, rec)
    if rels is None:                                            # the restate's relation and the placed one conflict
        return None, ed
    if (rec.get("placed_relation") or {}).get("case") != "placed":
        return ([rel], seed), ed
    return (rels, placed), (restated.replace(f" of {seed}", f" of {name}", 1), rels[0], placed)
