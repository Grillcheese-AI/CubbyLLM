"""validation/mitchell_tables.py -- order 0134, step 1i: read Mitchell's tables (International Historical Statistics:
Europe 1750-1988) from the PDF's own text layer, by position. No model reads a page.

    python validation/mitchell_tables.py <pdf> <out.jsonl> [--tables A6,C2,H1,C10]

The scan's OCR text carries each word's position. A page is read as a grid:

- **Year rows:** a 4-digit year from 1700 to 1999 in a column of at least ``MIN_YEARS`` years, anywhere on the page
  (a table split in halves has one mid-page). A span such as "1850-59" and a year inside a footnote are not taken.
- **Columns:** the x positions of the numbers, clustered (``COL_TOL``). A column's header is the text above the
  first year row that lies within its x range: country names and the sub-heads (D, M, wheat...).
- **A cell:** a number is assigned to the nearest year row within ``ROW_TOL`` and to its column. Two numbers in one
  cell are a conflict, and both are dropped. A number with no row is dropped and counted.
- **Out:** one JSON line per cell (table, page, the column's header words, year, value, raw text). It goes to the data
  root only, never the repo; Mitchell is internal (Cowork, 2026-12-23). The repo gets counts only.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys

__wiring__ = "STANDALONE"

# Book page ranges of each table (from the contents); the PDF's index is the book page + OFFSET.
TABLES = {"A6": (90, 115), "B3": (167, 178), "C2": (255, 311), "C10": (390, 398), "H1": (839, 845)}
OFFSET = 18
ROW_TOL = 6.0
COL_TOL = 14.0
MIN_YEARS = 5
YEAR = re.compile(r"^1[789]\d\d$")
NUM = re.compile(r"^[\d.,]+$")


def items(page) -> list[tuple[float, float, str]]:
    """(x, y, text) for each word of the page's text layer."""
    out = []

    def v(text, cm, tm, fd, fs):
        for i, w in enumerate(text.split()):
            out.append((tm[4] * cm[0] + cm[4] + 4.0 * i, tm[5] * cm[3] + cm[5], w))
    page.extract_text(visitor_text=v)
    return out


def value(text: str) -> float | None:
    """A plain number, with thousands commas allowed; a footnote mark or stray punctuation gives None."""
    if not re.fullmatch(r"(\d{1,3}(,\d{3})+|\d+)(\.\d+)?", text):
        return None
    return float(text.replace(",", ""))


def grid(words: list[tuple[float, float, str]], width: float = 600.0) -> tuple[list[dict], collections.Counter]:
    """The cells of one page, with counts of what was kept and dropped.

    Year columns are found anywhere on the page (a table split in two halves has one mid-page): at least
    ``MIN_YEARS`` years at one x. A number belongs to the nearest year column on its left. A year printed inside a
    line of text (a footnote) is not in a column, so its line gives no row. ``width`` is kept for the callers.
    """
    n = collections.Counter()
    ytok = sorted(((x, y, int(t)) for x, y, t in words if YEAR.match(t)), key=lambda w: w[0])
    groups = []
    for w in ytok:
        if groups and w[0] - groups[-1][-1][0] <= COL_TOL:
            groups[-1].append(w)
        else:
            groups.append([w])
    ycols = []
    for g in groups:
        if len(g) < MIN_YEARS:
            continue
        rows = {}
        for x, y, yr in g:
            if any(abs(y - y2) < ROW_TOL / 2 and yr2 != yr for y2, yr2 in rows.items()):
                n["row_clash"] += 1
                continue
            rows[y] = yr
        ycols.append((sum(w[0] for w in g) / len(g), rows))
    if not ycols:
        return [], n
    used = {(x, y) for x0, rows in ycols for x, y, _ in ytok if abs(x - x0) <= COL_TOL and y in rows}
    top = max(max(rows) for _, rows in ycols)
    nums = [(x, y, t) for x, y, t in words if NUM.match(t) and (x, y) not in used and y <= top + ROW_TOL]
    xs = sorted(x for x, _, _ in nums)
    cols = []
    for x in xs:
        if cols and x - cols[-1][-1] <= COL_TOL:
            cols[-1].append(x)
        else:
            cols.append([x])
    spans = [(min(c) - COL_TOL / 2, max(c) + COL_TOL / 2) for c in cols]
    head = [[t for x, y, t in words if y > top + ROW_TOL / 2 and lo - 20 <= x <= hi + 20 and not YEAR.match(t)]
            for lo, hi in spans]
    cells = collections.defaultdict(list)
    for x, y, t in nums:
        left = [yc for yc in ycols if yc[0] < x]
        if not left:
            n["no_row"] += 1
            continue
        rows = max(left, key=lambda yc: yc[0])[1]
        ry = min(rows, key=lambda r: abs(r - y))
        if abs(ry - y) > ROW_TOL:
            n["no_row"] += 1
            continue
        ci = next(i for i, (lo, hi) in enumerate(spans) if lo <= x <= hi)
        cells[(ci, rows[ry])].append((t, x, ry))
    dec = collections.defaultdict(list)
    for (ci, _), ts in cells.items():
        if len(ts) == 1:
            dec[ci].append("." in ts[0][0])
    out = []
    for (ci, yr), ts in cells.items():
        if len(ts) > 1:
            n["conflict"] += len(ts)
            continue
        raw, x, ry = ts[0]
        v = value(raw)
        if v is None:
            n["not_a_number"] += 1
            continue
        if "." not in raw and len(dec[ci]) >= 5 and sum(dec[ci]) >= 0.8 * len(dec[ci]):
            n["decimal_lost"] += 1   # a column of decimals, and this one has none: "9.7" read as "97"
            continue
        out.append({"col": ci, "head": head[ci], "year": yr, "value": v, "raw": raw, "x": x, "y": ry})
        n["kept"] += 1
    return out, n


def main() -> None:
    import pypdf
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--tables", default=",".join(TABLES))
    a = ap.parse_args()
    r = pypdf.PdfReader(a.pdf)
    total = collections.Counter()
    with open(a.out, "w", encoding="utf-8") as f:
        for tab in a.tables.split(","):
            lo, hi = TABLES[tab]
            for bp in range(lo, hi + 1):
                pg = r.pages[bp + OFFSET]
                cells, n = grid(items(pg), float(pg.mediabox.width))
                total.update({f"{tab}_{k}": v for k, v in n.items()})
                for c in cells:
                    f.write(json.dumps({"table": tab, "page": bp, **c}, ensure_ascii=False) + "\n")
    print(json.dumps(dict(sorted(total.items()))), file=sys.stderr)


if __name__ == "__main__":
    main()
