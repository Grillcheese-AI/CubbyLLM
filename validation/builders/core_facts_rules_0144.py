"""validation/builders/core_facts_rules_0144.py -- order 0144: the facts builder's rules from Cowork's read of the
frames sample (2026-12-24, 11:49), kept apart so ``core_facts_0144.py`` stays under 300 lines.

- **The dead and the dissolved** (``gone``): a subject with a date of death (P570) or of dissolution (P576) says an
  undated time-sensitive value in the past, never "as of" the dump.
- **Its own name** (``not_own_label``): P225 equal to the subject's label in a language is no fact in that language.
- **Monolingual text** (``say_both``): P1843's value in each language from that language's own statement (or
  ``mul``), else no fact in that language.
- **Birth and death places** (``settle``): a P19 or P20 value that is not a city, town or village is replaced by the
  nearest one up its P131 chain, at most 3 steps; the value stays as it is when none is found. Replaced facts are
  marked: they differ from the store's direct value.
- **Head of state** (``sovereign``): P35 only for a subject whose class reaches sovereign state (Q3624078).

Wired: STANDALONE (``core_facts_0144.facts`` calls it).
"""
from __future__ import annotations

__wiring__ = "STANDALONE"

DEATH, DISSOLVED, BIRTHPLACE, DEATHPLACE, ADMIN, HEAD_OF_STATE, TAXON_NAME = 570, 576, 19, 20, 131, 35, 225
SETTLEMENT = {"Q515", "Q3957", "Q532", "Q486972"}     # city, town, village; human settlement (all three's class)
SOVEREIGN = "Q3624078"
CLASS_STEPS, ADMIN_STEPS = 6, 3


def gone(e: dict) -> bool:
    """The subject has a date of death or of dissolution."""
    return any(s.get("pid") in (DEATH, DISSOLVED) for s in e.get("statements", []))


def _reaches(st, q: str, targets: set) -> bool:
    classes = st.items(q, 31)
    seen, front = set(classes), list(classes)
    for _ in range(CLASS_STEPS):
        if seen & targets:
            return True
        front = [c for f in front for c in st.items(f, 279) if c not in seen]
        seen |= set(front)
    return bool(seen & targets)


def sovereign(st, q: str) -> bool:
    return _reaches(st, q, {SOVEREIGN})


def settle(st, v: str) -> str | None:
    """``v`` itself when it is a city, town or village; else the nearest one up its P131 chain; None: none found."""
    if _reaches(st, v, SETTLEMENT):
        return v
    front, seen = [v], {v}
    for _ in range(ADMIN_STEPS):
        front = [p for f in front for p in st.items(f, ADMIN) if p not in seen]
        seen |= set(front)
        for p in front:
            if _reaches(st, p, SETTLEMENT):
                return p
    return None


def say_both(vals, v, node, datatype, en: dict, fr: dict) -> tuple:
    """(English words, French words) for a main value; a monolingual text only in its own language (or ``mul``)."""
    if isinstance(v, dict) and "mono" in v:
        text, lang = v["mono"][0], v["mono"][1]
        return (text if lang in ("en", "mul") else None), (text if lang in ("fr", "mul") else None)
    return vals.say(v, node, datatype, en), vals.say(v, node, datatype, fr)


def not_own_label(pid: int, said: str | None, label: str | None) -> str | None:
    """None for a taxon name that is the subject's own label in that language (a sentence that says nothing)."""
    if pid == TAXON_NAME and said is not None and label is not None and said.strip().lower() == label.strip().lower():
        return None
    return said


def own_labels(e: dict, st, q: str) -> tuple:
    """The entity's own (English, French) labels: its ``names`` (kind 0), ``mul`` for either language, then the
    store's labels op (which holds them for items that are some fact's value, not for most entities)."""
    n = {x[0]: x[2] for x in e.get("names", []) if len(x) > 2 and x[1] == 0}
    return (n.get("en") or n.get("mul") or st.labels([q], "en")[q],
            n.get("fr") or n.get("mul") or st.labels([q], "fr")[q])


__all__ = ["gone", "not_own_label", "own_labels", "say_both", "settle", "sovereign"]
