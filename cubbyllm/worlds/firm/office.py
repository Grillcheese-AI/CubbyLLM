"""Order 0139: DOCX and XLSX read with the standard library (zipfile and ElementTree), for ``readers.read``.

- **DOCX:** the body's paragraphs in order (a table's row is one line, its cells joined by `` | ``), split into
  pages where Word put them: its rendered page breaks (``w:lastRenderedPageBreak``) when the file has any, else the
  explicit ones (a page break, a paragraph that starts a page, a section that starts a new page).
- **XLSX:** every sheet's cells with their references (shared strings, inline strings, numbers, booleans, a formula's
  cached value); a number in a date format is shown as its date (ISO), the 1904 system honoured; a number in a
  currency, thousands or percent format is shown as the file writes it (order 0139 round 2: "$1,250", "12.5%",
  "90 CAD"), never the bare number.

Wired: WIRED (``readers.read`` calls it for .docx and .xlsx).
"""
from __future__ import annotations

import datetime as _dt
import io
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET

from .readers import STDLIB, Doc, Table

__wiring__ = "WIRED"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PR = "{http://schemas.openxmlformats.org/package/2006/relationships}"
READER = STDLIB + " zipfile+xml"
DATE_IDS = set(range(14, 23)) | {45, 46, 47}


def docx(raw: bytes, rel: str) -> Doc:
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(f"{W}body")
    rendered = any(True for _ in body.iter(f"{W}lastRenderedPageBreak"))
    pages, cur = [], []

    def turn():
        pages.append("\n\n".join(p for p in cur if p.strip()))
        cur.clear()

    for block in body:
        if block.tag == f"{W}p":
            if not rendered and block.find(f"{W}pPr/{W}pageBreakBefore") is not None and cur:
                turn()
            text = []
            for el in block.iter():
                if el.tag == f"{W}t":
                    text.append(el.text or "")
                elif el.tag == f"{W}tab":
                    text.append("\t")
                elif el.tag in (f"{W}br", f"{W}cr"):
                    if el.get(f"{W}type") == "page":
                        if not rendered:
                            cur.append("".join(text))
                            text = []
                            turn()
                    else:
                        text.append("\n")
                elif el.tag == f"{W}lastRenderedPageBreak" and (text or cur):
                    cur.append("".join(text))
                    text = []
                    turn()
            cur.append("".join(text))
            sect = block.find(f"{W}pPr/{W}sectPr/{W}type")
            if not rendered and block.find(f"{W}pPr/{W}sectPr") is not None and (
                    sect is None or sect.get(f"{W}val") != "continuous"):
                turn()
        elif block.tag == f"{W}tbl":
            for tr in block.iter(f"{W}tr"):
                cells = ["".join(t.text or "" for t in tc.iter(f"{W}t")).strip() for tc in tr.iter(f"{W}tc")]
                cur.append(" | ".join(c for c in cells if c))
    if cur or not pages:
        turn()
    while len(pages) > 1 and not pages[-1].strip():
        pages.pop()
    return Doc(rel, "docx", READER, pages, paged=True)


def _date_styles(z: zipfile.ZipFile) -> set[int]:
    """The cell style indexes whose number format shows a date."""
    try:
        st = ET.fromstring(z.read("xl/styles.xml"))
    except KeyError:
        return set()
    custom = {int(n.get("numFmtId")): n.get("formatCode", "") for n in st.iter(f"{S}numFmt")}
    dated = set(DATE_IDS)
    for i, code in custom.items():
        bare = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", code).lower()
        if re.search(r"[dmy]", bare) and not re.search(r"^[#0.,%\s]*$", bare):
            dated.add(i)
    xfs = st.find(f"{S}cellXfs")
    return {k for k, xf in enumerate(xfs if xfs is not None else []) if int(xf.get("numFmtId", 0)) in dated}


BUILTIN = {3: "#,##0", 4: "#,##0.00", 5: "$#,##0", 6: "$#,##0", 7: "$#,##0.00", 8: "$#,##0.00", 9: "0%",
           10: "0.00%", 37: "#,##0", 38: "#,##0", 39: "#,##0.00", 40: "#,##0.00"}


def _formats(z: zipfile.ZipFile) -> dict[int, str]:
    """The cell style indexes whose number format shows more than the bare number: their format codes."""
    try:
        st = ET.fromstring(z.read("xl/styles.xml"))
    except KeyError:
        return {}
    codes = {**BUILTIN, **{int(n.get("numFmtId")): n.get("formatCode", "") for n in st.iter(f"{S}numFmt")}}
    xfs = st.find(f"{S}cellXfs")
    out = {}
    for k, xf in enumerate(xfs if xfs is not None else []):
        code = codes.get(int(xf.get("numFmtId", 0)), "").split(";")[0]
        if re.search(r"[$€£%]|#,##|\[\$|\"", code):
            out[k] = code
    return out


def shown(x: float, code: str) -> str:
    """A number as a format code writes it: its literal text and currency, thousands, decimals and percent."""
    code = re.sub(r"\[\$([^\]-]*)[^\]]*\]", lambda m: m.group(1), code)            # [$$-409] -> $, [$CAD] -> CAD
    code = re.sub(r"\[[^\]]*\]|_.|\*.", "", code)                                  # colours, padding
    num = re.search(r"[#0][#0,]*(?:\.0+)?%?", code)
    if not num:
        return repr(x)
    part = num.group(0)
    dec = len(part.split(".")[1].rstrip("%")) if "." in part else 0
    from decimal import ROUND_HALF_UP, Decimal
    val = Decimal(repr(x)) * (100 if part.endswith("%") else 1)
    val = val.quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)       # as Excel rounds: half away from zero
    body = f"{val:,.{dec}f}" if "," in part else f"{val:.{dec}f}"
    text = lambda t: re.sub(r'"([^"]*)"|\\(.)', lambda m: m.group(1) or m.group(2), t)
    return (text(code[:num.start()]) + body + ("%" if part.endswith("%") else "") + text(code[num.end():])).strip()


def _number(v: str, dated: bool, epoch: _dt.datetime) -> str:
    x = float(v)
    if dated:
        d = epoch + _dt.timedelta(days=x)
        return d.date().isoformat() if d.time() == _dt.time() else d.isoformat(sep=" ", timespec="minutes")
    return str(int(x)) if x.is_integer() and abs(x) < 1e15 else repr(x)


def xlsx(raw: bytes, rel: str) -> Doc:
    tables = []
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names = set(z.namelist())
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        pr = wb.find(f"{S}workbookPr")
        epoch = _dt.datetime(1904, 1, 1) if pr is not None and pr.get("date1904") in ("1", "true") \
            else _dt.datetime(1899, 12, 30)
        rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")).iter(f"{PR}Relationship")}
        shared = []
        if "xl/sharedStrings.xml" in names:
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")).iter(f"{S}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{S}t")))
        dated, fmts = _date_styles(z), _formats(z)
        for sh in wb.iter(f"{S}sheet"):
            target = rels[sh.get(f"{R}id")]
            part = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl", target))
            rows = []
            for row in ET.fromstring(z.read(part)).iter(f"{S}row"):
                cells = []
                for c in row.iter(f"{S}c"):
                    t, v = c.get("t", "n"), c.find(f"{S}v")
                    if t == "inlineStr":
                        val = "".join(x.text or "" for x in c.iter(f"{S}t"))
                    elif v is None or v.text is None:
                        continue
                    elif t == "s":
                        val = shared[int(v.text)]
                    elif t == "b":
                        val = "TRUE" if v.text == "1" else "FALSE"
                    elif t in ("str", "e"):
                        val = v.text
                    else:
                        sty = int(c.get("s", 0))
                        val = _number(v.text, sty in dated, epoch)
                        if sty in fmts and sty not in dated:
                            val = shown(float(v.text), fmts[sty])
                    if val.strip():
                        cells.append((re.match(r"[A-Z]+", c.get("r")).group(0), val.strip()))
                if cells:
                    rows.append((int(row.get("r")), cells))
            tables.append(Table(sh.get("name"), rows))
    return Doc(rel, "xlsx", READER, tables=tables)
