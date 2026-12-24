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

from . import concepts, words as W

__wiring__ = "STANDALONE"

TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def tokens(text: str) -> set[str]:
    """Whole tokens, case and accents aside; a code keeps its hyphen and its parts are tokens too."""
    out = set()
    for t in TOKEN.findall(W.fold(text or "")):
        out.add(t)
        out |= set(t.split("-"))
    return out


def candidates(typed, row: dict, cell: dict, question: str, want) -> list[tuple[dict, dict]] | None:
    """(row, cell) of every binding of the question, the bound one first; None when a twin table holding the key
    has no single column of the bound column's kind (``twins``: the reply refuses).

    In the bound row: a column fitting every word the bound column fits (a kind word aside when a kind is asked),
    never the key or the thing's own name. In each twin table holding the key: its one column of the bound column's
kind (``twins``). In each other file holding the key: the binder's own binding of the
    question on that file alone (a look-alike table, last year's list), with no facts to fall back on; when it binds
    nothing there, its columns of the bound column's concept (``CB_FIRM_CONCEPTS``)."""
    import copy
    from .binder import _kind_word, _own_names, bind, hits
    asked = W.ask(question)
    content = set(asked["content"]) | set(asked["types"])
    fit = {w for w in content if hits(w, cell) and not _kind_word(w, want)}
    from . import twins
    key = W.fold(row["key"])
    out = [(row, cell)]
    for c in row["cells"][1:]:
        if c is cell or "cell" not in c["place"] or (want and c["type"] not in want):
            continue
        if W.fold(c["value"]) == key or W.fold(c["value"]) in _own_names(row):
            continue
        if fit and (all(hits(w, c) for w in fit)        # it fits every word the bound column fits, or it is of the
                    or (twins.kind(typed, row, c) == twins.kind(typed, row, cell) and any(hits(w, c) for w in fit))):
            out.append((row, c))                         # bound column's kind and fits one of them, as in a twin
    got, seen, refuse = twins.in_twins(typed, row, cell)  # twin tables, by structure: their one column of the kind
    if refuse:
        return None
    out += [rc for rc in got if rc[1] is not cell]
    rest = [r for r in typed.rows if (r["file"], r.get("sheet")) not in seen]
    for file in dict.fromkeys(r["file"] for r in rest if r["file"] != row["file"] and W.fold(r["key"]) == key):
        view = copy.copy(typed)
        view.rows, view.facts = [r for r in rest if r["file"] == file], []
        b = bind(view, question)
        if b.get("bound") and not b.get("chain") and W.fold(b["row"]["key"]) == key and "cell" in b["cell"]["place"]:
            out.append((b["row"], b["cell"]))
        elif concepts.on() and (mine := set(concepts.of(cell["header"]))):
            for r in view.rows:                          # the same concept under the other language's header
                if W.fold(r["key"]) != key:
                    continue
                for c in r["cells"][1:]:
                    if ("cell" in c["place"] and not (want and c["type"] not in want) and W.fold(c["value"]) != key
                            and W.fold(c["value"]) not in _own_names(r) and mine & set(concepts.of(c["header"]))):
                        out.append((r, c))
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
    words = {w for w in words if w not in FRAMING and not _kind_word(w, want)}
    spans = len({(r["file"], r.get("sheet")) for r, _c in cands}) > 1   # across tables, a header never separates
    own = [own_tokens(r, c) - (tokens(c["header"]) if spans else set()) for r, c in cands]
    seps = [w for w in words if sum(w in o for o in own) == 1]
    keep = [rc for rc, o in zip(cands, own) if any(w in o for w in seps)]
    return keep if len(keep) == 1 else cands


def elsewhere(typed, question: str, left: list[tuple[dict, dict]], want) -> bool:
    """A question word only another file holding the key has in its path ("in the 2024 orders" while the binding is
    in this year's): the question points at a table no binding came from, so the reply refuses."""
    from .binder import FRAMING, _kind_word
    key = W.fold(left[0][0]["key"])
    files = {r["file"] for r, _c in left}
    asked = W.ask(question)
    words = {t for w in set(asked["content"]) | set(asked["types"]) for t in tokens(w)}
    words = {w for w in words if w not in FRAMING and not _kind_word(w, want)} - tokens(key)
    mine = set().union(*(own_tokens(r, c) for r, c in left))
    for f in {r["file"] for r in typed.rows if W.fold(r["key"]) == key} - files:
        theirs = tokens(f.replace("/", " ").replace("_", " ").replace(".", " "))
        if any(w in theirs and w not in mine for w in words):
            return True
    return False


def names_another(row: dict, cell: dict, question: str, want) -> bool:
    """The question names another column of the row by its whole header, and that column's kind isn't the kind
    asked, and no word of the question fits the bound column ("Quand était le Adresse courriel de K-627 ?" bound
    to a date by "quand" alone): the reply refuses (Cowork 19:52)."""
    from .binder import hits
    asked = W.ask(question)
    if not want or any(hits(w, cell) for w in set(asked["content"]) | set(asked["types"])):
        return False                                     # only a column bound by the kind alone ("quand")
    q = tokens(question)
    return any(c is not cell and c["header"] != cell["header"] and (h := tokens(c["header"])) and h <= q
               and c["type"] not in want for c in row["cells"][1:])   # the key names the thing, not an attribute
