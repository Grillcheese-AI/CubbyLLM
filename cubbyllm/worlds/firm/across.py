"""cubbyllm/worlds/firm/across.py -- a disagreement across a table and a document (order 0139 step 3; Cowork 16:19).

A disagreement is about one thing and one attribute, whichever kind of file holds each value. But a false "the files
disagree" is a wrong answer, so a document's "Label: value" fact gives a bound table cell's thing a second value only
when all four hold (one rule, Cowork 2026-12-23 17:52):
1. **the same thing:** the fact's label, its basis removed (the words and brackets that read as a unit), is the row's
   key or one of the names its own key cell gives (``binder._own_names``), whole, case and accents aside;
2. **both of one kind:** money (a currency sign or a money header), or a percentage;
3. **the same basis, read as one unit** (``UNITS``): hour, day, week, month, year, percent, or none (a fixed charge);
   the row's basis is its own Unit, Basis, Frequency or Per cell, else its value's and header's. A different basis
   is a different fact, never a disagreement;
4. **another value:** the amounts differ as numbers ("$780" against 750); both places are read again (``certify``).
The binder's thing and attribute decide which cell; this only finds the other files' values.

Wired: STANDALONE (order 0139 step 3; called by ``certify`` behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

import re

from . import words as W

__wiring__ = "STANDALONE"

UNITS = ((r"per\s+hour|/\s*h\b|de l'heure|par heure|\bhourly\b|\bhoraire\b|\ban hour\b|\bune heure\b|\bl'heure\b",
          "hour"),
         (r"per\s+day|par jour|\bdaily\b|\bjournalier\b|\ba day\b|\bun jour\b|/\s*(?:day|jour)\b", "day"),
         (r"per\s+week|par semaine|\bweekly\b|\bhebdomadaire\b|\ba week\b|/\s*(?:wk|week|sem)\b", "week"),
         (r"per\s+month|par mois|\bmonthly\b|\bmensuel(?:le)?\b|\ba month\b|/\s*(?:mo|month|mois)\b", "month"),
         (r"per\s+(?:year|annum)|par an(?:nee)?\b|\byearly\b|\bannual(?:ly)?\b|\bannuel(?:le)?\b|\ba year\b"
          r"|/\s*(?:yr|year|an)\b", "year"),
         (r"per\s+cent|%|pour\s+cent|\bpercentage\b|\bpourcentage\b", "percent"))
UNIT_WORDS = {"hourly", "hour", "hours", "heure", "horaire", "daily", "day", "jour", "journalier", "percent",
              "percentage", "pourcentage", "cent", "week", "weekly", "semaine", "hebdomadaire", "month", "monthly",
              "mois", "mensuel", "mensuelle", "year", "yearly", "annual", "annually", "annuel", "annuelle", "annum"}
BASIS_HEADS = {"unit", "unite", "units", "basis", "base", "frequency", "frequence", "per", "par"}
MONEY = re.compile(r"[$€]|\bcad\b", re.I)


def unit_of(text: str) -> str:
    t = W.fold(text or "")
    for rx, name in UNITS:
        if re.search(rx, t):
            return name
    return "fixed"


def amount(text: str) -> float | None:
    m = re.search(r"-?\d[\d,  ]*(?:\.\d+)?", text or "")
    if not m:
        return None
    try:
        return float(re.sub(r"[,  ]", "", m.group(0)))
    except ValueError:
        return None


def _row_unit(row: dict, cell: dict) -> str:
    for c in row["cells"]:
        if W.fold(c["header"]).strip() in BASIS_HEADS:
            return unit_of(c["value"])
    return unit_of(cell["value"] + " " + cell["header"])


_BRACKETS = re.compile(r"\([^)]*\)|\[[^]]*\]")


def _without_basis(label: str) -> str:
    """A fact's label with its basis removed: brackets, and the words that read as a unit ("Late fee (monthly)")."""
    t = W.fold(_BRACKETS.sub(" ", label or ""))
    for rx, _name in UNITS:
        t = re.sub(rx, " ", t)
    t = " ".join(w for w in re.split(r"[\s,;:/-]+", t) if w and w not in UNIT_WORDS and w not in ("per", "par", "a"))
    return t.strip()


def _kind(value: str, header: str = "") -> str | None:
    if "%" in (value or "") or unit_of(value) == "percent":
        return "percent"
    return "money" if MONEY.search(value or "") or MONEY.search(header or "") else None


def others(typed, row: dict, cell: dict) -> list[dict]:
    """The document facts that give the bound cell's thing and attribute another value (module doc), with places."""
    if cell["type"] not in ("amount", "number"):
        return []
    mine_kind = _kind(cell["value"], cell["header"]) or ("money" if cell["type"] == "amount" else None)
    if mine_kind is None:
        return []
    from .binder import _own_names
    names = _own_names(row)
    mine, unit = amount(cell["value"]), _row_unit(row, cell)
    out = []
    for f in typed.facts:
        if W.fold(f["label"]) not in names and _without_basis(f["label"]) not in names:
            continue
        if _kind(f["value"]) != mine_kind:
            continue
        if unit_of(f["value"] + " " + f["label"]) != unit:
            continue
        theirs = amount(f["value"])
        if theirs is None or mine is None or theirs == mine:
            continue
        out.append({"value": f["value"], "type": "amount", "header": f["label"], "place": f["place"]})
    return out
