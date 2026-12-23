"""Order 0139, round 2: before a reply leaves, the place it cites is read again from the firm's folder.

``holds(idx, x)`` is True only when all of these hold, else the answer is "I don't know":
- the store knows the folder the nightly run read (``meta.root``);
- the file is still there and not retired, and its hash is the one the store recorded (a file changed since the
  nightly run is not quoted from the store);
- read again by the same reader, the cited cell (sheet and reference) holds the same shown value, or the cited
  page still has the cited ``label: value`` line, word for word, with the same value.

The store is never trusted alone: a value doctored in the store, or a file changed under it, refuses.
Wired: WIRED (``answer.answer`` calls ``holds`` on every place it would cite).
"""
from __future__ import annotations

from pathlib import Path

from . import frames, readers
from .index import units_of
from .nightly import digest

__wiring__ = "WIRED"


def holds(idx, x: dict) -> bool:
    root = idx.setting("root")
    row = idx.db.execute("SELECT hash FROM files WHERE id=? AND retired IS NULL AND skip IS NULL",
                         (x["file"],)).fetchone()
    if not root or not row:
        return False
    p = Path(root) / x["path"]
    try:
        raw = p.read_bytes()
    except OSError:
        return False
    if digest(raw) != row[0]:
        return False
    doc = readers.read(p, x["path"])
    if doc.skip:
        return False
    if x["kind"] == "cell":
        return _cell(doc, x["sheet"] or "", x["ref"]) == x["value"]
    if x["kind"] not in ("fact", "passage") or not doc.pages:
        return False
    if doc.paged:
        if not x["page"] or not 0 < x["page"] <= len(doc.pages):
            return False
        page = doc.pages[x["page"] - 1]
    else:
        page = doc.pages[0]
    if x["kind"] == "passage":                           # CB_FIRM_PASSAGES (passages.py): the sentence itself, still
        return any(t == x["text"] for _p, t in units_of(page))   # on the cited page
    said = frames.read(x["text"])
    return bool(said) and any(t == x["text"] and frames.read(t) == said for _p, t in units_of(page))


def _cell(doc, sheet: str, ref: str) -> str | None:
    for t in doc.tables:
        if (t.name or "") != sheet:
            continue
        for r, cells in t.rows:
            for c, v in cells:
                if f"{c}{r}" == ref:
                    return v
    return None
