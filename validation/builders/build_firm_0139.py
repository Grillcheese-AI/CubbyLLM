"""Order 0139's test firm: a synthetic survey firm's folder, built from ``validation/firm_0139/source/``.

    python validation/builders/build_firm_0139.py            # writes validation/firm_0139/firm_run1 and firm_run2
    python validation/builders/build_firm_0139.py --source <firm>/source --out <firm>   # another firm, same format

A source folder holds ``documents_*.txt`` (``documents_run2.txt`` is run 2's additions), ``tables.json``, ``run2.json``
and, optionally, ``firm.json`` (``{"password": ...}`` for its protected PDF) and ``binary/`` (pinned skipped files).

The firm (Brightwater Survey & Design, Port Alder) is invented for this order: no real client, person or firm.
Its texts are the ``documents_*.txt`` blocks (``=== <path> ===``, ``---page---`` between pages) and ``tables.json``
(XLSX sheets and CSV rows). Each format is written here with the standard library alone, so the files are the same
bytes on every build (fixed zip times): PDF (a text layer, Helvetica, WinAnsi), DOCX (explicit page breaks), XLSX
(inline strings), CSV, TXT and Markdown. The two files a reader must skip are made with PIL (a scanned page: an image,
no text layer) and pypdf (a password-protected PDF). Run 2 is run 1 with ``run2.json`` applied: the register's 20
changed cells, one file removed, ``documents_run2.txt`` added.

Wired: STANDALONE (order 0139's test material; the read copies a run's tree to a scratch root).
"""
from __future__ import annotations

import csv
import io
import json
import pathlib
import re
import shutil
import textwrap
import zipfile
from xml.sax.saxutils import escape

__wiring__ = "STANDALONE"

HERE = pathlib.Path(__file__).resolve().parents[1] / "firm_0139"
SRC = HERE / "source"
WHEN = (2025, 1, 1, 0, 0, 0)
PAGE = "---page---"
PASSWORD = "bw-hr-2025"
LINES_PER_PAGE, WIDTH = 46, 92


def blocks(path: pathlib.Path) -> list[tuple[str, str, list[str]]]:
    """``(relative path, tag, pages)`` for each ``=== path [tag] ===`` block of a documents file."""
    out, text = [], path.read_text(encoding="utf-8")
    for m in re.finditer(r"^=== (\S+)(?: \[(\w+)\])? ===\n(.*?)(?=^=== |\Z)", text, re.S | re.M):
        pages = [p.strip("\n") for p in m.group(3).rstrip("\n").split(PAGE)]
        out.append((m.group(1), m.group(2) or "", pages))
    return out


# -- PDF: a text layer in Helvetica, WinAnsiEncoding -------------------------------------------------------------
def _pdf_str(s: str) -> str:
    b = s.encode("cp1252")
    return "".join(chr(c) if c not in (40, 41, 92) else "\\" + chr(c) for c in b)


def pdf(pages: list[str]) -> bytes:
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None,
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    kids = []
    for page in pages:
        lines = []
        for para in page.split("\n"):
            lines += textwrap.wrap(para, WIDTH) or [""]
        if len(lines) > LINES_PER_PAGE:
            raise ValueError(f"a page runs over {LINES_PER_PAGE} lines; split it with {PAGE}")
        body = "BT /F1 11 Tf 14 TL 72 740 Td " + " ".join(f"({_pdf_str(l)}) Tj T*" for l in lines) + " ET"
        objs.append(f"<< /Length {len(body.encode('latin-1'))} >>\nstream\n{body}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >>"
                    f" /Contents {len(objs)} 0 R >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offs = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


# -- DOCX and XLSX: the smallest packages Word and Excel open ------------------------------------------------------
def _zip(parts: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(zipfile.ZipInfo(name, WHEN), text.encode("utf-8"), zipfile.ZIP_DEFLATED)
    return buf.getvalue()


XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
OD = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def _rels(target: str) -> str:
    return (f'{XML}<Relationships xmlns="{REL}"><Relationship Id="rId1" Type="{OD}/officeDocument" '
            f'Target="{target}"/></Relationships>')


def docx(pages: list[str]) -> bytes:
    paras = []
    for i, page in enumerate(pages):
        if i:
            paras.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        for line in page.split("\n"):
            paras.append(f'<w:p><w:r><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>')
    return _zip({
        "[Content_Types].xml": f'{XML}<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/'
                               f'vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType='
                               f'"application/xml"/><Override PartName="/word/document.xml" ContentType="application/'
                               f'vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
        "_rels/.rels": _rels("word/document.xml"),
        "word/document.xml": f'{XML}<w:document xmlns:w="{W}"><w:body>{"".join(paras)}<w:sectPr/></w:body>'
                             f'</w:document>'})


def _col(i: int) -> str:
    s = ""
    while True:
        i, r = divmod(i, 26)
        s = chr(65 + r) + s
        if not i:
            return s
        i -= 1


def xlsx(sheets: dict[str, list[list]]) -> bytes:
    parts, entries, rels, over = {}, [], [], []
    for n, (name, rows) in enumerate(sheets.items(), 1):
        xml_rows = []
        for r, row in enumerate(rows, 1):
            cells = []
            for c, v in enumerate(row):
                ref = f"{_col(c)}{r}"
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    cells.append(f'<c r="{ref}"><v>{v}</v></c>')
                elif v not in ("", None):
                    cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>')
            xml_rows.append(f'<row r="{r}">{"".join(cells)}</row>')
        parts[f"xl/worksheets/sheet{n}.xml"] = f'{XML}<worksheet xmlns="{S}"><sheetData>{"".join(xml_rows)}' \
                                               f'</sheetData></worksheet>'
        entries.append(f'<sheet name="{escape(name)}" sheetId="{n}" r:id="rId{n}"/>')
        rels.append(f'<Relationship Id="rId{n}" Type="{OD}/worksheet" Target="worksheets/sheet{n}.xml"/>')
        over.append(f'<Override PartName="/xl/worksheets/sheet{n}.xml" ContentType="application/vnd.openxmlformats-'
                    f'officedocument.spreadsheetml.worksheet+xml"/>')
    parts.update({
        "[Content_Types].xml": f'{XML}<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/'
                               f'vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType='
                               f'"application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/'
                               f'vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>{"".join(over)}'
                               f'</Types>',
        "_rels/.rels": _rels("xl/workbook.xml"),
        "xl/workbook.xml": f'{XML}<workbook xmlns="{S}" xmlns:r="{OD}"><sheets>{"".join(entries)}</sheets></workbook>',
        "xl/_rels/workbook.xml.rels": f'{XML}<Relationships xmlns="{REL}">{"".join(rels)}</Relationships>'})
    return _zip(dict(sorted(parts.items())))


def csv_bytes(rows: list[list]) -> bytes:
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\r\n").writerows(rows)
    return buf.getvalue().encode("utf-8")


# -- the two files a reader must skip --------------------------------------------------------------------------------
def scan(text: str) -> bytes:
    """A scanned page: the text drawn on an image, saved as an image-only PDF (no text layer)."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("L", (1275, 1650), 250)
    draw, font = ImageDraw.Draw(img), ImageFont.load_default(size=30)
    for i, line in enumerate(text.split("\n")):
        draw.text((110, 140 + 48 * i), line, fill=20, font=font)
    buf = io.BytesIO()
    img.save(buf, "PDF", resolution=150)
    return buf.getvalue()


def protect(data: bytes) -> bytes:
    from pypdf import PdfReader, PdfWriter
    w = PdfWriter(clone_from=PdfReader(io.BytesIO(data)))
    w.encrypt(_password(), algorithm="AES-128")
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _password() -> str:
    extra = SRC / "firm.json"
    return json.loads(extra.read_text(encoding="utf-8")).get("password", PASSWORD) if extra.exists() else PASSWORD


def pinned(rel: str, make) -> bytes:
    """A skipped file's bytes, made once and kept in ``source/binary/`` (PIL and pypdf write dates and random IVs,
    so a rebuild would otherwise change the file and run 2 would see it as changed)."""
    keep = SRC / "binary" / rel.replace("/", "__")
    if not keep.exists():
        keep.parent.mkdir(parents=True, exist_ok=True)
        keep.write_bytes(make())
    return keep.read_bytes()


def render(rel: str, tag: str, pages: list[str]) -> bytes:
    if tag == "scan":
        return pinned(rel, lambda: scan("\n".join(pages)))
    if tag == "password":
        return pinned(rel, lambda: protect(pdf(pages)))
    ext = rel.rsplit(".", 1)[1]
    if ext == "pdf":
        return pdf(pages)
    if ext == "docx":
        return docx(pages)
    if len(pages) != 1:
        raise ValueError(f"{rel}: a text file has no pages")
    return (pages[0] + "\n").encode("utf-8")


def apply(tables: dict, changed: dict) -> dict:
    """``tables`` with run 2's cells set (keyed by the sheet's first column and the header's name)."""
    out = json.loads(json.dumps(tables))
    for rel, sheets in changed.items():
        for sheet, rows in sheets.items():
            grid = out[rel][sheet]
            head = grid[0]
            for key, cells in rows.items():
                row = next(r for r in grid[1:] if r[0] == key)
                for col, v in cells.items():
                    row[head.index(col)] = v
    return out


def write(root: pathlib.Path, docs: list, tables: dict) -> int:
    if root.exists():
        shutil.rmtree(root)
    for rel, tag, pages in docs:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(render(rel, tag, pages))
    for rel, data in tables.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(xlsx(data) if rel.endswith(".xlsx") else csv_bytes(data))
    return len(docs) + len(tables)


def build(out: pathlib.Path = HERE, src: pathlib.Path | None = None) -> tuple[int, int]:
    global SRC
    SRC = pathlib.Path(src) if src is not None else HERE / "source"
    docs = [b for f in sorted(SRC.glob("documents_*.txt")) if f.name != "documents_run2.txt" for b in blocks(f)]
    tables = json.loads((SRC / "tables.json").read_text(encoding="utf-8"))
    run2 = json.loads((SRC / "run2.json").read_text(encoding="utf-8"))
    n1 = write(out / "firm_run1", docs, tables)
    extra = SRC / "documents_run2.txt"
    docs2 = [d for d in docs if d[0] not in run2["removed"]] + (blocks(extra) if extra.exists() else [])
    return n1, write(out / "firm_run2", docs2, apply(tables, run2["changed"]))


def main(argv=None) -> None:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", default=None, help="a firm's source folder (default: validation/firm_0139/source)")
    ap.add_argument("--out", default=None, help="where firm_run1 and firm_run2 go (default: validation/firm_0139)")
    a = ap.parse_args(argv)
    n1, n2 = build(pathlib.Path(a.out) if a.out else HERE, a.source)
    print(f"run 1: {n1} files; run 2: {n2} files")


if __name__ == "__main__":
    main()
