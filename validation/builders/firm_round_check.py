"""validation/builders/firm_round_check.py -- check a 0139 question set's places against the test firm's files.

Order 0139: the checks Code A's round-2 builder ran, taken out with no rows (Cowork, 2026-12-23), so whoever writes a
round's set can run them over it before the read, unseen by the one fixing the reader. For every place:
- a document place (``{file, page}`` for a PDF or DOCX, a DOCX's pages split at its page breaks; ``{file}`` for a
  TXT or MD) holds one of the row's answer forms on that page;
- a cell place (``{file, cell}``: ``Sheet!C5`` in a workbook, ``C5`` in a CSV, row 1 its header) holds one of them,
  as the file writes it;
- its ``form`` is what the file shows: ``cell``; ``fact`` (a line ``Label: value``, a label of at most 10 words, a
  colon and a space, a value whose first sentence has at most 6 words); else ``passage``;
- a row's ``form``: an answer's, its most structured place's; a disagree's or a change's, its least structured.
With ``--also``, for each answer row, every other place in the files holding one of its forms and missing from its
``at`` is reported too (F020's gap: the right value at a place the key did not list). It counts N (answer rows of
form cell or fact) and M (disagree and change rows whose places are all cell or fact), and
prints the set's sha256. It prints each problem with its row id, never a question.

    python validation/builders/firm_round_check.py <set.json> [--firm validation/firm_0139]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
import re
import sys
import zipfile

__wiring__ = "STANDALONE"

ROOT = pathlib.Path(__file__).resolve().parents[2]
STRENGTH = {"passage": 0, "fact": 1, "cell": 2}
FACT = re.compile(r"^\s*(?:[-*•]\s+)?(?:\*\*)?([^:]{1,60}?)(?:\*\*)?\s*:\s+(?:\*\*)?\s*(\S.*)$")   # a colon then a space: not 10:30


def norm(s) -> str:
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def lines_of(path: pathlib.Path) -> list[list[str]]:
    """The file's pages, each a list of lines: PDF pages; DOCX paragraphs split at page breaks; a text file, one page."""
    if path.suffix == ".pdf":
        import pypdf
        return [(pg.extract_text() or "").splitlines() for pg in pypdf.PdfReader(str(path)).pages]
    if path.suffix == ".docx":
        xml = zipfile.ZipFile(str(path)).read("word/document.xml").decode("utf-8")
        pages: list[list[str]] = [[]]
        for para in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
            for k, part in enumerate(re.split(r'<w:br w:type="page"/>', para)):
                if k:
                    pages.append([])
                t = re.sub(r"<[^>]+>", "", part).replace("&amp;", "&").replace("&apos;", "'").replace("&quot;", '"')
                if t.strip():
                    pages[-1].append(t)
        return pages
    return [path.read_text(encoding="utf-8").splitlines()]


def form_of_line(line: str) -> str:
    m = FACT.match(line.strip())
    if not m or len(m.group(1).split()) > 10:
        return "passage"
    first = re.split(r"[.;]\s", m.group(2).strip())[0]
    return "fact" if len(first.split()) <= 6 else "passage"


def _cells(path: pathlib.Path, sheet: str | None) -> list[list]:
    if path.suffix == ".csv":
        return list(csv.reader(open(path, encoding="utf-8")))
    import openpyxl
    ws = openpyxl.load_workbook(str(path), data_only=True)[sheet]
    return [[("" if c.value is None else c.value) for c in r] for r in ws.iter_rows()]


def check_place(place: dict, forms: list[str], run: pathlib.Path) -> tuple[str | None, str | None]:
    """(the form the file shows, a problem or None)."""
    path = run / place.get("file", "")
    if not path.is_file():
        return None, f"no file {place.get('file')} in {run.name}"
    want = [norm(f) for f in forms if str(f).strip()]
    if "cell" in place:
        ref = place["cell"]
        sheet, ref = ref.split("!", 1) if "!" in ref else (None, ref)
        m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
        if not m:
            return None, f"bad cell {place['cell']}"
        rows = _cells(path, sheet)
        j = sum((ord(ch) - 64) * 26 ** k for k, ch in enumerate(reversed(m.group(1)))) - 1
        i = int(m.group(2)) - 1
        try:
            value = rows[i][j]
        except IndexError:
            return "cell", f"cell {place['cell']} is outside {place['file']}"
        return "cell", None if norm(value) in want else f"cell {place['cell']} holds {value!r}, none of the forms"
    pages = lines_of(path)
    page = place.get("page")
    if page is not None and not 1 <= page <= len(pages):
        return None, f"page {page} of {place['file']} ({len(pages)} pages)"
    lines = pages[page - 1] if page is not None else [ln for pg in pages for ln in pg]
    hit = [ln for ln in lines if any(w in norm(ln) for w in want)]
    if hit:
        return max((form_of_line(ln) for ln in hit), key=STRENGTH.get), None
    if any(w in norm(" ".join(lines)) for w in want):
        return "passage", None                           # across lines
    return None, f"none of the forms on {place['file']}" + (f" page {page}" if page else "")


def _forms(v: dict) -> list[str]:
    a = v.get("answer")
    return list(a) if isinstance(a, (list, tuple)) else [a] if a else []


def unlisted(q: dict, run: pathlib.Path) -> list[str]:
    """For an answer row: every other place in ``run`` holding one of its forms (a cell equal to one, a document page
    holding one), not in its ``at``. F020's kind of key gap: the right value at a place the key does not list."""
    forms = [norm(f) for f in _forms(q)
             if len(norm(f)) >= 3 or (len(norm(f)) >= 2 and any(ch.isdigit() for ch in str(f)))]   # "92", not "a"
    listed = {(p.get("file"), p.get("page"), p.get("cell")) for p in q.get("at", [])}
    out = []
    for path in sorted(x for x in run.rglob("*") if x.is_file()):
        rel = path.relative_to(run).as_posix()
        try:
            if path.suffix in (".csv", ".xlsx"):
                sheets = [None] if path.suffix == ".csv" else __import__("openpyxl").load_workbook(str(path), read_only=True).sheetnames
                for sh in sheets:
                    for i, row in enumerate(_cells(path, sh)):
                        for j, v in enumerate(row):
                            ref = f"{chr(65 + j)}{i + 1}" if j < 26 else None
                            cell = f"{sh}!{ref}" if sh else ref
                            if ref and norm(v) in forms and (rel, None, cell) not in listed:
                                out.append(f"{rel} {cell}")
            elif path.suffix in (".pdf", ".docx", ".md", ".txt"):
                for k, lines in enumerate(lines_of(path), 1):
                    page = k if path.suffix in (".pdf", ".docx") else None
                    if any(f in norm(" ".join(lines)) for f in forms) and (rel, page, None) not in listed:
                        out.append(f"{rel}" + (f" p.{page}" if page else ""))
        except Exception:                                # noqa: BLE001 -- a file this check cannot read is skipped
            continue
    return out


def check(doc: dict, firm: pathlib.Path, also: bool = False) -> dict:
    run1, run2 = firm / "firm_run1", firm / "firm_run2"
    problems, also_at, n = [], [], {"N": 0, "M": 0, "several": 0}
    rows = doc.get("questions", doc if isinstance(doc, list) else [])
    for q in rows:
        qid, kind = q.get("id"), q.get("kind")

        def place_forms(items, run):
            got = []
            for v in items:
                for p in v.get("at", []):
                    form, bad = check_place(p, _forms(v), run)
                    if bad:
                        problems.append(f"{qid}: {bad}")
                    if form and p.get("form") != form:
                        problems.append(f"{qid}: {p.get('file')} is {form}, the set says {p.get('form')}")
                    got.append(form or p.get("form"))
            return got
        if kind == "answer":
            if also:
                also_at += [f"{qid}: also at {place}, not in at" for place in unlisted(q, run2)]
            fs = place_forms([q], run2)
            row = max(fs, key=STRENGTH.get) if fs else None
            n["N"] += row in ("cell", "fact")
        elif kind == "disagree":
            fs = place_forms(q.get("values", []), run2)
            row = min(fs, key=STRENGTH.get) if fs else None
            n["M"] += bool(fs) and all(f in ("cell", "fact") for f in fs)
        elif kind == "change":
            fs = place_forms([q["run1"]] if q.get("run1") else [], run1) + place_forms([q["run2"]] if q.get("run2") else [], run2)
            row = min(fs, key=STRENGTH.get) if fs else None
            n["M"] += bool(fs) and all(f in ("cell", "fact") for f in fs)
        elif kind == "several":                          # 0149 (Cowork 18:57): every candidate that fits, each at its place
            sets = [(q[r]["values"] if isinstance(q.get(r), dict) else q.get(r), d) for r, d in (("run1", run1), ("run2", run2))] \
                if "run1" in q else [(q.get("values", []), run2)]
            fs = []
            for vals, d in sets:
                if vals is None:
                    continue
                fs += place_forms(vals, d)
                if len(vals) < 2:
                    problems.append(f"{qid}: several needs two or more candidates")
                shown = {norm(_forms(v)[0]) for v in vals if _forms(v)}
                if q.get("same") and len(shown) != 1:
                    problems.append(f"{qid}: same is true but the candidates' values differ")
                if not q.get("same") and len(shown) < 2:
                    problems.append(f"{qid}: same is false but the candidates hold one value")
            n["several"] += 1
            row = min(fs, key=STRENGTH.get) if fs else None
        elif kind == "absent":
            continue
        else:
            problems.append(f"{qid}: kind {kind!r}")
            continue
        if row and q.get("form") != row:
            problems.append(f"{qid}: the row's form is {row}, the set says {q.get('form')}")
    return {"rows": len(rows), "problems": problems, "also_at": also_at, **n}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("--firm", default=str(ROOT / "validation" / "firm_0139"))
    ap.add_argument("--also", action="store_true", help="for answer rows, every other place holding a form (F020's gap)")
    a = ap.parse_args(argv)
    raw = pathlib.Path(a.set).read_bytes()
    got = check(json.loads(raw), pathlib.Path(a.firm), also=a.also)
    for p in got["problems"]:
        print(p)
    for p in got["also_at"]:                             # for review, not a problem: twins and other files may hold it
        print("review:", p)
    print(json.dumps({"rows": got["rows"], "problems": len(got["problems"]), "also_at": len(got["also_at"]),
                      "N": got["N"], "M": got["M"],
                      "sha256": hashlib.sha256(raw).hexdigest()}))
    return 1 if got["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
