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
  by one of the relation's English nouns in the property table in "the N of X" or "X's N". The table's names are
  split by the table itself (`split`): the event's nouns are the names that hold a word of their relation's own label
  or are its initials ("birthplace", "death date", "dob", "inception date"); a name is a noun when it holds a word of
  those (4 letters or more: "release date", "year"), else it is a verb ("born", "born in", "died", "killed in",
  "dead"), never read as a noun. **A verb after "'s" asks the present** (`contracted`): "Victor Hugo's born where?" has the
  "is" of "Where is X born?" (Cowork, 2026-12-25, 13:09). No name is written here.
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
_VOCAB: set | None = None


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
    """normalized English label -> (the label, the relation's English names in the property table: label and aliases)."""
    global _NAMES, _VOCAB
    if _NAMES is None:
        from ..sources.wikidata_aliases import PROPERTY_TABLE
        d = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8")) if PROPERTY_TABLE.exists() else {"properties": {}}
        from .planner import normalize
        out: dict = {}
        for prop in d["properties"].values():
            en = (prop.get("label") or {}).get("en")
            if en:
                out.setdefault(normalize(en), (en.lower(), set()))[1].update(
                    w.lower() for w in [en] + list((prop.get("aliases") or {}).get("en") or []) if w)
        _NAMES, _VOCAB = out, None
    return _NAMES


def _own(relation: str) -> tuple:
    """(the names that hold a word of the relation's own label or are its initials, all its English names)."""
    from .planner import normalize
    label, names = _names().get(normalize(relation or ""), ("", set()))
    words = re.findall(r"[a-z]+", label)
    initials, stems = "".join(w[0] for w in words), [w for w in words if len(w) > 3]
    return {n for n in names if n.replace(" ", "") == initials or any(w in n for w in stems)}, names


def _vocab() -> set:
    """The event's noun words: the words of 4 letters or more of every event relation's own nouns (`_own`)."""
    global _VOCAB
    _names()
    if _VOCAB is None:
        from .question_forms import FORMS
        _VOCAB = {w for rel, (kind, _f) in FORMS.items() if kind == "event" for n in _own(rel)[0]
                  for w in re.findall(r"[a-z]+", n) if len(w) > 3}
    return _VOCAB


def split(relation: str) -> tuple:
    """(nouns, verbs): the relation's English names split by the table itself. A noun is one of its own nouns or holds
    an event's noun word (`_vocab`); every other name is a verb."""
    own, names = _own(relation)
    nouns = own | {n for n in names if any(w in n for w in _vocab())}
    return nouns, names - nouns


def _plain(question: str) -> str:
    return " ".join(question.lower().replace("’", "'").split())


def _rx(name: str) -> str:
    return r"\s+".join(map(re.escape, name.split()))


def noun(question: str, relation: str) -> bool:
    """Does the question name `relation` as a noun by one of its nouns: "the N of X" or "X's N"? False off."""
    if not on() or not question or not relation:
        return False
    q = _plain(question)
    return any(re.search(rf"\bthe\s+{_rx(w)}\s+of\b", q) or re.search(rf"'s\s+{_rx(w)}\b", q)
               for w in split(relation)[0])


def contracted(question: str, relation: str) -> bool:
    """Does an "'s" stand before one of the relation's verbs ("Victor Hugo's born where?")? It is "is" then, and the
    question asks the event's own verb in the present. False off."""
    if not on() or not question or not relation:
        return False
    q = _plain(question)
    return any(re.search(rf"'s\s+{_rx(w)}\b", q) for w in split(relation)[1])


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
