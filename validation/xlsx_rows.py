"""validation/xlsx_rows.py -- the rows of an .xlsx sheet with the standard library only (zip + XML), for EM-DAT's
export (order 0134, step 1m). No package is installed for it. Each row is a dict by the header row; cells are
strings, or None when empty. Dates stored as numbers stay numbers (as strings): EM-DAT's own year, month and day
columns are what 1m reads.

Wired: STANDALONE (``history_1m_shocks.py``).
"""
from __future__ import annotations

import re
import zipfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator

__wiring__ = "STANDALONE"

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _col(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def rows(path: str, sheet: int = 1) -> Iterator[dict]:
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", _NS):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % _NS["m"])))
        root = ET.fromstring(z.read(f"xl/worksheets/sheet{sheet}.xml"))
        head = None
        for r in root.iter("{%s}row" % _NS["m"]):
            vals: dict[int, str | None] = {}
            for c in r.findall("m:c", _NS):
                v = c.find("m:v", _NS)
                t = c.get("t")
                if t == "inlineStr":
                    s = "".join(x.text or "" for x in c.iter("{%s}t" % _NS["m"]))
                elif v is None:
                    s = None
                else:
                    s = shared[int(v.text)] if t == "s" else v.text
                vals[_col(c.get("r"))] = s
            if head is None:
                head = [vals.get(i) for i in range(max(vals) + 1)] if vals else []
                continue
            yield {h: vals.get(i) for i, h in enumerate(head) if h}
