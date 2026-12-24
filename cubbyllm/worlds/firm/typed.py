"""cubbyllm/worlds/firm/typed.py -- the firm's files typed when read (order 0139, step 3; ``CB_FIRM_TYPED=1``).

Built from the nightly run's index (its ``cells`` and ``facts`` tables), never from a round's questions:
- **Rows:** each table row keyed by its first cell, its name-like cells its aliases (a project's title for its id, a
  client's name for its number), each cell with its header, value, type and place (file, sheet, cell).
- **Facts:** each "Label: value" line, a fact of its document, typed the same way, its place the file and page.
- **Types,** from the files themselves: ``id`` by its pattern, ``date`` and ``amount`` by their form, ``person`` and
  ``org`` from the firm's own staff, contact, client and supplier tables, ``status`` by its header, else ``number`` or
  ``text``.
- **Disagreements:** ``values(key, header)`` gives every value the files hold for one key and header, each with its
  place; two distinct values are a disagreement, never a pick.
Nothing here answers a question; the binder reads one into a key and a header, and the VM certifies the fact.

Wired: STANDALONE (order 0139 step 3; the binder and the loop's certification come next).
"""
from __future__ import annotations

import os
import posixpath
import re

from . import concepts, lexicon_mount
from . import words as W

__wiring__ = "STANDALONE"

FLAG = "CB_FIRM_TYPED"
ID = re.compile(r"^[A-Z]{1,4}-\d[\dA-Z-]*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$|^\d{1,2}(?:er)? [a-zéû]+ \d{4}$|^[a-z]+ \d{1,2},? \d{4}$", re.I)
AMOUNT = re.compile(r"^[$€]?\s?-?\d[\d,. ]*(?:\s?(?:\$|€|cad|%))?$", re.I)
MONEY_HEAD = re.compile(r"rate|fee|amount|price|cost|total|cad|\$|montant|tarif|taux|honoraire", re.I)
PERSON_HEAD = re.compile(r"\b(?:name|nom|contact|lead|manager|chef|gestionnaire|owner|responsable|chair)\b", re.I)


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


def _people_orgs(idx) -> tuple[set[str], set[str]]:
    """People and organisations as the firm's own tables name them: names in the staff directory and in contact,
    lead or manager columns are people; the first name-like column of client and supplier tables are organisations."""
    people, orgs = set(), set()
    sql = ("SELECT f.path, c.header, c.value, c.ref FROM cells c JOIN files f ON f.id = c.file "
           "WHERE f.retired IS NULL AND f.skip IS NULL")
    for path, header, value, ref in idx.db.execute(sql):
        if not value or ID.match(value.strip()) or DATE.match(value.strip()) or AMOUNT.match(value.strip()):
            continue
        p, h = path.lower(), W.fold(header or "")
        if PERSON_HEAD.search(h) and ("staff" in p or "contact" in h or "lead" in h or "manager" in h
                                      or "gestionnaire" in h or "chef" in h or "owner" in h):
            people.add(W.fold(value))
        elif ("client" in p or "supplier" in p or "fournisseur" in p) and ("name" in h or "nom" in h or "client" in h
                                                                            or "supplier" in h):
            orgs.add(W.fold(value))
    return people, orgs - people


CODE = re.compile(r"(?<![\w-])[A-Z]{1,4}-\d[\dA-Z]*(?![\w-])")
YEAR = re.compile(r"^(?:19|20)\d{2}$")


def _aliases(value: str) -> set[str]:
    """A name, the codes inside it ("L-1" in "Digital level L-1") and the name without them ("digital level")."""
    out = {W.fold(value)}
    codes = CODE.findall(value)
    out |= {W.fold(c) for c in codes}
    rest = W.fold(CODE.sub(" ", value)).strip(" -,")
    if codes and len(rest) >= 3:
        out.add(" ".join(rest.split()))
    return out


def type_of(header: str, value: str, people: set[str], orgs: set[str]) -> str:
    v, h = (value or "").strip(), W.fold(header or "")
    if DATE.match(v) or (YEAR.match(v) and not MONEY_HEAD.search(h)):
        return "date"
    if ID.match(v):
        return "id"
    if W.fold(v) in people:
        return "person"
    if W.fold(v) in orgs:
        return "org"
    if "status" in h or "statut" in h or "etat" in h:
        return "status"
    if AMOUNT.match(v):
        return "amount" if MONEY_HEAD.search(h) else "number"
    return "text"


class TypedFirm:
    """The typed rows and facts of a firm index (module doc)."""

    def __init__(self, idx) -> None:
        people, orgs = _people_orgs(idx)
        seen: dict[str, set[str]] = {}
        self.widened = {"headers": 0, "words": 0}        # the lexicon's additions, counted apart (lexicon_mount)

        def asks(h: str | None, shape: str | None = None) -> set[str]:   # a header's concept ask-words that fit its
            h = h or ""                                  # column's shape (0149), and the lexicon's widening
            if (h, shape) not in seen:
                more = lexicon_mount.widen(h, concepts.ask_words(h, shape))
                if more:
                    self.widened["headers"] += 1
                    self.widened["words"] += len(more)
                seen[(h, shape)] = concepts.asks_for(h, shape) | more
            return seen[(h, shape)]
        columns: dict[tuple, list[dict]] = {}
        self.rows: list[dict] = []
        self.facts: list[dict] = []
        sql = ("SELECT f.path, c.sheet, c.row, c.ref, c.header, c.value FROM cells c JOIN files f ON f.id = c.file "
               "WHERE f.retired IS NULL AND f.skip IS NULL ORDER BY f.path, c.sheet, c.row, c.id")
        current, key = None, None
        for path, sheet, row, ref, header, value in idx.db.execute(sql):
            if (path, sheet, row) != current:
                current = (path, sheet, row)
                key = {"file": path, "sheet": sheet, "row": row, "key": (value or "").strip(), "aliases": set(),
                       "cells": []}
                self.rows.append(key)
            if not value:
                continue
            t = type_of(header, value, people, orgs)
            key["cells"].append({"header": header or "", "value": value, "type": t,
                                 "place": {"file": path, "cell": f"{sheet}!{ref}" if sheet else ref}})
            columns.setdefault((path, sheet, header or ""), []).append(key["cells"][-1])
            if t in ("text", "org", "person", "id") and len(value.strip()) >= 3:
                key["aliases"] |= _aliases(value.strip())
        for (_p, _s, header), cells in columns.items():   # a column's shape from all its values, then its asks
            shape = concepts.shape_of([c["value"] for c in cells], [c["type"] for c in cells]) if concepts.on() else None
            for c in cells:
                c["asks"] = asks(header, shape)
        for f in idx.facts():
            value = (f["value"] or "").strip()
            self.facts.append({"file": f["path"], "label": f["subject"] or "", "value": value,
                               "type": (ft := type_of(f["subject"] or "", value, people, orgs)),
                               "asks": asks(f["subject"], concepts.shape_of([value], [ft]) if concepts.on() else None),
                               "doc": W.bag(posixpath.splitext(f["path"])[0].replace("/", " ").replace("_", " ")),
                               "place": {"file": f["path"], "page": f["page"], "unit": f["unit"]}})
        self.people, self.orgs = people, orgs

    def row_of(self, key: str) -> list[dict]:
        """The rows whose own key is ``key`` (case and accents aside)."""
        k = W.fold(key or "")
        return [r for r in self.rows if W.fold(r["key"]) == k]

    def values(self, key: str, header: str) -> list[dict]:
        """Every value the files hold for one key and header (or label), each with its place, in file order."""
        h = W.fold(header or "")
        out = [c for r in self.row_of(key) for c in r["cells"] if W.fold(c["header"]) == h]
        return out

    def disagree(self, key: str, header: str) -> bool:
        return len({W.fold(c["value"]) for c in self.values(key, header)}) > 1
