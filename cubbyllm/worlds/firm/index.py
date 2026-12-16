"""Order 0139: a firm's passage index, 0012's ``BookIndex`` generalised to a firm's own files (SQLite, FTS5).

What books.py keeps a book by, this keeps a firm's file by: its path under the firm's root, its hash, its reader and the
reader's version, and its pages. Its text is kept as units: a sentence or a list line, with its page (None for TXT
and MD) and its paragraph. A table's row is a unit too (``header: value`` pairs, so the full-text search finds it), and
each of its cells is a row in ``cells`` with its sheet and reference. ``facts`` holds the ``label: value`` lines the
frames read (``frames.py``). books.py's ``paragraphs()`` is not reused: its floor drops lines under 40 characters,
and most of a policy's rules are shorter.

Incremental by hash: ``nightly.py`` adds a new or changed file and **retires** a changed or removed file's rows. It
sets ``files.retired`` and deletes nothing, so a search reads only the files not retired, and the record keeps what a
file said and when it stopped saying it. A skipped file is kept as well (``files.skip``), so it is not read again until
it changes. One transaction per file: a run cut short loses only the file it was on.

Wired: WIRED (``nightly.py`` writes it; ``answer.py`` reads it; both production).
"""
from __future__ import annotations

import datetime as _dt
import os
import re
import sqlite3
from pathlib import Path

__wiring__ = "WIRED"

SCHEMA = """
CREATE TABLE IF NOT EXISTS files(id INTEGER PRIMARY KEY, path TEXT NOT NULL, hash TEXT NOT NULL, kind TEXT,
  reader TEXT, size INTEGER, pages INTEGER, paged INTEGER, skip TEXT, added TEXT, retired TEXT);
CREATE INDEX IF NOT EXISTS files_path ON files(path);
CREATE TABLE IF NOT EXISTS units(id INTEGER PRIMARY KEY, file INTEGER NOT NULL, page INTEGER, para INTEGER,
  sheet TEXT, row INTEGER, text TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS units_file ON units(file);
CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(text, content='units', content_rowid='id',
  tokenize='unicode61 remove_diacritics 2');
CREATE TABLE IF NOT EXISTS cells(id INTEGER PRIMARY KEY, file INTEGER NOT NULL, sheet TEXT, ref TEXT, row INTEGER,
  header TEXT, value TEXT);
CREATE INDEX IF NOT EXISTS cells_row ON cells(file, sheet, row);
CREATE TABLE IF NOT EXISTS facts(id INTEGER PRIMARY KEY, file INTEGER NOT NULL, subject TEXT, value TEXT,
  page INTEGER, unit INTEGER);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
"""
_ABBR = "".join(rf"(?<!\b{a}\.)" for a in ("Mr", "Ms", "Mrs", "Dr", "St", "No", "vs", r"e\.g", r"i\.e", "Mme", "M"))
_SENT = re.compile(_ABBR + r"(?<=[.!?])\s+(?=[\"'«(]?[A-ZÀ-Ý0-9])")
_ITEM = re.compile(r"^\s*(?:[-*•]\s+|#+\s+|\d+[.)]\s+)")


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def units_of(text: str) -> list[tuple[int, str]]:
    """(paragraph, unit) for a page's text: blank-line paragraphs; a list line or a heading is a unit of its own,
    other lines of a paragraph are joined (a wrapped line); a paragraph is split at sentence ends."""
    out, para = [], 0
    for block in re.split(r"\n\s*\n", text):
        lines, cur = [], []
        for line in block.splitlines():
            if not line.strip():
                continue
            if _ITEM.match(line) or line.lstrip().startswith("#"):
                if cur:
                    lines.append(" ".join(cur))
                    cur = []
                lines.append(line.strip())
            else:
                cur.append(line.strip())
        if cur:
            lines.append(" ".join(cur))
        for line in lines:
            out += [(para, s.strip()) for s in _SENT.split(line) if s.strip()]
        para += 1 if lines else 0
    return out


class FirmIndex:
    """One firm's world: ``<store>/<name>.sqlite``, never inside the firm's own folder."""

    def __init__(self, path: str | os.PathLike):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(self.path), check_same_thread=False)
        self.db.executescript(SCHEMA)

    def close(self) -> None:
        self.db.close()

    def setting(self, k: str, default=None):
        row = self.db.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return default if row is None else row[0]

    def put(self, k: str, v: str) -> None:
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, v))

    def active(self) -> dict[str, tuple[int, str]]:
        """{path: (file id, hash)} for every file not retired (skipped ones included)."""
        return {p: (i, h) for i, p, h in self.db.execute("SELECT id, path, hash FROM files WHERE retired IS NULL")}

    def retire(self, file_id: int, when: str | None = None) -> None:
        with self.db:
            self.db.execute("UPDATE files SET retired=? WHERE id=?", (when or now(), file_id))

    def add(self, doc, digest: str, size: int, frames=None) -> int:
        """One file's rows, in one transaction; ``frames(unit) -> [(subject, value)]`` reads its facts."""
        with self.db:
            cur = self.db.execute(
                "INSERT INTO files(path, hash, kind, reader, size, pages, paged, skip, added) VALUES(?,?,?,?,?,?,?,?,?)",
                (doc.rel, digest, doc.kind, doc.reader, size, len(doc.pages) if doc.paged else None, int(doc.paged),
                 doc.skip, now()))
            fid = cur.lastrowid
            if doc.skip:
                return fid
            for n, page in enumerate(doc.pages, 1):
                for para, text in units_of(page):
                    uid = self._unit(fid, n if doc.paged else None, para, None, None, text)
                    for subject, value in (frames(text) if frames else ()):
                        self.db.execute("INSERT INTO facts(file, subject, value, page, unit) VALUES(?,?,?,?,?)",
                                        (fid, subject, value, n if doc.paged else None, uid))
            for t in doc.tables:
                if not t.rows:
                    continue
                head = dict(t.rows[0][1])
                for r, cells in t.rows[1:]:
                    self._unit(fid, None, None, t.name, r,
                               " | ".join(f"{head.get(c, c)}: {v}" for c, v in cells))
                    self.db.executemany("INSERT INTO cells(file, sheet, ref, row, header, value) VALUES(?,?,?,?,?,?)",
                                        [(fid, t.name, f"{c}{r}", r, head.get(c, ""), v) for c, v in cells])
            return fid

    def _unit(self, fid, page, para, sheet, row, text) -> int:
        uid = self.db.execute("INSERT INTO units(file, page, para, sheet, row, text) VALUES(?,?,?,?,?,?)",
                              (fid, page, para, sheet, row, text)).lastrowid
        self.db.execute("INSERT INTO fts(rowid, text) VALUES(?,?)", (uid, text))
        return uid

    def search(self, words: list[str], limit: int = 400) -> list[dict]:
        """Units of files not retired holding any of ``words`` (FTS5, prefix match), best first by bm25."""
        terms = {t for w in words for t in re.findall(r"\w+", w.lower()) if len(t) > 1 or t.isdigit()}
        q = " OR ".join(f'"{t}"*' if len(t) >= 4 else f'"{t}"' for t in sorted(terms))
        if not q:
            return []
        sql = ("SELECT u.id, u.file, f.path, u.page, u.para, u.sheet, u.row, u.text, f.paged FROM fts "
               "JOIN units u ON u.id = fts.rowid JOIN files f ON f.id = u.file "
               "WHERE fts MATCH ? AND f.retired IS NULL ORDER BY bm25(fts) LIMIT ?")
        keys = ("id", "file", "path", "page", "para", "sheet", "row", "text", "paged")
        return [dict(zip(keys, r)) for r in self.db.execute(sql, (q, limit))]

    def cells(self, file_id: int, sheet: str, row: int) -> list[dict]:
        sql = "SELECT ref, header, value FROM cells WHERE file=? AND sheet=? AND row=? ORDER BY id"
        return [dict(zip(("ref", "header", "value"), r)) for r in self.db.execute(sql, (file_id, sheet, row))]

    def facts(self) -> list[dict]:
        sql = ("SELECT x.subject, x.value, x.page, f.path, x.unit FROM facts x JOIN files f ON f.id = x.file "
               "WHERE f.retired IS NULL")
        return [dict(zip(("subject", "value", "page", "path", "unit"), r)) for r in self.db.execute(sql)]

    def first_unit(self, file_id: int) -> str:
        row = self.db.execute("SELECT text FROM units WHERE file=? ORDER BY id LIMIT 1", (file_id,)).fetchone()
        return row[0] if row else ""

    def vocabulary(self) -> dict[str, int]:
        """{word: number of files not retired that hold it} (the FTS5 vocabulary, read per document)."""
        self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS temp.vocab USING fts5vocab(main, fts, 'instance')")
        sql = ("SELECT v.term, COUNT(DISTINCT u.file) FROM temp.vocab v JOIN units u ON u.id = v.doc "
               "JOIN files f ON f.id = u.file WHERE f.retired IS NULL GROUP BY v.term")
        return dict(self.db.execute(sql))

    def stats(self) -> dict:
        q = lambda s: self.db.execute(s).fetchone()[0]                      # noqa: E731
        return {"files": q("SELECT COUNT(*) FROM files WHERE retired IS NULL AND skip IS NULL"),
                "skipped": q("SELECT COUNT(*) FROM files WHERE retired IS NULL AND skip IS NOT NULL"),
                "retired": q("SELECT COUNT(*) FROM files WHERE retired IS NOT NULL"),
                "pages": q("SELECT COALESCE(SUM(pages), 0) FROM files WHERE retired IS NULL"),
                "units": q("SELECT COUNT(*) FROM units"), "bytes": self.path.stat().st_size}
