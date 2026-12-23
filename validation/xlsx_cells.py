"""validation/xlsx_cells.py -- read an .xlsx sheet's rows with the standard library, each cell placed by its
reference (A1, AC7, ...), never by its order in the row: the sheets order 0134's step 1h reads skip empty cells, so
reading by order shifts the columns.

``rows(path, sheet)`` yields one dict per row after the header, keyed by the header's names; ``sheets(path)`` lists
the sheet names. Shared strings, inline strings and plain values are read; formulas give their cached value.
"""
from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator

__wiring__ = "STANDALONE"

_M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def column(ref: str) -> int:
    """The 0-based column of a cell reference: "A1" -> 0, "AC7" -> 28."""
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group():
        n = n * 26 + ord(ch) - 64
    return n - 1


def _shared(z: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in z.namelist():
        return []
    root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    return ["".join(t.text or "" for t in si.iter(_M + "t")) for si in root.findall(_M + "si")]


def _targets(z: zipfile.ZipFile) -> dict[str, str]:
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for sh in wb.find(_M + "sheets"):
        t = rels[sh.get(_RID)].lstrip("/")
        out[sh.get("name")] = t if t.startswith("xl/") else "xl/" + t
    return out


def sheets(path) -> list[str]:
    with zipfile.ZipFile(path) as z:
        return list(_targets(z))


def _value(c, shared: list[str]) -> str:
    kind = c.get("t")
    if kind == "inlineStr":
        return "".join(t.text or "" for t in c.iter(_M + "t"))
    v = c.find(_M + "v")
    if v is None or v.text is None:
        return ""
    return shared[int(v.text)] if kind == "s" else v.text


def rows(path, sheet: str) -> Iterator[dict[str, str]]:
    """Each row after the first, as {header name: cell text}; a cell absent from the file is ""."""
    with zipfile.ZipFile(path) as z:
        shared = _shared(z)
        root = ET.fromstring(z.read(_targets(z)[sheet]))
    head: dict[int, str] | None = None
    for r in root.find(_M + "sheetData").findall(_M + "row"):
        cells = {column(c.get("r")): _value(c, shared) for c in r.findall(_M + "c")}
        if head is None:
            head = {i: name.strip() for i, name in cells.items() if name.strip()}
            continue
        if any(v.strip() for v in cells.values()):
            yield {name: cells.get(i, "") for i, name in head.items()}


def grid(path, sheet: str) -> dict[tuple[int, int], str]:
    """Every non-empty cell as {(row, column): text}, both 0-based, for sheets laid out in side-by-side blocks."""
    with zipfile.ZipFile(path) as z:
        shared = _shared(z)
        root = ET.fromstring(z.read(_targets(z)[sheet]))
    out = {}
    for r in root.find(_M + "sheetData").findall(_M + "row"):
        k = int(r.get("r")) - 1
        for c in r.findall(_M + "c"):
            v = _value(c, shared)
            if v.strip():
                out[(k, column(c.get("r")))] = v
    return out
