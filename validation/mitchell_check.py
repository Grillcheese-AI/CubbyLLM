"""validation/mitchell_check.py -- order 0134, step 1i: the hand check of Mitchell's cells against the printed page.

    python validation/mitchell_check.py <pdf> <cells.jsonl> <out dir> --pdftoppm <exe> [--n 40] [--seed 0]

Draws a sample (seed 0) of ``--n`` cells where both readings agree and ``--n`` where only Tesseract read the cell,
spread over the four tables. For each one it crops the printed row (the year at the left, the cell boxed in red)
from a 150-dpi render, and puts ten crops on a sheet with the value read beside each. A person then marks each crop
right or wrong in ``check.csv``. The sheets and the CSV stay on the data root (Mitchell is internal); the repo gets
the counts only.
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib
import random
import subprocess

__wiring__ = "STANDALONE"

DPI = 150


def sample(cells: list[dict], n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    out = []
    for agree in (True, False):
        pool = [c for c in cells if c["agree"] is agree and c.get("country")]
        by_table = {}
        for c in pool:
            by_table.setdefault(c["table"], []).append(c)
        k = max(1, n // max(1, len(by_table)))
        for t in sorted(by_table):
            out += rng.sample(by_table[t], min(k, len(by_table[t])))
    return out


def labels(pdf: str, cells: list[dict], out: pathlib.Path, pdftoppm: str, pages: int, seed: int) -> None:
    """For a sample of pages: the page's top half, each column marked with the country and sub-head it was given."""
    from PIL import Image, ImageDraw
    rng = random.Random(seed)
    by = {}
    for c in cells:
        by.setdefault(c["idx"], []).append(c)
    k = DPI / 72.0
    rows = []
    for idx in sorted(rng.sample(sorted(by), min(pages, len(by)))):
        stem = out / f"_l{idx}"
        subprocess.run([pdftoppm, "-f", str(idx + 1), "-l", str(idx + 1), "-r", str(DPI), "-gray", "-png",
                        "-singlefile", pdf, str(stem)], check=True, capture_output=True)
        im = Image.open(stem.with_suffix(".png")).convert("RGB")
        stem.with_suffix(".png").unlink()
        cols = {}
        for c in by[idx]:
            cols.setdefault(round(c["x"] / 10), c)
        top = max(c["y"] for c in by[idx])
        band = im.crop((0, 0, im.width, int(im.height - top * k + 40)))
        sheet = Image.new("RGB", (band.width, band.height + 30 * 6), "white")
        sheet.paste(band, (0, 0))
        d = ImageDraw.Draw(sheet)
        for j, c in enumerate(sorted(cols.values(), key=lambda c: c["x"])):
            x = int(c["x"] * k)
            d.line((x, band.height - 30, x, band.height + 10), fill=(255, 0, 0), width=2)
            d.text((x - 30, band.height + 12 + 28 * (j % 6)), f"{c['country']}/{c['sub']}", fill=(200, 0, 0))
            rows.append({"idx": idx, "page": c["page"], "table": c["table"], "x": c["x"], "country": c["country"],
                         "sub": c["sub"], "right": ""})
        sheet.save(out / f"labels_{idx}.png")
    with open(out / "labels.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "columns on", len({r["idx"] for r in rows}), "pages in", out)


def main() -> None:
    from PIL import Image, ImageDraw
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pdf")
    ap.add_argument("cells")
    ap.add_argument("out")
    ap.add_argument("--pdftoppm", required=True)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--labels", type=int, default=0, help="check the labels of this many pages instead")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cells = [json.loads(line) for line in open(a.cells, encoding="utf-8")]
    if a.labels:
        return labels(a.pdf, cells, out, a.pdftoppm, a.labels, a.seed)
    picks = sample(cells, a.n, a.seed)
    pages = {}
    k = DPI / 72.0
    crops = []
    for i, c in enumerate(picks):
        if c["idx"] not in pages:
            stem = out / f"_r{c['idx']}"
            subprocess.run([a.pdftoppm, "-f", str(c["idx"] + 1), "-l", str(c["idx"] + 1), "-r", str(DPI), "-gray",
                            "-png", "-singlefile", a.pdf, str(stem)], check=True, capture_output=True)
            pages[c["idx"]] = Image.open(stem.with_suffix(".png")).convert("RGB")
        im = pages[c["idx"]]
        y = im.height - c["y"] * k
        band = im.crop((0, int(y - 14), im.width, int(y + 14))).copy()
        d = ImageDraw.Draw(band)
        x = c["x"] * k
        d.rectangle((x - 32, 1, x + 32, 26), outline=(255, 0, 0), width=2)
        crops.append((i, c, band))
    rows = []
    for s in range(0, len(crops), 10):
        part = crops[s:s + 10]
        w = max(b.width for _, _, b in part) + 420
        sheet = Image.new("RGB", (w, 34 * len(part)), "white")
        d = ImageDraw.Draw(sheet)
        for j, (i, c, b) in enumerate(part):
            sheet.paste(b, (0, 34 * j))
            d.text((b.width + 10, 34 * j + 8), f"#{i}  {c['year']}  {c['country']} {c['sub']}  read: {c['value']:g}",
                   fill=(0, 0, 0))
            rows.append({"n": i, "table": c["table"], "page": c["page"], "year": c["year"], "country": c["country"],
                         "sub": c["sub"], "value": c["value"], "agree": c["agree"], "right": ""})
        sheet.save(out / f"sheet_{s // 10:02d}.png")
    for p in out.glob("_r*.png"):
        p.unlink()
    with open(out / "check.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "cells on", (len(rows) + 9) // 10, "sheets in", out)


if __name__ == "__main__":
    main()
