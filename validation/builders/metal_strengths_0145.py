"""validation/builders/metal_strengths_0145.py -- order 0145: metal strengths from MIL-HDBK-5J, as store facts.

    python validation/builders/metal_strengths_0145.py <5J_layout.txt> <5J_table.txt> <out.json>

The texts are xpdf's ``pdftotext -layout`` and ``pdftotext -table`` of MIL-HDBK-5J (31 January 2003; Distribution Statement A, approved for public
release), a form feed between pages. Its design tables ("Design Mechanical and Physical Properties of ...") print each
alloy's columns (form, temper, thickness, basis A / B / S) side by side, and the text keeps those columns badly: rows
wrap across pages and directions (L, LT, ST) fall on their own lines. So the builder takes no column. For each
table it reads only the **lowest** value printed in its Ftu rows (ultimate tensile) and in its Fty rows (tensile
yield), across all its columns, directions, thicknesses and bases. Taking the lowest is conservative: with it,
"holds" is never said for any form or grade the table covers. Each fact names its table and printed page.

Which material a table stands for is its section: 2 steel, 3 aluminium, 4 magnesium, 5 titanium; 6 (nickel and
cobalt alloys), 7.2 (beryllium), 7.3 (bronze and beryllium copper) and 7.5 (fibre laminates) are kept under their own
names, and stand for no common word. A copper alloy is not copper: beryllium copper is about five times as strong as
annealed copper, so it never stands in for it.

Wired: STANDALONE (a data builder; order 0145's facts, handed to MoWM's checks by ``cubby_serve.laws_bridge``).
"""
from __future__ import annotations

import json
import re
import sys

__wiring__ = "STANDALONE"

SOURCE = "MIL-HDBK-5J (2003), Table {table}, p. {page}: the lowest {what} printed in the table"
KSI = 6_894_757.293168  # Pa per ksi: 1 000 lbf/in2, lbf = 4.4482216152605 N (exact), in = 0.0254 m (exact)
TITLE = re.compile(r"^\s*Table (\d+\.\d+\.\d+\.\d+\([a-z]\d?\))\.\s+Design Mechanical")
PROP = re.compile(r"^\s*(F[a-z]{2,4})\b|^\s*(e, percent|E, 10|Ec, 10|G, 10|Physical|Mechanical)")
DIRS = re.compile(r"^\s*(L|LT|ST|T|Long\.|Trans\.|\(L\)|\(LT\)|\(ST\)|L-T|T-L|S-L)\b[\s.]")
FOLIO = re.compile(r"^\s*(\d{1,2}-\d{1,4})\s*$")
NUM = re.compile(r"(?<![\w.\-])(\d{1,3}(?:\.\d)?)[a-z]?(?![\w.\-])")
FAMILY = {"2": "steel", "3": "aluminium", "4": "magnesium", "5": "titanium", "6": "heat_resistant",
          "7.2": "beryllium", "7.3": "copper_alloy", "7.4": "multiphase", "7.5": "fibre_laminate"}
COMMON = {"steel", "aluminium", "magnesium", "titanium"}  # the families a plain word may stand for
AVERAGES = {"3.9.4.0(b)": "5J's footnote b: its sand-casting column is 'not minimum values, but based upon average "
                          "of not less than four specimens' (Cowork, 2026-12-23: out of every floor)"}
LO, HI = 5.0, 400.0  # ksi: anything outside is not a strength (a footnote, a page number, a year)


def family(table: str) -> str:
    parts = table.split(".")
    return FAMILY.get(f"{parts[0]}.{parts[1]}", FAMILY.get(parts[0], "other"))


HEADER = re.compile(r"Downloaded from \S+?\.com|MIL-HDBK-5J|31 January 2003|\b\d{1,2}-\d{1,4}\b")
GLUED = re.compile(r"(?<![\w.])\d{4,}(?![\w.])")


def _values(line: str, glued: list[str]) -> list[float]:
    """Strength numbers in one row; the page header and footer (name, date, page) are struck out first. A run of
    digits glued together by the text dump (``6062``) is not split, only recorded: its table is flagged."""
    body = line.split(". .", 1)[-1] if ". ." in line else line
    body = HEADER.sub(" ", body)
    glued += GLUED.findall(body)
    return [float(v) for v in NUM.findall(body) if LO <= float(v) <= HI]


def _name(lines: list[str], i: int) -> str:
    title = " ".join(x.strip() for x in lines[i:i + 3] if x.strip())
    name = re.split(r"Properties of ", title, 1)[-1]
    name = re.split(r"\s{3,}|Specification|Alloy \.|Form \.|Basis|Mechanical|\bTable\b", name)[0]
    alloy = next((x for x in lines[i:i + 12] if re.match(r"\s*Alloy\s*\.", x)), "")
    alloy = re.sub(r"\s+", " ", alloy.split(". .")[-1].strip(" .")) if alloy else ""
    name = re.sub(r"\s+", " ", (name + (f" ({alloy})" if alloy and alloy not in name else ""))).strip(" -,")
    name = re.sub(r"(\d)(and)\b", r"\1 \2", name)               # "301and" as the PDF runs it together
    return re.sub(r"([a-z]{3,})[a-e](?:,[a-e])+\b", r"\1", name)  # footnote marks: "Relateda,b,c"


def _lows(block: list[str]) -> dict:
    """The lowest value in the Ftu and the Fty rows of one table's lines (their direction lines included)."""
    lows: dict[str, list[float]] = {"Ftu": [], "Fty": []}
    glued: list[str] = []
    cur = None
    for line in block:
        m = PROP.match(line)
        if m:
            cur = m.group(1) if m.group(1) in lows else None
            if cur:
                lows[cur] += _values(line.split(",", 1)[-1], glued)
            continue
        if cur and DIRS.match(line):
            lows[cur] += _values(line, glued)
    out: dict = {k: min(v) for k, v in lows.items() if v}
    if glued:
        out["glued"] = glued
    return out


def tables(text: str) -> list[dict]:
    lines, page_of = [], []
    for pg in text.split("\f"):   # the form feeds outnumber the PDF's pages: the printed folio is the citation
        rows = pg.split("\n")
        folio = next((m.group(1) for x in reversed(rows) if (m := FOLIO.match(x))), None)
        lines += rows
        page_of += [folio] * len(rows)
    starts = [i for i, x in enumerate(lines) if TITLE.match(x)]
    out = []
    for n, i in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        end = min(end, next((j for j in range(i + 1, end) if re.match(r"^\s*(\d+\.\d+\.\d+(\.\d+)? [A-Z]|Figure \d)",
                                                                       lines[j])), end))
        table = TITLE.match(lines[i]).group(1)
        out.append({"table": table, "page": page_of[i], "family": family(table), "name": _name(lines, i),
                    **_lows(lines[i:end])})
    return out


def unread(r: dict) -> str | None:
    """Why a table's lows can't be trusted, or None: glued digits may hide a lower value, and an ultimate strength
    below the yield means a row was misread. Such a table gives no fact."""
    if r.get("glued"):
        return "digits glued together in the text: a lower value may be hidden"
    if "Ftu" in r and "Fty" in r and r["Ftu"] < r["Fty"]:
        return "the lowest Ftu reads below the lowest Fty: a row was misread"
    return None


def facts(rows: list[dict]) -> dict:
    f = {}
    for r in rows:
        if r.get("unread"):
            continue
        for what, label in (("Ftu", "ultimate tensile strength (Ftu)"), ("Fty", "tensile yield strength (Fty)")):
            if what in r:
                key = f"{what.lower()}:{r['family']}:{r['table']}"
                f[key] = [r[what] * KSI, SOURCE.format(table=r["table"], page=r["page"], what=label) +
                          f" ({r[what]:g} ksi), {r['name']}"]
    return f


def merge(readings: list[list[dict]]) -> list[dict]:
    """One row a table from several text dumps of the same PDF (``-layout`` and ``-table`` each lose some rows):
    a value stands only where every dump that reads it reads the same; where they differ it is unread (taking the
    lower would give a fact its page does not print: 355.0's Fty 17 read into its Ftu row, p. 3-499)."""
    by: dict[str, dict] = {}
    for rows in readings:
        for r in rows:
            m = by.setdefault(r["table"], {k: r[k] for k in ("table", "family", "name")} | {"page": None, "readings": []})
            m["page"] = m["page"] or r["page"]
            m["readings"].append({k: r[k] for k in ("Ftu", "Fty", "glued") if k in r} | ({"unread": unread(r)}
                                                                                     if unread(r) else {}))
    for m in by.values():
        good = [x for x in m["readings"] if "unread" not in x]
        for k in ("Ftu", "Fty"):
            vals = [x[k] for x in good if k in x]
            if len(set(vals)) == 1:
                m[k] = vals[0]
            elif vals:
                m.setdefault("differ", []).append(k)
        if not good:
            m["unread"] = m["readings"][0]["unread"]
        elif not any(k in m for k in ("Ftu", "Fty")):
            m["unread"] = "the text dumps read " + " and ".join(m["differ"]) + " differently"
    return sorted(by.values(), key=lambda m: [int(x) if x.isdigit() else x for x in re.split(r"[.()]", m["table"])])


def main() -> None:
    rows = merge([tables(open(a, encoding="utf-8", errors="replace").read()) for a in sys.argv[1:-1]])
    out = {"source": "MIL-HDBK-5J, Metallic Materials and Elements for Aerospace Vehicle Structures, 31 January "
                     "2003; Distribution Statement A (approved for public release; distribution is unlimited)",
           "rule": __doc__.split("\n\n")[1].replace("\n", " "),
           "tables": rows, "facts": facts(rows)}
    print(len(rows), "tables,", sum("unread" in r for r in rows), "unread,", sum("differ" in r for r in rows),
          "of them read differently by the dumps;", len(out["facts"]), "facts")
    out["floors"] = floors(rows)
    json.dump(out, open(sys.argv[-1], "w", encoding="utf-8"), indent=1)
    for fam, by in out["floors"].items():
        for k, w in by.items():
            print(f"  {fam:15s} {k} {w['ksi']:6g} ksi  {w['table']:13s} p. {w['page']}  {w['name'][:40]}"
                  f"  below it, unread: {w['unread_below'] or 'none'}")


def floors(rows: list[dict]) -> dict:
    """Each family's lowest read value, and the tables left unread whose readings go below it (a floor is only as
    good as what it was taken over: those must be checked on their pages before the floor stands)."""
    out: dict = {}
    for fam in sorted({r["family"] for r in rows}):
        rs = [r for r in rows if r["family"] == fam and r["table"] not in AVERAGES]
        for k in ("Ftu", "Fty"):
            w = min((r for r in rs if k in r), key=lambda r: r[k], default=None)
            if not w:
                continue
            below = [r["table"] for r in rs if k not in r and
                     any(x.get(k, 1e9) < w[k] for x in r["readings"])]
            out.setdefault(fam, {})[k] = {"ksi": w[k], "table": w["table"], "page": w["page"], "name": w["name"],
                                          "unread_below": below}
    return out


if __name__ == "__main__":
    main()
