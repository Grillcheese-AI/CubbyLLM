"""cubbyllm/reasoning/fact_route.py -- order 0170 (``CB_FACT_ROUTE=1``, off by default): a question that asks a
property of a named subject goes to the ask path, whatever its frame, and a talk draft that only echoes such a
question's names is not sent.

Found in 0169's regression: "Could you give me X's place of birth?" was routed to talk as a question about Cubby
himself (``BrainRoute.needs_facts``' capability rule, "could you"), and "Tell me X's birthday." as small talk. The
450M's draft was the bare name, and every guard passed it (each name is in the user's words). Cowork's ruling (b),
13:10: the route, with (a) as its narrow guard, both behind this one flag.

- ``asks(text)`` -> ``(subject, property)`` or None. The text asks a question (a "?", or a "tell me / give me / could
  you tell me" opening, either language) whose end names a property the store knows of a named subject: "X's P", or
  "the P of X" (French "le / la / l' P de / d' X"). The property is a Wikidata label or alias the store's property
  table holds (EN and FR), or a noun of the ask path's own forms ("birthday"). The subject is a capitalised name that
  is not Cubby and not the speaker or the listener. A property that does not end the clause ("Nick's birthday is
  tomorrow") is not asked.
- ``echo(reply, text)``: ``asks(text)``, and the reply's words with the question's names taken out are none.

Off (the default), neither is called: the route and every talk draft are as before, bit for bit.

Wired: WIRED (``cubbyllm/brain_route.py`` ``needs_facts``; ``cubbyllm/speech/chat.py`` ``_guard``).
"""
from __future__ import annotations

import json
import os
import re

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED

FLAG = "CB_FACT_ROUTE"
WHY = "a property of a named subject"            # the route's reason, on the route's record
ECHO = "only the question's names (order 0170)"  # the guard's reason for a talk draft it does not send

_CAP = r"[A-ZÀ-ÖØ-Þ](?:[\w\-]|\.(?=\S))*"           # a dot inside a name ("J.R.R."), not the one ending it
_LINK = r"(?:de|da|do|dos|du|des|di|del|della|der|den|van|von|of|the|le|la|y|al|el|bin|ibn|e)"
NAME = rf"{_CAP}(?:\s+(?:{_LINK}\s+)*(?:{_CAP}|[IVX]+))*"
_END = r"\s*(?:please|s'il (?:te|vous) pla[iî]t)?\s*[?.!]*\s*$"
TAIL_NAME = re.compile(rf"(?:^|\s)({NAME})$")
WHOLE_NAME = re.compile(rf"({NAME}){_END}")
POSS = re.compile(r"'s\s+")                     # every "X's " of the text, each tried in turn
OF = re.compile(r"\s(?:of|de|du|des)\s+|\sd'")    # every "of X" / "de X" / "d'X"
PROP_END = re.compile(rf"([^?.!,;]+?){_END}")
ARTICLE = re.compile(r"\b(?:the|le|la|les)\s+|\bl'", re.I)
OPENING = re.compile(r"^\W*(?:please\s+)?(?:(?:can|could|would|will) you\s+(?:please\s+)?)?(?:tell|give|show|send) me\b|"
                     r"^\W*(?:dis|donne|montre)[- ]moi\b|^\W*(?:dites|donnez)[- ]moi\b|"
                     r"^\W*(?:peux|pourrais)[- ]tu me (?:dire|donner)\b|^\W*(?:pouvez|pourriez)[- ]vous me (?:dire|donner)\b",
                     re.I)
SELF = {"cubby", "you", "your", "yours", "i", "me", "my", "mine", "tu", "toi", "ton", "ta", "tes", "vous", "votre",
        "vos", "je", "moi", "mon", "ma", "mes"}
_ARTICLE = re.compile(r"^(?:(?:the|an|a|le|la|les|un|une|des)\s+|l')")   # a whole article: "language" keeps its "la"
_FORM_NOUN = re.compile(r"\{S\}'s ([a-z][a-z ]*?)[?.]|the ([a-z][a-z ]*?) of \{S\}")
WORD = re.compile(r"[^\W_]+(?:['-][^\W_]+)*", re.U)
_PROPS: set | None = None


def on() -> bool:
    return os.environ.get(FLAG) == "1"


def _norm(s: str) -> str:
    return _ARTICLE.sub("", " ".join(s.lower().replace("’", "'").split()))


def properties() -> set:
    """The property names the store knows: the property table's labels and aliases (EN, FR), and the nouns of the
    ask path's own forms ("{S}'s birthday", "the capital of {S}")."""
    global _PROPS
    if _PROPS is None:
        out: set = set()
        from ..sources.wikidata_aliases import PROPERTY_TABLE
        if PROPERTY_TABLE.exists():
            for p in json.loads(PROPERTY_TABLE.read_text(encoding="utf-8")).get("properties", {}).values():
                for lang in ("en", "fr"):
                    out.update(_norm(w) for w in [(p.get("label") or {}).get(lang)] +
                               list((p.get("aliases") or {}).get(lang) or []) if w)
        from .everyday import EVERYDAY
        from .question_forms import FORMS
        for table in (FORMS, EVERYDAY):
            for _kind, by_tense in table.values():
                for forms in by_tense.values():
                    out.update(_norm(g) for f in forms for m in _FORM_NOUN.finditer(f) for g in m.groups() if g)
        _PROPS = {p for p in out if p}
    return _PROPS


def _is_question(text: str) -> bool:
    return "?" in text or bool(OPENING.search(text))


def asks(text: str) -> tuple[str, str] | None:
    """(subject, property) when the text asks a property the store knows of a named subject; else None."""
    t = " ".join((text or "").replace("’", "'").split())
    if not t or not _is_question(t):
        return None
    for m in POSS.finditer(t):                           # "X's P" ending the clause
        subj, prop = TAIL_NAME.search(t[:m.start()]), PROP_END.fullmatch(t[m.end():])
        if subj and prop and _known(subj.group(1), prop.group(1)):
            return subj.group(1), _norm(prop.group(1))
    for m in OF.finditer(t):                             # "the P of X" ending the clause
        subj = WHOLE_NAME.fullmatch(t[m.end():])
        arts = list(ARTICLE.finditer(t[:m.start()]))
        if subj and arts and _known(subj.group(1), t[arts[-1].end():m.start()]):
            return subj.group(1), _norm(t[arts[-1].end():m.start()])
    return None


def _known(subj: str, prop: str) -> bool:
    return subj.split()[0].casefold() not in SELF and _norm(prop) in properties()


def names(text: str, subject: str | None = None) -> set:
    """The question's own names: the subject's words and every capitalised word of the question but its first."""
    fold = lambda w: re.sub(r"'s$", "", w.replace("’", "'")).casefold()
    out = {fold(w) for w in WORD.findall(subject or "")}
    return out | {fold(w) for i, w in enumerate(WORD.findall(text or "")) if i and w[:1].isupper()}


def echo(reply: str, text: str) -> bool:
    """A talk draft that, the question's names taken out, says nothing, to a question `asks` reads."""
    got = asks(text)
    if got is None or not (reply or "").strip():
        return False
    held = names(text, got[0])
    fold = lambda w: re.sub(r"'s$", "", w.replace("’", "'")).casefold()
    return not [w for w in WORD.findall(reply) if fold(w) not in held]
