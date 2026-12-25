"""cubbyllm/reasoning/event_wordings.py -- order 0160 (CB_EVENT_WORDINGS=1): an event named as a noun asks no tense,
under any of its names; and the wordings 0159 left refused. Off, nothing here runs: every answer and every refusal is
as before (each function returns what it was handed, or False).

- **The forms** (`merge`, read by `everyday.everyday_forms`): the nine wordings of Cowork's ruling 5 (`FORMS_0160`),
  and the two birthday forms refiled from the present to `NOUN`, a noun's filing ("What is X's birthday?" names the
  event as a noun: its "is" is the noun's). These 11, no other.
- **The check reads the matched form's filing** with this flag alone (`statement_time.form_tense`), as 0159's rule a
  does under the tier's. `NOUN` asks no tense: `question_forms.time_check` reads only the present, the future and the
  past.
- **The noun rule by the table's names** (`noun`, read by `question_forms.noun_tense`): the question names the event
  by one of the relation's English names in the property table (its label and aliases) in "the N of X" or "X's N".
  The article or the possessive is required, so a verb among the names ("born in") is never read as a noun. No name
  is written here.
- **A person's name is not an auxiliary** (`not_names`, read by `question_forms.tense_of`): a word shaped like an
  English auxiliary is read in lower case, or as the question's first word ("Quel était le lieu de naissance de
  Mattie Do ?" asks no English present). Only in a question written with case (a lower-case word after its first):
  "WHERE WAS X BORN?" keeps its auxiliary.
- **The profile question's entity is a placed name's span** (`profile`, read by `ask.py`; with CB_PLACE_SUBJECT=1
  too, as the rule needs the placement): compared without a leading article in either language ("Où se trouve le
  Louvre ?": "le Louvre" placed, "Louvre" the profile's). Else the profile shape does not take the question
  ("Où est décédé X ?" took "décédé X").

Wired: WIRED (`everyday.everyday_forms`, `statement_time.form_tense`, `question_forms.tense_of` and `noun_tense`,
`ask.py`'s profile question).
"""
from __future__ import annotations

import json
import os
import re

__wiring__ = "WIRED"

NOUN = "noun"
_BIRTHDAY = ["What is {S}'s birthday?", "When is {S}'s birthday?"]
FORMS_0160 = {
    "place of birth": ("event", {"past": ["Dans quelle ville est né {S} ?", "Dans quelle ville est née {S} ?",
                                          "{S} est né où ?", "{S} est née où ?",
                                          "Où est-ce que {S} est né ?", "Où est-ce que {S} est née ?"],
                                 NOUN: ["Quelle est la ville natale de {S} ?", "What is {S}'s place of birth?"]}),
    "date of birth": ("event", {"past": ["En quelle année est né {S} ?", "En quelle année est née {S} ?"],
                                NOUN: ["What is {S}'s date of birth?"] + _BIRTHDAY}),
    "place of death": ("event", {"past": ["Où est décédé {S} ?", "Où est décédée {S} ?", "Where did {S} pass away?"]}),
}
REFILED = {"date of birth": ("present", _BIRTHDAY)}       # taken out of the present, filed under NOUN above
_AUX = re.compile(r"\b(?:will|shall|was|were|did|had|is|are|does|do|has|have)\b", re.I)
_WORD = re.compile(r"[\w']+")
_ARTICLE = re.compile(r"^(?:the|a|an|le|la|les|l|un|une|des)\s+")
_NAMES: dict | None = None


def on() -> bool:
    return os.environ.get("CB_EVENT_WORDINGS") == "1"


def merge(forms: dict) -> dict:
    """The forms table under the flag: the two birthday forms out of the present, the 11 forms in."""
    if not on():
        return forms
    from .everyday import _merge
    for rel, (tense, fs) in REFILED.items():
        have = forms.get(rel, ("event", {}))[1].get(tense, [])
        for f in fs:
            if f in have:
                have.remove(f)
    return _merge(forms, FORMS_0160)


def _names() -> dict:
    """normalized English label -> the relation's English names in the property table (label and aliases)."""
    global _NAMES
    if _NAMES is None:
        from ..sources.wikidata_aliases import PROPERTY_TABLE
        d = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8")) if PROPERTY_TABLE.exists() else {"properties": {}}
        from .planner import normalize
        out: dict = {}
        for prop in d["properties"].values():
            en = (prop.get("label") or {}).get("en")
            if en:
                out.setdefault(normalize(en), set()).update(
                    w.lower() for w in [en] + list((prop.get("aliases") or {}).get("en") or []) if w)
        _NAMES = out
    return _NAMES


def noun(question: str, relation: str) -> bool:
    """Does the question name `relation` as a noun by one of its names: "the N of X" or "X's N"? False off."""
    if not on() or not question or not relation:
        return False
    from .planner import normalize
    q = " ".join(question.lower().replace("’", "'").split())
    for w in _names().get(normalize(relation), ()):
        n = r"\s+".join(map(re.escape, w.split()))
        if re.search(rf"\bthe\s+{n}\s+of\b", q) or re.search(rf"'s\s+{n}\b", q):
            return True
    return False


def not_names(question: str) -> str:
    """The question with every capitalised auxiliary-shaped word after its first taken out (a name's word), when the
    question is written with case. Off, or with no such word, the question as handed."""
    if not on() or not question:
        return question
    words = list(_WORD.finditer(question))
    if not any(w.group(0).islower() for w in words[1:]):
        return question
    out = question
    for w in reversed(words[1:]):
        if _AUX.fullmatch(w.group(0)) and not w.group(0).islower():
            out = out[:w.start()] + " " + out[w.end():]
    return out


def _bare(text: str) -> str:
    from .planner import normalize
    return _ARTICLE.sub("", normalize(text or ""))


def profile(loop, question: str, pa):
    """The profile question `pa` = (kind, entity), kept when its entity is a placed name's span (both without a
    leading article); else None, and the question goes on to the seat. Off, or without the placement, `pa`."""
    from . import place_subject
    if not pa or not on() or not place_subject.on():
        return pa
    from .restate_place import _index
    index = _index(getattr(loop, "emitter", None))
    spans = index.spans(question) if index is not None else place_subject.place(question, [], None)
    return pa if _bare(pa[1]) in {_bare(s[0]) for s in spans} else None
