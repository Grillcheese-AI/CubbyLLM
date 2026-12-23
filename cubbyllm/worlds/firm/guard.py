"""Order 0139, after round 2's read: three guards against the two kinds of wrong answer it found.

- **A measure is answered by a measure** (r2-158, "How long are the ... easements?" answered with a due date): when no
  header of a row names what a measure question asks, only a header that is itself a measure (a length, a duration,
  an area) may answer it; the date fallback stays for dates and the money fallback for sums.
- **A fact that repeats the question is not an answer** (r2-200, "after the one on 12 January" answered "Next meeting:
  12 January 2026"): as the cell tier already refuses a value the question holds, a ``label: value`` line whose value
  is all words of the question is not an answer.
- **A newer note wins on the same matter** (r2-200): a fact from a dated file (``YYYY-MM-DD`` in its name) is set aside
  when a newer dated file in the same folder carries a line with the same label; the answer, if any, is then the
  newer one's, and the old one is never spoken in its place.

Wired: WIRED (``answer.answer`` and ``answer._cells`` call them).
"""
from __future__ import annotations

import posixpath
import re

from . import frames
from . import words as W

__wiring__ = "WIRED"

MEASURE_HEADS = set(W.TYPES["length"].split()) | set(
    "duration term period days weeks months years area surface hectares acres metres meters km kilometres miles feet "
    "duree periode jours semaines mois ans annees superficie metres kilometres".split())
_DATED = re.compile(r"(\d{4}-\d{2}-\d{2})")


def measure_head(header: str) -> bool:
    return bool(W.bag(header) & {W.stem(w) for w in MEASURE_HEADS})


def repeats(text: str, qwords: set[str]) -> bool:
    """A ``label: value`` line whose value the question already holds, word for word."""
    f = frames.read(text)
    if not f:
        return False
    value = W.bag(f[0][1])
    return bool(value) and value <= qwords


def _label(text: str) -> str:
    f = frames.read(text)
    return W.fold(f[0][0]).strip() if f else ""


_MONTHS = {m: i % 12 + 1 for i, m in enumerate(W.MONTHS[:24])}


def dates_named(question: str) -> set[str]:
    """The ISO dates a question names: 2026-01-12, 12 January 2026, January 12, 2026, 12 janvier 2026."""
    q, out = W.fold(question), set(re.findall(r"\b(\d{4}-\d{2}-\d{2})\b", question))
    for d, mon, y in re.findall(r"\b(\d{1,2})(?:er)? ([a-z]+),? (\d{4})\b", q):
        if mon in _MONTHS:
            out.add(f"{y}-{_MONTHS[mon]:02d}-{int(d):02d}")
    for mon, d, y in re.findall(r"\b([a-z]+) (\d{1,2}),? (\d{4})\b", q):
        if mon in _MONTHS:
            out.add(f"{y}-{_MONTHS[mon]:02d}-{int(d):02d}")
    return out


def superseded(idx, c: dict, question: str = "") -> bool:
    """A fact from a dated file, when a newer dated file of the same folder has a line with the same label, unless
    the question names this file's own date (then it asks about that note: "the meeting on 5 January")."""
    m, label = _DATED.search(posixpath.basename(c["path"])), _label(c["text"])
    if not m or not label or m.group(1) in dates_named(question):
        return False
    folder = posixpath.dirname(c["path"])
    rows = idx.db.execute("SELECT id, path FROM files WHERE retired IS NULL AND skip IS NULL").fetchall()
    for fid, path in rows:
        n = _DATED.search(posixpath.basename(path))
        if posixpath.dirname(path) != folder or not n or n.group(1) <= m.group(1):
            continue
        for (text,) in idx.db.execute("SELECT text FROM units WHERE file=? AND sheet IS NULL", (fid,)):
            if _label(text) == label:
                return True
    return False


__all__ = ["MEASURE_HEADS", "measure_head", "repeats", "superseded"]
