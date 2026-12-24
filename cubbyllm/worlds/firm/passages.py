"""cubbyllm/worlds/firm/passages.py -- a passage answers again, safely (order 0139, ``CB_FIRM_PASSAGES=1``).

Round 2's rule (``babc407``) let only ``label: value`` lines answer, which turned 51 right answers from passages into
"I don't know" to stop one wrong one (F002: a sentence on the question's topic that held neither what was asked nor
the question's verb). With the flag on (off by default; round 2's rule stays the default; Cowork, 2026-12-23), a
passage answers only when:
1. **The predicate is covered:** the sentence itself holds every content word of the question (by stem, EN and FR).
2. **One new span of the asked type:** the sentence holds exactly one span of the type asked (a quantity, a date, a
   time, a name or a role) that the question does not already hold.
3. **The places agree:** passages with different spans refuse; passages with one span answer from one place.
4. **The place is read again** (``check.holds``, its ``passage`` case): the sentence is still on the cited page.
5. **The reply** quotes the sentence with its file and page (``answer._reply``), never the span alone.

Wired: WIRED (``answer.answer`` and ``check.holds``).
"""
from __future__ import annotations

import os
import re

from . import words as W

__wiring__ = "WIRED"

FLAG = "CB_FIRM_PASSAGES"
_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}(?:er|st|nd|rd|th)?\s+[a-z]+\s+\d{4}\b|\b[a-z]+\s+\d{1,2},?\s+\d{4}\b|"
                   r"\b\d{1,2}(?:er|st|nd|rd|th)?\s+[a-z]+\b|\b[a-z]+\s+\d{4}\b|\b\d{4}\b")
_QTY = re.compile(r"(?:minus\s+|moins\s+|\$\s?)?\d+(?:[.,]\d+)?(?:\s?(?:%|\$|[a-z]+))?")
_TIME = re.compile(r"\b\d{1,2}(?::\d\d)?\s*(?:am|pm|h\b)|\bnoon\b|\bmidi\b|\b\d{1,2} ?h ?\d\d")


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


def covers(text: str, a: dict) -> bool:
    """Condition 1: every content word of the question in the sentence itself."""
    s = W.bag(text)
    return bool(a["content"]) and all(W.found(w, s) for w in a["content"])


def span(text: str, a: dict, qwords: set[str]) -> str | None:
    """Condition 2: the sentence's one span of the asked type that the question does not hold, or None (none, or
    several)."""
    t, want = W.fold(text), a["want"]
    if want == "who":
        names = re.findall(r"(?<=\s)(?:[A-ZÀ-Ý][\w'’-]+(?:\s+(?:de|du|la|le|van|von)?\s*[A-ZÀ-Ý][\w'’-]+)*)", " " + text)
        names = [n for n in names if not {W.stem(x) for x in W.tokens(n)} <= qwords
                 and not set(W.tokens(n)) & set(W.MONTHS)]
        roles = sorted({r for r in W.ROLES if W.found(W.stem(r), W.bag(text) - qwords)})
        found = list(dict.fromkeys(names)) + ([] if names else roles[:1] if len(roles) == 1 else roles)
    elif want == "date":
        found = [m for m in dict.fromkeys(x.strip() for x in _DATE.findall(t))
                 if any(ch.isdigit() for ch in m) and not {W.stem(x) for x in W.tokens(m)} <= qwords]
        found = [m for m in found if not any(m != o and m in o for o in found)]     # "6 january" inside the full date
    elif want == "time":
        found = list(dict.fromkeys(_TIME.findall(t)))
    elif want in ("number", "measure"):
        found = [m.strip() for m in _QTY.findall(t) if not {W.stem(x) for x in W.tokens(m)} <= qwords]
        found = list(dict.fromkeys(found))
    else:
        return None                                      # what the question asks is not a span: no passage answers it
    return found[0] if len(found) == 1 else None


def keep(p: dict, a: dict, qwords: set[str]) -> bool:
    """A passage the flag lets answer (conditions 1 and 2); its span is kept on it for condition 3."""
    if not on() or p.get("kind") != "passage" or not covers(p["text"], a):
        return False
    got = span(p["text"], a, qwords)
    if got is None:
        return False
    p["span"] = got
    return True


def agree(psg: list[dict]) -> list[dict]:
    """Facts first: when a fact answers, no passage stands beside it (round 3: r3-166 and r3-174, where a passage of a
    higher score displaced the fact holding a disagreement's second value). Then condition 3: passages with different
    spans refuse; with one span, one place answers (the first)."""
    if any(p.get("kind") == "fact" for p in psg):
        return [p for p in psg if p.get("kind") != "passage"]
    spans = {W.fold(p["span"]) for p in psg if p.get("kind") == "passage"}
    if len(spans) > 1:
        return []
    if spans:
        first = next(p for p in psg if p.get("kind") == "passage")
        return [p for p in psg if p.get("kind") != "passage"] + [first]
    return psg
