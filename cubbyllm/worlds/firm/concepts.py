"""cubbyllm/worlds/firm/concepts.py -- ask-words by column concept, for any firm (order 0139; ``CB_FIRM_CONCEPTS=1``).

How a kind of business column is asked for: a start date (started, joined, hired), a phone (number, call, reach), a
role (title, position, job). ``column_concepts.txt`` holds one concept a line: the words a header of that kind holds,
then the words a question asks it with. It is general, not one firm's (Cowork, 2026-12-23 17:22): written from what
business tables hold, never from a round's questions, and counted apart from ``binder.FITTED``.

At mount time ``typed.TypedFirm`` gives each cell and fact the ask-words of its header's concepts (``asks_for``); the
binder counts them as the header's own words. Off (the default), ``asks_for`` is empty and nothing changes.

Wired: STANDALONE (read by ``typed``, behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

import functools
import os
import pathlib
import re

from . import words as W

__wiring__ = "STANDALONE"

FLAG = "CB_FIRM_CONCEPTS"


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


@functools.lru_cache(maxsize=1)
def _lines() -> list[tuple[str, list[str], list[str], str]]:
    """(concept, header words, ask words, shape) per line of ``column_concepts.txt``, as written."""
    out = []
    text = pathlib.Path(__file__).with_name("column_concepts.txt").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.strip() and not line.startswith("#"):
            name, rest = line.split(":", 1)
            heads, asks, shape = (rest.split("|") + ["text"])[:3]
            out.append((name.strip(), heads.split(), asks.split(), shape.strip() or "text"))
    return out


@functools.lru_cache(maxsize=1)
def table() -> tuple[tuple[str, frozenset[str], frozenset[str], str], ...]:
    """(concept, header stems, ask stems, shape) for every line of ``column_concepts.txt``; an ask-word listed under
    more than one concept widens to none (0149: it can't say which)."""
    shared = _shared()
    return tuple((n, frozenset(W.stem(w) for w in h), frozenset(W.stem(w) for w in a) - shared, s)
                 for n, h, a, s in _lines())


@functools.lru_cache(maxsize=1)
def _shared() -> frozenset[str]:
    """The ask stems more than one concept lists."""
    import collections
    n = collections.Counter(st for _n, _h, a, _s in _lines() for st in {W.stem(w) for w in a})
    return frozenset(st for st, k in n.items() if k > 1)


EMAIL = re.compile(r"^\S+@\S+\.\S+$")
PHONE = re.compile(r"^[+()\d\s./-]+$")


def shape_of(values, types=()) -> str:
    """A column's shape from all its values (and their typed kinds): email, phone, date, number or text (0149)."""
    vals = [str(v).strip() for v in values if str(v).strip()]
    if vals and all(EMAIL.match(v) for v in vals):
        return "email"
    if types and all(t == "date" for t in types):      # the typed kinds first: a date's digits look like a phone
        return "date"
    if types and all(t in ("amount", "number") for t in types):
        return "number"
    if vals and all(PHONE.match(v) and sum(ch.isdigit() for ch in v) >= 7 for v in vals):
        return "phone"
    return "text"


def _fits(concept_shape: str, shape: str | None) -> bool:
    return shape is None or concept_shape == "any" or concept_shape == shape


def of(header: str, shape: str | None = None) -> list[str]:
    """The concepts a header's words name (those whose shape the column's values have, when given)."""
    words = W.bag(header or "")
    return [name for name, heads, _a, s in table() if heads & words and _fits(s, shape)]


def asks_for(header: str, shape: str | None = None) -> set[str]:
    """The ask-words (stems) of a header's concepts that fit its column's shape; empty when the flag is off."""
    if not on():
        return set()
    words = W.bag(header or "")
    return set().union(*(asks for _n, heads, asks, s in table() if heads & words and _fits(s, shape)))


@functools.lru_cache(maxsize=1)
def _raw() -> tuple[tuple[frozenset[str], frozenset[str], str], ...]:
    """(header stems, ask words as written, shape) per concept, for the lexicon to widen (``lexicon_mount``)."""
    shared = _shared()
    return tuple((frozenset(W.stem(w) for w in h), frozenset(w for w in a if W.stem(w) not in shared), s)
                 for _n, h, a, s in _lines())


def ask_words(header: str, shape: str | None = None) -> set[str]:
    """The ask-words of a header's concepts, as written, that fit its shape; empty when the flag is off."""
    if not on():
        return set()
    words = W.bag(header or "")
    return set().union(*(asks for heads, asks, s in _raw() if heads & words and _fits(s, shape)))


def shared_of(header: str) -> set[str]:
    """The shared ask stems a header's own concepts list: they choose no column, but where the column was bound by
    another word they aren't left over ("number" in "serial number"); empty when the flag is off."""
    if not on():
        return set()
    words, shared = W.bag(header or ""), _shared()
    return {st for _n, h, a, _s in _lines() if {W.stem(w) for w in h} & words for st in {W.stem(w) for w in a} & shared}
