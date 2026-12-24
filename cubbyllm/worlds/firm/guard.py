"""Order 0139, after round 2's read: three guards against the two kinds of wrong answer it found.

- **A measure is answered by a measure** (r2-158, "How long are the ... easements?" answered with a due date): when no
  header of a row names what a measure question asks, only a header that is itself a measure (a length, a duration,
  an area) may answer it; the date fallback stays for dates and the money fallback for sums.
- **A fact that repeats the question is not an answer** (r2-200, "after the one on 12 January" answered "Next meeting:
  12 January 2026"): as the cell tier already refuses a value the question holds, a ``label: value`` line whose value
  is all words of the question is not an answer.
- **A time word agrees with the cell's date** (round 3: r3-195): a question looking ahead ("new", "next", "does ...
  start") is not answered with a date before the firm's present (its latest dated file); one looking back ("former")
  not with a date after it (``time_agrees``).
- **The note the question names** ((c), Code A, 2026-12-23): "the meeting on 12 January" answers from the note dated
  that day, with or without the year; another dated note never answers for it (``named_note``).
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
    if not m or not label or _on(m.group(1), days_named(question)):     # named by its day, with or without the year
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


def days_named(question: str) -> set[str]:
    """The days a question names, as ``YYYY-MM-DD`` or, with no year, ``--MM-DD`` ("on 12 January", "le 5 janvier")."""
    q, out = W.fold(question), set(dates_named(question))
    for d, mon in re.findall(r"\b(\d{1,2})(?:er)? ([a-z]+)\b(?!,? \d{4})", q):
        if mon in _MONTHS:
            out.add(f"--{_MONTHS[mon]:02d}-{int(d):02d}")
    for mon, d in re.findall(r"\b([a-z]+) (\d{1,2})\b(?!,? \d{4})(?!\d)", q):
        if mon in _MONTHS:
            out.add(f"--{_MONTHS[mon]:02d}-{int(d):02d}")
    return out


def _on(day: str, named: set[str]) -> bool:
    return day in named or f"--{day[5:]}" in named


def named_note(cands: list[dict], question: str) -> list[dict]:
    """(c) The note the question names by its day: when it names a day and a candidate comes from a file dated that day
    (``YYYY-MM-DD`` in its name), only that file's facts answer; a candidate from a file dated another day is dropped
    (another meeting's note never answers for this one); undated files are left as they are."""
    named = days_named(question)
    if not named:
        return cands
    dated = [(c, _DATED.search(posixpath.basename(c["path"]))) for c in cands]
    on = [c for c, m in dated if m and _on(m.group(1), named)]
    if on:
        return on
    return [c for c, m in dated if not m]


AHEAD = re.compile(r"\b(?:new|next|upcoming|will|starts?\s+(?:on|in)|does\b.*\b(?:start|begin|join|arrive)|"
                   r"prochaine?s?|nouvel(?:le)?s?|nouveaux?|va\s+(?:commencer|arriver)|commencera|arrivera)\b", re.I)
BEHIND = re.compile(r"\b(?:former|previous|last|ancienne?s?|precedente?s?|dernier|derniere)\b", re.I)
_ISO = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def firm_today(idx) -> str | None:
    """The firm's own present: the latest date in a dated file's name (``YYYY-MM-DD``), or None."""
    days = [m.group(1) for (path,) in idx.db.execute("SELECT path FROM files WHERE retired IS NULL")
            for m in [_DATED.search(posixpath.basename(path))] if m]
    return max(days) if days else None


def time_agrees(idx, question: str, value, header: str | None = None) -> bool:
    """The cell tier's time check (round 3: r3-195, "When does our new field technician start?" answered with an
    existing technician's 2018 start date): a question looking ahead ("new", "next", "does ... start") is not answered
    with a date before the firm's present; one looking back ("former", "previous") not with a date after it. A cell
    whose own header carries the time word ("Next due", r3-062) is said as the file says it."""
    m = _ISO.search(str(value or ""))
    today = firm_today(idx) if m else None
    if not m or not today:
        return True
    q = W.fold(question)
    h = W.fold(header or "")
    if AHEAD.search(q) and m.group(1) < today:
        return bool(AHEAD.search(h))                     # the file sets that time itself ("Next due"): as it says
    if BEHIND.search(q) and not AHEAD.search(q) and m.group(1) > today:
        return bool(BEHIND.search(h))
    return True


__all__ = ["MEASURE_HEADS", "measure_head", "repeats", "superseded", "named_note", "days_named", "time_agrees"]
