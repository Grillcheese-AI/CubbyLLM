"""cubbyllm/worlds/firm/across.py -- a disagreement across a table and a document (order 0139 step 3; Cowork 16:19).

A disagreement is about one thing and one attribute, whichever kind of file holds each value. But a false "the files
disagree" is a wrong answer, so a document's "Label: value" fact counts as a second value of a bound table cell only
when all of these hold:
1. **the same thing:** the fact's label is the row's key, or one of the names the row's own key cell gives
   (``binder._own_names``), exactly, case and accents aside; never by stem or a shared word;
2. **the same kind of value:** an amount with an amount (a currency sign or a money header), and the units agree:
   "per hour", "per day", "per cent", or none (a fixed fee); the row's unit is its own "Unit" cell, else its value's;
3. **another value:** the two amounts differ as numbers ("$780" against 750); the same amount is no disagreement;
4. **both places read again** (``certify`` reads them).
The binder's thing and attribute decide which cell; this only finds the other files' values. Fitted on the spent
rounds (counted in 0139's Report).

Wired: STANDALONE (order 0139 step 3; called by ``certify`` behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

import re

from . import words as W

__wiring__ = "STANDALONE"

UNITS = ((r"per\s+hour|/\s*h\b|de l'heure|par heure|\bhourly\b|\bhoraire\b|\ban hour\b|\bune heure\b|\bl'heure\b",
          "hour"),
         (r"per\s+day|par jour|\bdaily\b|\bjournalier\b|\ba day\b|\bun jour\b", "day"),
         (r"per\s+cent|%|pour\s+cent|\bpercentage\b|\bpourcentage\b", "percent"))
UNIT_WORDS = {"hourly", "hour", "hours", "heure", "horaire", "daily", "day", "jour", "journalier", "percent",
              "percentage", "pourcentage", "cent"}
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
        if W.fold(c["header"]) in ("unit", "unite", "units"):
            return unit_of(c["value"])
    return unit_of(cell["value"] + " " + cell["header"])


def others(typed, row: dict, cell: dict) -> list[dict]:
    """The document facts that give the bound cell's thing and attribute another value (module doc), with places."""
    if cell["type"] != "amount":
        return []
    from .binder import _own_names
    names = _own_names(row)
    mine, unit = amount(cell["value"]), _row_unit(row, cell)
    out = []
    for f in typed.facts:
        if W.fold(f["label"]) not in names or not MONEY.search(f["value"]):
            continue
        if unit_of(f["value"]) != unit:
            continue
        theirs = amount(f["value"])
        if theirs is None or mine is None or theirs == mine:
            continue
        out.append({"value": f["value"], "type": "amount", "header": f["label"], "place": f["place"]})
    return out
