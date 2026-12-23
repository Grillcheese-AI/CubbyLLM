"""validation/mitchell_tables.py -- order 0134, step 1i: read Mitchell's tables (International Historical Statistics:
Europe 1750-1988) from the PDF's own text layer, by position. No model reads a page.

    python validation/mitchell_tables.py <pdf> <out.jsonl> [--tables A6,C2,H1,C10]

The scan's OCR text carries each word's position. A page is read as a grid:

- **Year rows:** a 4-digit year from 1700 to 1999 at the left or right edge of the page. Several rows on one line
  (a span such as "1850-59") are not taken.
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
TABLES = {"A6": (90, 115), "C2": (255, 311), "C10": (390, 398), "H1": (839, 845)}
OFFSET = 18
ROW_TOL = 6.0
COL_TOL = 14.0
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
    t = text.replace(",", "")
    if t.count(".") > 1 or not re.fullmatch(r"\d+(\.\d+)?", t):
        return None
    return float(t)


def grid(words: list[tuple[float, float, str]], width: float = 600.0) -> tuple[list[dict], collections.Counter]:
    """The cells of one page, with counts of what was kept and dropped."""
    n = collections.Counter()
    years = [(x, y, int(t)) for x, y, t in words if YEAR.match(t) and (x < 80 or x > width - 80)]
    rows = {}
    for x, y, yr in years:
        if any(abs(y - y2) < ROW_TOL / 2 and yr2 != yr for y2, yr2 in rows.items()):
            n["row_clash"] += 1
            continue
        rows[y] = yr
    if not rows:
        return [], n
    top = max(rows)
    nums = [(x, y, t) for x, y, t in words if NUM.match(t) and not (YEAR.match(t) and (x < 80 or x > width - 80))
            and y <= top + ROW_TOL]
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
        ry = min(rows, key=lambda r: abs(r - y))
        if abs(ry - y) > ROW_TOL:
            n["no_row"] += 1
            continue
        ci = next(i for i, (lo, hi) in enumerate(spans) if lo <= x <= hi)
        cells[(ci, rows[ry])].append(t)
    out = []
    for (ci, yr), ts in cells.items():
        if len(ts) > 1:
            n["conflict"] += len(ts)
            continue
        v = value(ts[0])
        if v is None:
            n["not_a_number"] += 1
            continue
        out.append({"col": ci, "head": head[ci], "year": yr, "value": v, "raw": ts[0]})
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
