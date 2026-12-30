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
             "Austria-Hungary", "USSR", "Wales", "Latvia", "Lithuania", "Estonia"}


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
    # The first row is the topmost year at the left margin, not the first row holding a number: a column of
    # "..." would push the band of heads down into the body.
    left = min(c["x"] for c in cells)
    years = [y for x, y, t in words if T.YEAR.match(t) and x < left]
    top = max(years) if years else max(c["y"] for c in cells)
    names = header_names([w for w in words if w[1] > top + 3])
    # Sub-heads: capitalised words (D, M, Wheat...) in the band above the first row; unit words are lower case.
    # A word's trailing comma ("Potatoes,") is stripped; the table's title line (the one holding its code) is not a
    # sub-head line, though it names crops ("Sugar Beet").
    title = {round(y) for x, y, t in words if re.fullmatch(r"[A-J]\d{1,2}", t)}
    # A footnote mark ("Rye18") is stripped too. Words on a year's row ("1800  Years ending 22 September") are a
    # note in the body, not a head.
    rows = {round(y) for x, y, t in words if T.YEAR.match(t)}
    # Tesseract reads a lone capital I (imports) as a bar, a small l, a 1 or a !. In the band of heads (above the
    # first row) no value stands, so a lone 1 there is that I.
    words = [(x, y, "I" if t in ("|", "l", "1", "!") else t) for x, y, t in words]
    # The band runs up to 60 points above the first row, or, where Tesseract dropped the rows of dots above it, up
    # to just under the lowest line of country names.
    roof = max(top + 60, min((n[1] for n in names), default=top + 60) - 3)
    subs = [(x, y, w) for x, y, t in words if top + 3 < y < roof
            and (w := re.sub(r"[^A-Za-z]+$", "", t)).isalpha()
            and len(w) <= 14 and w[0].isupper() and not country(w) and all(abs(y - ty) > 3 for ty in title)
            and all(abs(y - ry) > 3 for ry in rows)]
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
    # The leading run of letters first: a footnote mark read as "'s" ("Greece's") must not join the name.
    lead = re.match(r"[A-Za-z-]*", t).group()
    for cand in (lead, lead.title()):
        if len(cand) > 2 and cand in COUNTRIES:
            return cand
    s = re.sub(r"[^A-Za-z-]", "", t)
    if s in COUNTRIES:
        return s
    if s.title() in COUNTRIES:
        return s.title()
    # One letter misread in a long name ("Franee"): the single country of the same length one letter away.
    near = [c for c in COUNTRIES if len(c) == len(s) >= 6 and sum(a != b for a, b in zip(c, s.title())) == 1]
    return near[0] if len(near) == 1 else None


CHAR = 3.7   # points per character of a bold head, measured on the page ("Northern " spans 33 points)


def header_names(words) -> list[tuple[float, float, str]]:
    """(x, y, name) for the country names on the header lines; two-word names ("NORTHERN IRELAND") first."""
    ws = sorted(words, key=lambda w: (round(w[1]), w[0]))
    out, used = [], set()
    # Two-word names first, over every word, so a name's second word is never also read alone.
    for i, (x, y, t) in enumerate(ws):
        right = [(j, w) for j, w in enumerate(ws) if j not in used and j != i and abs(w[1] - y) < 3
                 and 0 < w[0] - x < 90]
        if i in used or not right:
            continue
        j, nxt = min(right, key=lambda jw: jw[1][0])
        pair = (re.sub(r"[^A-Za-z]", "", t) + " " + re.sub(r"[^A-Za-z]", "", nxt[2])).title()
        # One misread letter allowed, as for one-word names ("Northern lreland").
        near = [n for n in TWO_WORD if len(n) == len(pair) and sum(a != b for a, b in zip(n, pair)) <= 1]
        if len(near) == 1:
            out.append(((x + nxt[0] + CHAR * len(nxt[2])) / 2, y, near[0]))
            used |= {i, j}
    for i, (x, y, t) in enumerate(ws):
        # A name in brackets ("YUGOSLAVIA (Serbia to 1912)") glosses the head before it; it is not a head.
        n = None if i in used or t.startswith("(") else country(t)
        if n:
            out.append((x + CHAR * len(t) / 2, y, n))
    # "United Kingdom:" over "England and Wales" or "Scotland": the line below names the part, and wins.
    out = [o for o in out if not (o[2] in ("United Kingdom", "UK") and any(
        g is not o and 3 < o[1] - g[1] < 25 and abs(g[0] - o[0]) < 150 for g in out))]
    # "U.K.: Great Britain" is one head: the UK before a Great Britain on its line is not a second country.
    # "England and Wales" is one head too: a Wales just right of an England on its line is that same head.
    def merged(o, first, second):
        return o[2] == second and any(g[2] == first and abs(g[1] - o[1]) < 3 and 0 < o[0] - g[0] < 150 for g in out)
    return [o for o in out if not (o[2] == "UK" and any(g[2] == "Great Britain" and abs(g[1] - o[1]) < 3
                                                        and 0 < g[0] - o[0] < 150 for g in out))
            and not merged(o, "England", "Wales")]


# "=100" marks a new index base printed among the rows ("1913=100"): the rows below it are a new segment.
UNIT_WORDS = ("thousand", "million", "hectolitre", "tons", "quintal", "bushel", "kilogram", "index", "=100")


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
    # Tesseract reads a bold "B3" as "83": a two-digit 8x below the page-number line is section B's code.
    code = code or next(("B" + t[1] for _, y, t in sorted(topw, key=lambda w: -w[1])
                         if y <= ymax - 8 and re.fullmatch(r"8\d", t)), None)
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
    # A table's notes pages carry its code too, and their small text tables (Khromov's harvests, weight ratios)
    # are not the table: a page whose head says NOTES is skipped.
    ytop = max(w[1] for w in tw)
    if any(t == "NOTES" for x, y, t in tw if y > ytop - 120):
        return [], collections.Counter(notes_page=1)
    # A page of footnotes that runs on without the word NOTES has years only inside its prose: a table page has a
    # column of years at its left margin (five or more within the left eighth of the page).
    if sum(1 for x, y, t in tw if T.YEAR.match(t) and x < width / 8) < T.MIN_YEARS:
        return [], collections.Counter(notes_page=1)
    pg = pypdf.PdfReader(pdf).pages[idx]
    lw = T.items(pg)
    a, _ = T.grid(lw, float(pg.mediabox.width))
    b, nb = T.grid(tw, width)
    seg = segments(tw, b)
    # Each block below a unit line ("SOUTHERN IRELAND (thousands of metric tons)") has its own heads: read them from
    # the words between that block's first row and the last row of the block above.
    # A block with no heads of its own (a unit line mid-table, under the same columns) keeps the block above's, by
    # the nearest column within 25 points; a name or sub-head it does print wins.
    # The page's own top heads, as the last fallback: a block below a mid-page re-base ("1913=100" in one
    # column) inherits from the top even where the block above it had no cells in that column.
    top_heads = heads(tw, b)
    page = [(x, *top_heads.get(col, (None, None))) for col, x in centres(b).items()]
    hd, floor, above = {}, float("inf"), []
    for s in sorted(set(seg.values())):
        cs = [c for c in b if seg.get(c["y"], 0) == s]
        own = heads([w for w in tw if w[1] < floor], cs)
        here = []
        for col, x in centres(cs).items():
            name, sub = own.get(col, (None, None))
            for pool in (above, page):
                near = [a for a in pool if abs(a[0] - x) < 25]
                if near and (name is None or sub is None):
                    up = min(near, key=lambda a: abs(a[0] - x))
                    name, sub = name or up[1], sub or up[2]
            hd[(s, col)] = (name, sub)
            here.append((x, name, sub))
        above, floor = here, min(c["y"] for c in cs)
    kept, n = [], collections.Counter(tess=len(b), layer=len(a))
    index = collections.defaultdict(list)
    for c in a:
        index[c["year"]].append(c)
    for c in b:
        m = [d for d in index[c["year"]] if abs(d["x"] - c["x"]) <= AGREE_X]
        agree = len(m) == 1 and m[0]["value"] == c["value"]
        n["agree" if agree else ("disagree" if m else "tess_only")] += 1
        country, sub = hd.get((seg.get(c["y"], 0), c["col"]), (None, None))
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
