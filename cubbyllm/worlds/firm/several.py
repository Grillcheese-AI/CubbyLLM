"""cubbyllm/worlds/firm/several.py -- several fit, never one (order 0149, fix 1; on the VM's side).

After a table cell certifies for a question, every other binding of the same question is enumerated: another row of
the thing (the same key, in any file: a look-alike table, last year's list) and another column the question
fits as well: every word that fits the bound column fits it too (or the same header), never the row's key or its own
name. Each candidate is certified as the first was: the VM's hop, the kind asked, no
echo, its place read again. Then, as registered in 0149 before any build or read (Code A 18:54, Cowork 18:56):

- **What separates:** a content word of the question, a whole token (numbers and codes too), case and accents
  aside, held by exactly one candidate in one of four places of its own: its file's path, its sheet's name, its
  header, or the other cells of its row. Not a framing word, not a kind word, not a word every candidate holds.
  Nothing else separates: not order, not the glossary, the concepts or the lexicon, not another language's wording.
- **When the candidates left hold one value,** it is said once with every place. **When they differ,** each value
  is shown with its place (``several``), never one.

Joins and document facts are not enumerated here (a join's hops are each certified; a document's other value is
``across``'s). Wired: STANDALONE (called by ``certify``, behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

import re

from . import words as W

__wiring__ = "STANDALONE"

TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def tokens(text: str) -> set[str]:
    """Whole tokens, case and accents aside; a code keeps its hyphen and its parts are tokens too."""
    out = set()
    for t in TOKEN.findall(W.fold(text or "")):
        out.add(t)
        out |= set(t.split("-"))
    return out


def candidates(typed, row: dict, cell: dict, question: str, want) -> list[tuple[dict, dict]]:
    """(row, cell) of every binding the question fits as well as the bound one, the bound one first."""
    from .binder import _kind_word, _own_names, hits
    asked = W.ask(question)
    content = set(asked["content"]) | set(asked["types"])
    fit = {w for w in content if hits(w, cell) and not _kind_word(w, set())}   # a kind word says what, not which
    head = W.fold(cell["header"])
    key = W.fold(row["key"])
    out = [(row, cell)]
    for r in typed.rows:
        if W.fold(r["key"]) != key:
            continue
        for c in r["cells"][1:]:
            if c is cell or "cell" not in c["place"] or (want and c["type"] not in want):
                continue
            if W.fold(c["value"]) == W.fold(r["key"]) or W.fold(c["value"]) in _own_names(r):
                continue                                 # never the key or the thing's own name as the attribute
            if W.fold(c["header"]) == head or (fit and all(hits(w, c) for w in fit)):
                out.append((r, c))                       # it fits every word the bound column fits
    return out


def own_tokens(r: dict, c: dict) -> set[str]:
    """The four places of a candidate's own: its path, its sheet, its header, the other cells of its row."""
    sheet = c["place"]["cell"].split("!", 1)[0] if "!" in c["place"]["cell"] else ""
    out = tokens(r["file"].replace("/", " ").replace("_", " ").replace(".", " ")) | tokens(sheet) | tokens(c["header"])
    for o in r["cells"]:
        if o is not c:
            out |= tokens(o["value"])
    return out


def separate(question: str, cands: list[tuple[dict, dict]], want) -> list[tuple[dict, dict]]:
    """The candidates a separating word keeps (all of them when none separates)."""
    from .binder import FRAMING, _kind_word
    asked = W.ask(question)
    words = {t for w in set(asked["content"]) | set(asked["types"]) for t in tokens(w)}
    words = {w for w in words if w not in FRAMING and not _kind_word(w, set())}
    own = [own_tokens(r, c) for r, c in cands]
    seps = [w for w in words if sum(w in o for o in own) == 1]
    keep = [rc for rc, o in zip(cands, own) if any(w in o for w in seps)]
    return keep if len(keep) == 1 else cands
