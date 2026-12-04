"""cubbyllm/reasoning/web_route.py -- order 0093's route (``CB_WEB_REPORT=1``; off: nothing here is asked): which
questions go to the web's report path instead of the stores' walk.

A question goes there when
- it carries a recency cue: latest, news, recent, today, this week / month / year, announced, "just" before a past
  tense ("just launched"; "just war" is not a cue), or a date in the last 12 months (a month with or without its day,
  a month and this year or last, this year alone); "News" inside a name ("Fox News") is not a cue; or
- it asks to be told about something ("tell me about", "what is going on with", "what's the story with", "what is
  happening with") and the stores hold no item for its subject (``known``), or (``after_refusal``) the stores' plan
  for it was refused with no relation they hold.
Everything else takes today's path. The reason goes on the record (``route``).

Wired: WIRED (``AskLoop._ask`` asks ``route`` before the plan and ``after_refusal`` after a refusal, flag on).
"""
from __future__ import annotations

import datetime
import os
import re

__wiring__ = "WIRED"

MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december")
_MON = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
CUE = re.compile(r"\b(latest|recent(?:ly)?|today|tonight|this (?:week|month|year)|announce[ds]?|announcement)\b", re.I)
NEWS = re.compile(r"\bnews\b", re.I)
JUST = re.compile(r"\bjust (\w+ed|happened|said|won|lost|made|got|went|came|began|became|held|sold|bought|told|"
                  r"hit|set|built|ran|took|gave|broke|launched)\b", re.I)
DATE = re.compile(rf"(?:\b(?P<p>on|since|from|after|before|in|during|of|this|last|by|until) (?:the )?)?"
                  rf"(?:\b(?P<d1>\d{{1,2}})(?:st|nd|rd|th)? (?:of )?(?P<m1>{_MON})|\b(?P<m2>{_MON})\.?(?: (?P<d2>\d{{1,2}})(?:st|nd|rd|th)?)?)"
                  rf"(?:,? (?P<y>\d{{4}}))?\b|\b(?:in|of|during|since) (?P<y2>\d{{4}})\b", re.I)
TELL = re.compile(r"^(?:(?:can|could|would) you |please )?(?:tell me (?:more )?about|what(?:'s| is) going on with|"
                  r"what(?:'s| is) the story (?:with|behind)|what(?:'s| is) happening (?:with|to)|"
                  r"what(?:'s| is) up with)\s+(?P<s>.+?)[\s?.!]*$", re.I)
NO_RELATION = ("unknown_relation", "plan_does_not_cover_question", "no_plan", "profile_empty", "entity_unresolved",
               "retrieval_exhausted")


def on() -> bool:
    return os.environ.get("CB_WEB_REPORT", "") == "1"


def _month(name: str) -> int:
    n = name.lower()[:3]
    return next(i + 1 for i, m in enumerate(MONTHS) if m.startswith(n))


def recent_date(question: str, today: datetime.date | None = None) -> str | None:
    """The first date in the question that falls within the last 12 months (as written), else None. A month with no
    year is the last one of that name, so it always is, when a preposition says it is a date ("on November 28",
    "since March"; "the September 11 attacks" is a name); a year alone counts only when it is this year."""
    today = today or datetime.date.today()
    for m in DATE.finditer(question):
        y = m.group("y") or m.group("y2")
        mon = m.group("m1") or m.group("m2")
        if mon is None:                                     # a year alone
            if y and int(y) == today.year:
                return m.group(0).strip()
            continue
        if y is None and not m.group("p"):
            continue                                        # "the September 11 attacks", "the March on Rome": names
        if mon.lower() == "may" and not (m.group("d1") or m.group("d2") or y):
            continue                                        # "may" alone is a verb more often than a month
        if y is None:
            return m.group(0).strip()
        mi, yi = _month(mon), int(y)
        if (today.year - yi) * 12 + today.month - mi in range(0, 12):
            return m.group(0).strip()
    return None


def cue(question: str, today: datetime.date | None = None) -> str | None:
    """The recency cue the question carries ("latest", "news", "a date: November 28"), or None."""
    m = CUE.search(question)
    if m:
        return m.group(1).lower()
    for n in NEWS.finditer(question):
        before = question[:n.start()].split()
        if not (question[n.start()].isupper() and before and before[-1][:1].isupper()):   # "Fox News": a name
            return "news"
    m = JUST.search(question)
    if m:
        return m.group(0).lower()
    d = recent_date(question, today)
    return f"a date: {d}" if d else None


def tell_subject(question: str) -> str | None:
    """The subject of "tell me about X" (and its kin), or None."""
    m = TELL.match(" ".join(question.split()))
    return m.group("s").strip() if m else None


def route(question: str, known=None, today: datetime.date | None = None) -> dict | None:
    """``{"why", "recent", "subject"}`` when the question goes to the report path before any plan, else None.
    ``known(subject) -> bool``: whether the stores hold an item for the subject (None: they hold none)."""
    c = cue(question, today)
    s = tell_subject(question)
    if c:
        return {"why": f"recency cue: {c}", "recent": True, "subject": s}
    if s and not (known and known(s)):
        return {"why": "told about a subject the stores hold no item for", "recent": False, "subject": s}
    return None


def after_refusal(question: str, rec: dict) -> dict | None:
    """``{"why", "recent", "subject"}`` when a "tell me about" question's plan was refused with no relation the
    stores hold (``rec["reason"]``), else None."""
    s = tell_subject(question)
    if s and not rec.get("verified") and rec.get("reason") in NO_RELATION:
        return {"why": f"told about a subject, the plan refused: {rec['reason']}", "recent": False, "subject": s}
    return None
