"""date_ask_wordings -- order 0181: seven everyday ways of asking a person's dates, read by a table of their own
(``CB_DATE_ASK_WORDINGS=1``; off: nothing here runs, the table is never built, and both callers are as before).

No everyday form read these seven, under any flag (0181's item 0, `validation/logs/count_0181_2026-12-30.json`), so
each went to the seat, which lost most of them (``no_plan``, a number, a plan the coverage check refused):

    « Quelle était / est la date de naissance de X ? »   « Quelle était / est la date de décès de X ? »
    « Quand est décédé / décédée X ? »                    « Quelle date de naissance donnes-tu pour X ? »
    "Do you know X's date of birth?"

On, each is read as the question it is, and goes the way an answered wording goes. No new route:

1. **The restate** (`AskLoop._ask`, where the everyday table's restate is read, when that table reads nothing):
   "What is the date of birth of X?", the seat never asked, the name and relation placed by `restate_place` under
   both placement flags. The date comes from the store alone.
2. **The tense** (`AskMemory._time_check`): the form's own filing, before any other reading. A noun's
   (`event_wordings.NOUN`) asks no tense. « Quand est décédé » asks the past, not the present that « est » would
   read. "Do you know" asks no tense, not the present that "do" would read.
3. **Its own table, not `everyday.everyday_forms()`:** 0173's talk route reads that table to decide whether a turn
   names something. So the talk and self routes do not move.
4. **A second-person subject is never taken** (0180's closed list): « … donnes-tu pour toi ? » and « … de ta mère ? »
   are Cubby's turn, as today.
5. **« d' » only before a vowel or a mute h, as French writes it** (Cowork, Q1). The everyday table's articles are
   unchanged.
6. **The typographic apostrophe (’) is read as the straight one,** in « d’ » and in "’s" (Cowork, 16:05), in this
   table only.

Wired: WIRED (``AskLoop._ask``'s restate line, ``AskMemory._time_check``'s tense).
"""
from __future__ import annotations

import os
import re

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED

NOUN = "noun"                                    # `event_wordings.NOUN`: a noun's filing asks no tense
_DE = ("de", "du", "de la", "de l'", "des", "d'")
# 0180's closed list of second-person words (Code A); "t'" is read as a prefix below
SECOND = frozenset("you your yours yourself tu te toi ton ta tes vous votre vos".split())
_VOWEL = re.compile(r"[aeiouyhàâäéèêëîïôöùûüœæ]", re.I)


def _fr(form: str) -> list[str]:
    """A French form with ``{de}`` before its slot, in every article, the elision included."""
    return [form.replace("{de} {S}", a + ("" if a.endswith("'") else " ") + "{S}") for a in _DE]


TABLE = {
    "date of birth": ("event", {NOUN: _fr("Quelle était la date de naissance {de} {S} ?")
                                + _fr("Quelle est la date de naissance {de} {S} ?")
                                + ["Quelle date de naissance donnes-tu pour {S} ?", "Do you know {S}'s date of birth?"]}),
    "date of death": ("event", {NOUN: _fr("Quelle était la date de décès {de} {S} ?")
                                + _fr("Quelle est la date de décès {de} {S} ?"),
                                "past": ["Quand est décédé {S} ?", "Quand est décédée {S} ?"]}),
}
_FORMS = None


def on() -> bool:
    return os.environ.get("CB_DATE_ASK_WORDINGS") == "1"


def _forms():
    global _FORMS
    if _FORMS is None:
        from .everyday import EverydayForms
        _FORMS = EverydayForms(TABLE)
    return _FORMS


def _taken(question: str, subject: str) -> bool:
    """Is this subject one the table takes? Not a second-person one, and not one « d' » stands before unless it
    starts with a vowel or an h."""
    s = subject.strip()
    if s.lower().startswith(("t'", "t’")) or s.lower().split()[0] in SECOND:
        return False
    return not (re.search(r"\bd['’]\s*" + re.escape(s), question) and not _VOWEL.match(s))


def parse(question: str) -> tuple[str, str, str] | None:
    """(the subject, the relation, the tense it is filed under), or None: off, no form, or a subject not taken."""
    if not on() or not question:
        return None
    q = question.replace("’", "'")
    p = _forms().parse(q)
    return p if p and _taken(q, p[0]) else None


def restate(question: str) -> tuple[str, str, str] | None:
    """(the question in the host's grammar, the relation, the seed), as `EverydayForms.restate` gives them, or None."""
    if parse(question) is None:
        return None
    return _forms().restate(question.replace("’", "'"))


def tense(question: str) -> str | None:
    """The tense the question's form is filed under, for the time check; None off or where no form reads it."""
    p = parse(question)
    return p[2] if p else None
