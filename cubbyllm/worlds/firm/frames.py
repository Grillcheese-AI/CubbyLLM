"""Order 0139: the frames that read a firm's text into facts with their place (file, page, sentence).

A firm's files state most of their facts as ``label: value`` lines (a price list, a schedule, a minute's "Chair:").
Each such line is a fact: its subject is the label, its value what follows. A table's cell is the other kind of fact
(its row and its column's header). It is kept in ``cells`` by the index, not here. The answerer reads both. When two
files hold the same subject with different values, both are kept, and the reply shows both with their places (the
disagreement tier).

The value is kept as written; ``number()`` reads a figure out of it ("$1,450" -> 1450.0) so "1,450" and "1450" are
seen as the same and "1,450" and "1395" as different.

Wired: WIRED (``nightly.run`` hands ``read`` to the index; ``answer.py`` uses ``number``).
"""
from __future__ import annotations

import re

__wiring__ = "WIRED"

_COLON = re.compile(r"^(?:[-*•]\s+)?(?P<label>[^:]{2,80}?)\s*:\s+(?P<value>\S.*)$")
_NUM = re.compile(r"(?<![\w.])\d{1,3}(?:[ ,  ]\d{3})+(?:\.\d+)?(?!\d)|(?<![\w.])\d+(?:[.,]\d+)?(?!\d)")


def read(unit: str) -> list[tuple[str, str]]:
    """[(subject, value)] for a ``label: value`` line; a label of more than 10 words, or a value of more than 8,
    is prose with a colon in it, not a fact."""
    m = _COLON.match(unit.strip())
    if not m:
        return []
    label, value = m.group("label").strip(), m.group("value").strip().rstrip(".")
    if len(label.split()) > 10 or len(value.split()) > 8:
        return []
    return [(label, value)]


def number(text: str) -> float | None:
    """The first figure in ``text``: thousands written with a comma, a space or none; a decimal point or comma."""
    m = _NUM.search(text)
    if not m:
        return None
    s = re.sub(r"[   ]", "", m.group(0))
    s = s.replace(",", "") if re.search(r",\d{3}(?!\d)", s) else s.replace(",", ".")
    return float(s)
