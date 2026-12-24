"""cubbyllm/worlds/firm/twins.py -- twin tables, recognised by structure (order 0149, fix 1; Cowork 19:34).

Two tables are twins when they share a key column (the twin's first column holds the bound key, of the same kind)
and either their names look alike (the tokens of the file name, folder and extension aside, and of the sheet are
the same once years, quarters, other numbers and a closed list of copy and version words are set aside) or they
have the same signature (the same multiset of column kinds). A column's kind is the kind most of its cells are
typed, with text made email or phone when all its values have that shape. In a twin holding the key, the
candidate is its one column of the bound column's kind; with none or several of that kind, the reply refuses.
Tables that aren't twins are left alone. No word list of headers: the only list is the copy and version words.

Wired: STANDALONE (called by ``several``, behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

import collections
import re

from . import concepts, words as W

__wiring__ = "STANDALONE"

COPY_WORDS = {"copy", "copie", "old", "ancien", "new", "nouveau", "v", "version", "final", "draft", "brouillon",
              "backup", "bak", "archive"}
_SET_ASIDE = re.compile(r"^(?:\d+|[tq][1-4]|v\d+)$")   # a number, a quarter, a version (v2)


def name_tokens(file: str, sheet: str | None) -> frozenset[str]:
    """The tokens of a table's name: the file name (folder and extension aside) and the sheet, less years,
    quarters, numbers and copy or version words."""
    stem = file.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
    words = re.findall(r"[a-z0-9]+", W.fold(f"{stem} {sheet or ''}"))
    return frozenset(w for w in words if not _SET_ASIDE.match(w) and w not in COPY_WORDS)


def _tables(typed) -> dict:
    """{(file, sheet): {"rows": [...], "kinds": {header: kind}}}, built once per typed firm."""
    got = getattr(typed, "_twin_tables", None)
    if got is not None:
        return got
    cols: dict = collections.defaultdict(lambda: collections.defaultdict(list))
    rows: dict = collections.defaultdict(list)
    for r in typed.rows:
        rows[(r["file"], r.get("sheet"))].append(r)
        for c in r["cells"]:
            cols[(r["file"], r.get("sheet"))][c["header"]].append(c)
    got = {}
    for t, by_head in cols.items():
        kinds = {}
        for head, cells in by_head.items():
            kind = collections.Counter(c["type"] for c in cells).most_common(1)[0][0]
            if kind == "text":
                shape = concepts.shape_of([c["value"] for c in cells])
                kind = shape if shape in ("email", "phone") else kind
            kinds[head] = kind
        got[t] = {"rows": rows[t], "kinds": kinds}
    typed._twin_tables = got
    return got


def kind(typed, row: dict, cell: dict) -> str:
    return _tables(typed)[(row["file"], row.get("sheet"))]["kinds"].get(cell["header"], cell["type"])


def are_twins(typed, a: tuple, b: tuple) -> bool:
    """Same key column kind, and look-alike names or the same signature."""
    ta, tb = _tables(typed)[a], _tables(typed)[b]
    ka = next(iter(ta["kinds"].values()), None)
    kb = next(iter(tb["kinds"].values()), None)
    if ka != kb:
        return False
    na, nb = name_tokens(*a), name_tokens(*b)          # the same, or one the other's plus exactly one (B, fitted)
    if na == nb or (na and nb and (na <= nb or nb <= na) and len(na ^ nb) == 1):
        return True
    ca, cb = collections.Counter(ta["kinds"].values()), collections.Counter(tb["kinds"].values())
    return sum(((ca - cb) + (cb - ca)).values()) <= 1   # kinds differing by at most one column (B, fitted)


def in_twins(typed, row: dict, cell: dict) -> tuple[list[tuple[dict, dict]], list[tuple], bool]:
    """(candidates from twins holding the key, the twin tables seen, refuse): refuse when a twin holding the key
    has no single column of the bound column's kind."""
    key = W.fold(row["key"])
    mine = (row["file"], row.get("sheet"))
    want = kind(typed, row, cell)
    out, seen = [], []
    for t, tab in _tables(typed).items():
        if t == mine or not any(W.fold(r["key"]) == key for r in tab["rows"]) or not are_twins(typed, mine, t):
            continue
        seen.append(t)
        heads = [h for i, (h, k) in enumerate(tab["kinds"].items()) if i and k == want]
        if len(heads) != 1:
            return [], seen, True
        for r in tab["rows"]:
            if W.fold(r["key"]) == key:
                out += [(r, c) for c in r["cells"][1:] if c["header"] == heads[0] and "cell" in c["place"]]
    return out, seen, False
