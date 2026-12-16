"""Order 0139: a firm's files read by type, without the network and without writing to them.

``read(path, rel)`` gives a ``Doc``: its text by page (PDF, DOCX), its text whole (TXT, MD: no pages), or its tables
(XLSX by sheet, CSV), with the reader and its version recorded. A file no reader here can take is skipped with its
reason, never guessed at:

- a scanned PDF (pages, but no text layer: OCR is order 0061's) and a password-protected file (an encrypted PDF that an
  empty password does not open; an encrypted Office file, which is an OLE container, not a zip);
- images, email, archives, the old binary Office formats, and any other type (``no reader for .xyz``).

DOCX and XLSX are read with the standard library (``office.py``); PDF needs pypdf (BSD-3), imported only when a PDF
is read: without it a PDF is skipped (``no PDF reader installed``).

Wired: WIRED (``cubbyllm.worlds.firm.nightly`` reads every file through it).
"""
from __future__ import annotations

import csv
import io
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

__wiring__ = "WIRED"

TEXT = {".txt", ".md", ".markdown"}
SKIP = {**dict.fromkeys((".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".heic", ".webp"), "an image"),
        **dict.fromkeys((".eml", ".msg", ".mbox", ".pst", ".ost"), "email"),
        **dict.fromkeys((".zip", ".7z", ".rar", ".tar", ".gz", ".tgz", ".bz2", ".xz"), "an archive"),
        **dict.fromkeys((".doc", ".xls", ".ppt"), "an old binary Office format (no reader)")}
OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"         # an encrypted DOCX/XLSX is an OLE container, not a zip
STDLIB = f"stdlib (python {sys.version_info.major}.{sys.version_info.minor})"


@dataclass
class Table:
    """A sheet (or a CSV): ``rows`` = [(row number, [(column letter, shown value)])], numbered as the file is."""
    name: str
    rows: list[tuple[int, list[tuple[str, str]]]]


@dataclass
class Doc:
    rel: str
    kind: str
    reader: str = ""
    pages: list[str] = field(default_factory=list)   # PDF, DOCX: one text a page; TXT, MD: one text, ``paged`` False
    paged: bool = False
    tables: list[Table] = field(default_factory=list)
    skip: str | None = None


def column(i: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA."""
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def read(path: Path, rel: str) -> Doc:
    """``path``'s content, read only; ``rel`` is its path under the firm's root (posix), kept in every row."""
    ext = path.suffix.lower()
    kind = ext.lstrip(".")
    if ext in SKIP:
        return Doc(rel, kind, skip=SKIP[ext])
    raw = path.read_bytes()
    if ext in TEXT:
        return Doc(rel, "md" if ext != ".txt" else "txt", STDLIB, [decode(raw)])
    if ext == ".csv":
        return Doc(rel, "csv", STDLIB + " csv", tables=[_csv(decode(raw))])
    if ext in (".docx", ".xlsx"):
        if raw.startswith(OLE):
            return Doc(rel, kind, skip="password-protected (an encrypted Office file)")
        from . import office
        try:
            return office.docx(raw, rel) if ext == ".docx" else office.xlsx(raw, rel)
        except Exception as e:                     # a damaged package is skipped, with what failed
            return Doc(rel, kind, skip=f"unreadable ({type(e).__name__})")
    if ext == ".pdf":
        return _pdf(raw, rel)
    return Doc(rel, kind or "none", skip=f"no reader for {ext or 'a file without an extension'}")


def _csv(text: str) -> Table:
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = []
    for n, row in enumerate(csv.reader(io.StringIO(text), dialect), 1):
        cells = [(column(i), v.strip()) for i, v in enumerate(row) if v.strip()]
        if cells:
            rows.append((n, cells))
    return Table("", rows)


def _pdf(raw: bytes, rel: str) -> Doc:
    try:
        import pypdf
    except ImportError:
        return Doc(rel, "pdf", skip="no PDF reader installed (pypdf)")
    reader_name = f"pypdf {pypdf.__version__}"
    try:
        r = pypdf.PdfReader(io.BytesIO(raw))
        if r.is_encrypted and not r.decrypt(""):
            return Doc(rel, "pdf", reader_name, skip="password-protected")
        pages = [p.extract_text() or "" for p in r.pages]
    except Exception as e:                         # pypdf refuses a damaged file; it is skipped, with what failed
        return Doc(rel, "pdf", reader_name, skip=f"unreadable ({type(e).__name__})")
    if sum(len(p.strip()) for p in pages) < 20 * max(len(pages), 1):
        return Doc(rel, "pdf", reader_name, skip="scanned (no text layer; OCR is order 0061)")
    return Doc(rel, "pdf", reader_name, [rejoin(p) for p in pages], paged=True)


def rejoin(page: str) -> str:
    """A PDF page's lines, a wrapped line joined to the next, blank lines between the paragraphs that come out (the
    text layer keeps no paragraph breaks). A line wrapped when it runs near the page's full width on a page of prose
    (60 characters or more), or when the next line starts in lower case; a page of short lines (a price list) keeps
    its lines."""
    lines = [l.rstrip() for l in page.splitlines() if l.strip()]
    if not lines:
        return ""
    full = max(len(l) for l in lines)
    out, cur, last = [], lines[0], lines[0]
    for nxt in lines[1:]:
        if not last.endswith(":") and ((full >= 60 and len(last) >= 0.75 * full) or nxt.lstrip()[:1].islower()):
            cur += ("" if re.search(r"\w-$", cur) else " ") + nxt.lstrip()      # "right-of-" + "way" stays one word
        else:
            out.append(cur)
            cur = nxt
        last = nxt
    out.append(cur)
    return "\n\n".join(out)
