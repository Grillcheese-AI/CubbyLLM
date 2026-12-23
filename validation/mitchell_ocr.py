"""validation/mitchell_ocr.py -- order 0134, step 1i: Mitchell's tables read twice, kept only where both agree.

    python validation/mitchell_ocr.py <pdf> <out dir> --pdftoppm <exe> --tesseract <exe> [--tables A6,C2,H1,C10]

1. **The PDF's own OCR text layer,** read by position (``mitchell_tables.grid``).
2. **A second reading:** each page is rendered at 300 dpi (Poppler's ``pdftoppm``) and read by Tesseract (``--psm 6``,
   TSV word boxes). Its boxes are put in points, y upward, as the text layer's, and read by the same ``grid``.
3. **Each Tesseract cell is kept with ``agree``: true if both readings give the same value** for the same page and year, and their column
   centres lie within ``AGREE_X`` points. A footnote mark read into a number ("40.7,," or "40.716") makes the
   readings disagree. Which cells 1i uses (agreeing only, or all) waits on the hand-checked error rates.
4. **Pages** are found by their own table code and printed number (the PDF's offset varies), not a fixed offset.
5. **Heads** come from the second reading: a column's country is the nearest country name above it on the header
   line, and its sub-head is the nearest short head word just above the first row.

Output: ``cells.jsonl`` in the out dir (table, book page, year, country, sub-head, value). It stays on the data
root; Mitchell is internal (Cowork, 2026-12-23). The repo gets counts only. CPU: at most six Tesseract runs at once.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import csv
import json
import os
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import mitchell_tables as T  # noqa: E402

__wiring__ = "STANDALONE"

DPI = 300
AGREE_X = 12.0
COUNTRIES = {"Austria", "Belgium", "Bulgaria", "Czechoslovakia", "Denmark", "Finland", "France", "Germany", "Greece",
             "Hungary", "Ireland", "Italy", "Netherlands", "Norway", "Poland", "Portugal", "Romania", "Russia",
             "Serbia", "Spain", "Sweden", "Switzerland", "Yugoslavia", "UK", "Britain", "Scotland", "England",
             "Albania", "Luxembourg", "Montenegro", "Iceland", "Turkey", "Bohemia", "Croatia", "Slovenia",
             "Austria-Hungary", "USSR", "Wales"}


def tess_words(png: pathlib.Path, exe: str) -> tuple[list[tuple[float, float, str]], float]:
    """(x, y, text) in points, y upward, and the page width in points."""
    out = subprocess.run([exe, str(png), "stdout", "--psm", "6", "tsv"], capture_output=True, encoding="utf-8", errors="replace",
                         env={**os.environ, "OMP_THREAD_LIMIT": "1"}, check=True).stdout
    rows = list(csv.reader(out.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE))
    k = 72.0 / DPI
    page_h = max((int(r[7]) + int(r[9]) for r in rows[1:] if r[0] == "1"), default=0)
    page_w = max((int(r[6]) + int(r[8]) for r in rows[1:] if r[0] == "1"), default=0)
    words = []
    for r in rows[1:]:
        if len(r) >= 12 and r[11].strip():
            left, top, w, h = (int(v) for v in r[6:10])
            words.append(((left + w / 2) * k, (page_h - top - h / 2) * k, r[11].strip()))
    return words, page_w * k


def centres(cells: list[dict]) -> dict[int, float]:
    xs = collections.defaultdict(list)
    for c in cells:
        xs[c["col"]].append(c["x"])
    return {k: sum(v) / len(v) for k, v in xs.items()}


def heads(words, cells) -> dict[int, tuple[str | None, str | None]]:
    """col -> (country, sub-head), from the words above the first row."""
    if not cells:
        return {}
    top = max(c["y"] for c in cells)
    names = header_names([w for w in words if w[1] > top + 3])
    # Sub-heads: capitalised words (D, M, Wheat...) in the band above the first row; unit words are lower case.
    subs = [(x, y, t) for x, y, t in words if top + 3 < y < top + 60 and t.isalpha() and len(t) <= 14
            and t[0].isupper() and not country(t)]
    out = {}
    for col, x in centres(cells).items():
        name = min(names, key=lambda n: abs(n[0] - x))[2] if names else None
        near = [s for s in subs if abs(s[0] - x) < 25]
        sub = min(near, key=lambda s: s[1])[2] if near else None
        out[col] = (name, sub)
    return out


TWO_WORD = {"Northern Ireland", "Southern Ireland", "West Germany", "East Germany", "Great Britain",
            "United Kingdom", "Soviet Union", "European Russia"}


def country(t: str) -> str | None:
    """A country name as printed ("Ireland", "BELGIUM", "Greece13"), normalised to the list's spelling. A
    footnote mark or any other non-letter is stripped first."""
    s = re.sub(r"[^A-Za-z-]", "", t)
    if s in COUNTRIES:
        return s
    return s.title() if s.title() in COUNTRIES else None


def header_names(words) -> list[tuple[float, float, str]]:
    """(x, y, name) for the country names on the header lines; two-word names ("NORTHERN IRELAND") first."""
    ws = sorted(words, key=lambda w: (round(w[1]), w[0]))
    out, used = [], set()
    for i, (x, y, t) in enumerate(ws):
        if i in used:
            continue
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        if nxt and abs(nxt[1] - y) < 3 and 0 < nxt[0] - x < 90:
            pair = (re.sub(r"[^A-Za-z]", "", t) + " " + re.sub(r"[^A-Za-z]", "", nxt[2])).title()
            if pair in TWO_WORD:
                out.append(((x + nxt[0]) / 2, y, pair))
                used.add(i + 1)
                continue
        n = country(t)
        if n:
            out.append((x, y, n))
    # "U.K.: Great Britain" is one head: the UK before a Great Britain on its line is not a second country.
    return [o for o in out if not (o[2] == "UK" and any(g[2] == "Great Britain" and abs(g[1] - o[1]) < 3
                                                        and 0 < g[0] - o[0] < 150 for g in out))]


UNIT_WORDS = ("thousand", "million", "hectolitre", "tons", "quintal", "bushel", "kilogram", "index")


def segments(words, cells) -> dict[float, int]:
    """row y -> unit segment: how many unit lines (e.g. "thousands of metric tons") lie above it among the rows."""
    if not cells:
        return {}
    ys = sorted({c["y"] for c in cells}, reverse=True)
    top, bottom = ys[0], ys[-1]
    lines = sorted({round(y) for x, y, t in words if bottom < y < top - 2
                    and any(u in t.lower() for u in UNIT_WORDS)}, reverse=True)
    return {y: sum(1 for ly in lines if ly > y) for y in ys}


def stamp(words) -> tuple[str | None, int | None]:
    """(table code, printed page number) from the page's top lines: the offset of book to PDF pages varies."""
    if not words:
        return None, None
    ymax = max(y for _, y, _ in words)
    topw = [(x, y, t) for x, y, t in words if y > ymax - 60]
    code = next((t for _, _, t in sorted(topw, key=lambda w: -w[1]) if re.fullmatch(r"[A-J]\d{1,2}", t)), None)
    nums = [int(t) for _, y, t in topw if y > ymax - 8 and re.fullmatch(r"\d{1,3}", t)]
    return code, (nums[0] if nums else None)


def read_page(job):
    pdf, idx, tab, out, pdftoppm, tess = job
    import pypdf
    stem = out / f"_i{idx}"
    subprocess.run([pdftoppm, "-f", str(idx + 1), "-l", str(idx + 1), "-r", str(DPI), "-gray",
                    "-png", "-singlefile", pdf, str(stem)], check=True, capture_output=True)
    png = stem.with_suffix(".png")
    tw, width = tess_words(png, tess)
    png.unlink()
    code, bp = stamp(tw)
    if code != tab:
        return [], collections.Counter(skipped_page=1)
    pg = pypdf.PdfReader(pdf).pages[idx]
    lw = T.items(pg)
    a, _ = T.grid(lw, float(pg.mediabox.width))
    b, nb = T.grid(tw, width)
    hd = heads(tw, b)
    seg = segments(tw, b)
    kept, n = [], collections.Counter(tess=len(b), layer=len(a))
    index = collections.defaultdict(list)
    for c in a:
        index[c["year"]].append(c)
    for c in b:
        m = [d for d in index[c["year"]] if abs(d["x"] - c["x"]) <= AGREE_X]
        agree = len(m) == 1 and m[0]["value"] == c["value"]
        n["agree" if agree else ("disagree" if m else "tess_only")] += 1
        country, sub = hd.get(c["col"], (None, None))
        kept.append({"table": tab, "page": bp, "year": c["year"], "country": country, "sub": sub,
                     "seg": seg.get(c["y"], 0), "value": c["value"], "agree": agree, "x": round(c["x"], 1),
                     "y": round(c["y"], 1), "idx": idx})
    return kept, n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--pdftoppm", required=True)
    ap.add_argument("--tesseract", required=True)
    ap.add_argument("--tables", default=",".join(T.TABLES))
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    # The book-to-PDF offset is 17-18 here; a margin either side, and each page is kept only if its own code matches.
    jobs = [(a.pdf, i, tab, out, a.pdftoppm, a.tesseract) for tab in a.tables.split(",")
            for i in range(T.TABLES[tab][0] + 14, T.TABLES[tab][1] + 22)]
    total = collections.Counter()
    with open(out / "cells.jsonl", "w", encoding="utf-8") as f, cf.ThreadPoolExecutor(min(a.workers, 6)) as ex:
        for kept, n in ex.map(read_page, jobs):
            total.update(n)
            for c in kept:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(json.dumps(dict(total)), file=sys.stderr)


if __name__ == "__main__":
    main()
