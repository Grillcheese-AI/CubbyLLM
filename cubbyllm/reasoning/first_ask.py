"""first_ask -- the first date of birth anyone asks (order 0162, ``CB_FIRST_ASK=1``; off: nothing here runs, and the
tail's split, the siblings lever, the question's name runs and the relation placement are as before).

0160's read refused its first 60 date-of-birth rows in both arms. Each was restated rightly as "What is the date of
birth of X?". On a store that held no date of birth yet, the walk found nothing. The siblings lever then split the
tail at its longest HELD prefix, "date" (P585's alias), turned it into P585's "occurred on", and fetched "birth of X":
0 results. Once the store held one date of birth, the same question was answered. The placement could not pin the
split either, because the subject it placed was "Vincent Fago's" and the store has no item by that name.

1. **The split keeps to the placed relation** (`split`, read by ``plan_verify.split_tail``; `sibling_ok`, read by
   ``learn.resolve_siblings``). When the relation is placed on a property (``place_relation.apply``: placed, or the
   item not found or not carrying it; `pin`), the tail splits only into that property's own label and aliases, and
   the siblings lever never leaves that property. Placed or not, a held prefix shorter than a name the property
   table gives the whole span does not win over that name: "date" | "birth of X" loses to "date of birth" | "X";
   "date" | "battle of hastings" stays (no property is named "date of battle"). The property table is the only
   source of names (``place_relation.load``; ruling 2's ``one``: a label first, else a single property's alias).
2. **The possessive leaves the seed** (`possessive`, read by ``slots.NameIndex.spans`` on the question's capitalised
   runs, which the subject placement reads too): "Zuiho Yamaguchi's" is "Zuiho Yamaguchi", "Charles Dickens'" is
   "Charles Dickens". A name that ends in "s" keeps its own "s", and a run the store holds whole as a label
   ("McDonald's", when the server hands the label lookup in) is kept whole.
3. **A run holding a shorter name wins over it** (`run_over`, read by ``slots.NameIndex.spans``; Cowork, 2026-12-25
   21:40, on item 4): the question's capitalised run "Manu Bonmariage" is the span, not the index's "Manu" inside it
   (the served arm slotted "[E1: Manu] Bonmariage", "[E1: Vytautas] Kasiulis"). Only when every span it meets lies
   inside it; a run that crosses a span's edge is dropped, as before. Written after rows were seen: counted and listed.
4. **The replan reads a held label as its property** (`replan`, read by ``learn.search_and_learn``'s replan after a
   fetch; Cowork, 2026-12-25 22:03): the plan said "birthplace", held, the fetch brought "place of birth", and the
   replan went back to "birthplace" untranslated (held) and asked for it again; now a held label the table names
   is translated like an unheld one. Written after rows were seen: counted and listed.

Wired: WIRED (``plan_verify.split_tail``, ``learn.resolve_siblings``, ``slots.NameIndex.spans`` (rules 2 and 3),
``place_relation.apply``).
"""
from __future__ import annotations

import contextvars
import os
import re

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED

PIN: contextvars.ContextVar = contextvars.ContextVar("first_ask_pin", default=None)   # (seed folded, pid, wordings)
PLACED_CASES = ("placed", "no_item", "not_carried")          # the relation is placed; the item may not be
_POSS = re.compile(r"(?:['\u2019][sS]|(?<=[sS])['\u2019])$")   # "X's" / "X’s"; "Dickens'" (after an s only)


def on() -> bool:
    return os.environ.get("CB_FIRST_ASK") == "1"


def pin(got: dict, seed: str) -> None:
    """``place_relation.apply``'s hook: this ask's placed property, kept for the split and the siblings lever (cleared
    on every ask; set only when the relation is placed, the item found or not)."""
    PIN.set(None)
    if not on() or got.get("case") not in PLACED_CASES or not got.get("pid"):
        return
    from .id_read import fold
    from .place_relation import load
    PIN.set((fold(seed), got["pid"], frozenset(load()["wordings"].get(got["pid"], ()))))


def _pinned(tail: str):
    """The pin, when it is this tail's: the tail ends with the placed seed (a stale pin of another ask is not)."""
    p = PIN.get()
    if p is None or not p[0]:
        return None
    from .id_read import fold
    return p if fold(tail).endswith(" " + p[0]) else None


def split(tail: str, held: str | None) -> str | None:
    """The tail's relation when the table's names decide it (rule 1), else None and `held` stands. `held` is the
    prefix the store's relations gave (``tail_relation`` or ``tail_match``), or None. Off: None."""
    if not on() or " of " not in tail:
        return None
    from .place_relation import load, one
    from .planner import normalize, of_prefixes
    pre = of_prefixes(tail)                                  # longest first
    p = _pinned(tail)
    if p is not None:
        own = next((x for x in pre if normalize(x) in p[2]), None)
        if own is not None:
            return own
    if held is None:
        return None
    t = load()
    whole = next((x for x in pre if one(x, t) is not None), None)
    return whole if whole is not None and len(whole) > len(held) else None


def sibling_ok(relation: str) -> bool:
    """May the siblings lever translate this hop's relation? Not when a relation is placed and this is none of the
    placed property's names (rule 1). Off, or nothing placed: True."""
    p = PIN.get() if on() else None
    if p is None:
        return True
    from .planner import normalize
    return normalize(relation) in p[2]


def run_over(spans: list, s: int, e: int) -> list | None:
    """The spans without those the run [s, e) holds, when the run holds every span it meets and is longer than each
    (rule 3); else None and the run is dropped, as before. Off: None."""
    if not on():
        return None
    met = [t for t in spans if t[1] < e and s < t[2]]
    if not met or any(not (s <= a and b <= e) or (a, b) == (s, e) for _, a, b in met):
        return None
    return [t for t in spans if t not in met]


def replan(plan, labels: list, unheld: list, known, aliases: dict, resolve) -> tuple:
    """Rule 4: on the replan after a fetch, a held label the property table names as a property is read as that
    property, the same as an unheld one: translated once more against what the store holds now. ``resolve(plan, [r],
    aliases)`` is ``learn.resolve_relations`` with the turn's resolvers. An ambiguity, or a translation into the label
    itself, leaves the plan and the aliases as they were. -> (plan, [(label, translated)]); off: (plan, [])."""
    if not on():
        return plan, []
    from .place_relation import load, one
    from .planner import normalize
    t, out = load(), []
    for r in labels:
        if not r or r in unheld or r not in known or one(r, t) is None:
            continue
        if normalize(r) not in {normalize(x) for x in plan.relations if x} and \
                not plan.tail.lower().startswith(r.lower() + " of "):    # hop 0's relation is in the tail
            continue
        al = {k: list(v) for k, v in aliases.items()}
        p2, got, amb = resolve(plan, [r], al)
        got = [x for x in got if normalize(x[0]) != normalize(x[1])]
        if amb is None and got:
            plan, out = p2, out + got
            aliases.update(al)
    return plan, out


def possessive(text: str, end: int, labels=None) -> tuple:
    """(text, end) with a possessive's "'s" or "'" taken off a capitalised run (rule 2). Off, no possessive, or a
    label the store holds whole: as given."""
    if not on():
        return text, end
    m = _POSS.search(text)
    if m is None:
        return text, end
    if labels is not None and labels(text):
        return text, end
    base = text[:m.start()].rstrip()
    return (base, end - (len(text) - len(base))) if base else (text, end)
