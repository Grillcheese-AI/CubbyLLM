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

from . import words as W

__wiring__ = "STANDALONE"

FLAG = "CB_FIRM_CONCEPTS"


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


@functools.lru_cache(maxsize=1)
def table() -> tuple[tuple[str, frozenset[str], frozenset[str]], ...]:
    """(concept, header stems, ask stems) for every line of ``column_concepts.txt``."""
    out = []
    text = pathlib.Path(__file__).with_name("column_concepts.txt").read_text(encoding="utf-8")
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        name, rest = line.split(":", 1)
        heads, asks = rest.split("|", 1)
        out.append((name.strip(), frozenset(W.stem(w) for w in heads.split()), frozenset(W.stem(w) for w in asks.split())))
    return tuple(out)


def of(header: str) -> list[str]:
    """The concepts a header's words name."""
    words = W.bag(header or "")
    return [name for name, heads, _a in table() if heads & words]


def asks_for(header: str) -> set[str]:
    """The ask-words (stems) of a header's concepts; empty when the flag is off."""
    if not on():
        return set()
    words = W.bag(header or "")
    return set().union(*(asks for _n, heads, asks in table() if heads & words))


@functools.lru_cache(maxsize=1)
def _raw() -> tuple[tuple[frozenset[str], frozenset[str]], ...]:
    """(header stems, ask words as written) per concept, for the lexicon to widen (``lexicon_mount``)."""
    out = []
    text = pathlib.Path(__file__).with_name("column_concepts.txt").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.strip() and not line.startswith("#"):
            heads, asks = line.split(":", 1)[1].split("|", 1)
            out.append((frozenset(W.stem(w) for w in heads.split()), frozenset(asks.split())))
    return tuple(out)


def ask_words(header: str) -> set[str]:
    """The ask-words of a header's concepts, as written; empty when the flag is off."""
    if not on():
        return set()
    words = W.bag(header or "")
    return set().union(*(asks for heads, asks in _raw() if heads & words))
