"""cubbyllm/reasoning/talk_route.py -- order 0173 (``CB_TALK_ROUTE=1``, off by default): small talk is talk.

The converse of 0170's rule, built on it: **``CB_TALK_ROUTE=1`` needs ``CB_FACT_ROUTE=1``**, and the boot refuses it
alone (`refuse_alone`; Cowork, 2026-12-28 09:39: three states, off, 0170 alone, or both). 0170 sends a turn that names
a subject and a property the store knows to ask; its frames stay its own, one implementation. This flag adds what is
new:
- at 0170's own two places (the "can you" rule and the last line), a property framed in any case, or read by the
  forms after an opening, goes to ask as 0170's does ("sais-tu qui a écrit les misérables ?", `framed`);
- the rules below, which read only a turn that names nothing, so a turn either flag sends to ask is never sent to
  talk by this one.

**What names something** (`names`):
- a subject the ask path's forms read (`Forms`, `EverydayForms`), on the turn or on the question after an opening
  ("do you know", "tu sais"), its subject not the speaker or Cubby;
- 0170's test (`fact_route.asks`);
- a frame of a property the store knows, in any case ("the capital of france", "france's capital", "le lieu de
  naissance de victor hugo"), its subject not a pronoun or the speaker's;
- a capitalised word that does not begin a sentence, other than "I" and "Cubby" ("Who founded My Chemical Romance?").

**The rules** (Cowork, 2026-12-28 09:16, ruled after item 0's count; written after its rows were seen):
1. **Retrieval needs a name** (`BrainRoute._route`, `retrieves`): residual small talk goes to ask on its world score
   only when it names something, or holds a wh-clause of the world ("do you know when victor hugo was born", no "?").
2. **About the person** (`whose` is "person": "my name", "mon nom", "what did I tell you?"): never the world store. The
   conversation keeps no facts of its own apart from the world's (0172's fork of the taught world holds both), so the
   turn is refused in its language (the brain's ``own`` cortex). **About Cubby** ("your name", "quel âge as-tu ?"):
   talk, about Cubby himself, as an identity question is.
3. **A question that names nothing** goes to talk when it speaks to Cubby or of the conversation (second person, or
   "we", "let's", the French "on") and asks nothing of the world. A question asks of the world when it opens with a
   wh-word, or holds a wh-clause that speaks of neither the person nor Cubby ("do you know when victor hugo was
   born?"). It stays in ask, as does a third-person yes/no question ("is the earth flat?").

The possessive is read as a determiner before a common noun ("my name"), not as the first word of a title ("My
Chemical Romance", "« Ma vie en rose »"). **Off:** nothing here is read; the route is as it was.

Wired: WIRED (`cubbyllm.brain_route.BrainRoute.needs_facts` and `_route`; `refuse_alone` by `cubby_serve.cli.boot`).
"""
from __future__ import annotations

import functools
import os
import re

__wiring__ = "WIRED"

WHY_PERSON = "about the person: never the world store"
WHY_TALK = "a question to Cubby that names nothing"
WHY_CUBBY = "about Cubby himself"
WHY_FRAMED = "a property of a subject, in a frame"

_POSS = re.compile(r"\b(my|mon|ma|mes|your|ton|ta|tes|votre|vos)\s+([^\W\d_])", re.I)
_MINE = {"my", "mon", "ma", "mes"}
_POSS_WORDS = _MINE | {"your", "ton", "ta", "tes", "votre", "vos"}
_I = re.compile(r"\bI\b")                                 # "I" in capitals only
_FIRST = re.compile(r"\b(?:me|my|mine|myself|je|moi|mon|ma|mes)\b|\b[jm]['’]", re.I)
_SECOND = re.compile(r"\b(?:you|your|yours|yourself|tu|toi|te|vous|ton|ta|tes|votre|vos)\b|\bt['’]|-(?:tu|vous)\b", re.I)
_WE = re.compile(r"\b(?:we|us|let['’]?s|nous)\b", re.I)
_ON = re.compile(r"\bon\b", re.I)                        # the French "on" (read only when the turn reads French)
_WH = re.compile(r"\b(?:who|whom|whose|what|which|when|where|why|how|qui|quoi|quel(?:le)?s?|quand|o[ùu]|pourquoi|"
                 r"comment|combien)\b", re.I)
_OPENS_WH = re.compile(r"^\W*(?:(?:and|so|but|et|alors|mais)\s+)?(?:who|whom|whose|what|which|when|where|why|how|qui|"
                       r"quoi|quel(?:le)?s?|quand|o[ùu]|pourquoi|comment|combien)\b|^\W*qu['’]", re.I)
_OPENING = re.compile(r"^\W*(?:(?:do|did) you (?:know|remember)|(?:can|could|would) you tell me|tell me|"
                      r"(?:est[- ]ce que )?tu (?:sais|te souviens)|sais[- ]tu|savez[- ]vous|dis[- ]moi)\s+(?:if\s+|si\s+)?",
                      re.I)
_CLAUSE_END = re.compile(r"[?.!,;:]")
_PRONOUN = {"i", "me", "you", "him", "her", "us", "them", "it", "this", "that", "moi", "toi", "lui", "elle", "nous",
            "vous", "eux", "ça", "cela", "ceci", "cubby"}
_WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
_CAP = re.compile(r"[A-ZÀ-ÖØ-Þ][\w'’-]*")


def on() -> bool:
    return os.environ.get("CB_TALK_ROUTE") == "1"


@functools.lru_cache(maxsize=1)
def _forms():
    from .everyday import EverydayForms
    from .question_forms import Forms
    return Forms(), EverydayForms()


def _own(entity: str, text: str) -> bool:
    """The forms' entity is the speaker's or Cubby's: a pronoun, or a possessive before a common noun."""
    w = _WORD.findall(entity or "")
    return (not w or entity.strip().casefold() in _PRONOUN
            or (w[0].casefold() in _POSS_WORDS and _possessive(text) is not None))


def _frame(text: str) -> bool:
    """A property the store knows, framed with a subject that is not a pronoun or the speaker's, in any case."""
    from . import fact_route
    known = fact_route.properties()
    for clause in _CLAUSE_END.split(text.replace("’", "'")):
        w = [x.casefold() for x in _WORD.findall(clause)]
        for i, x in enumerate(w):
            if x in ("of", "de", "du", "des") or x.startswith("d'"):
                rest = w[i + 1:] if not x.startswith("d'") else [x[2:]] + w[i + 1:]
                rest = [y for y in rest if y not in ("the", "le", "la", "les")]
                props = {" ".join(w[j:i]) for j in range(max(0, i - 3), i)}
                if rest and not any(_persons(" ".join(rest))) and not {*rest} & _PRONOUN and props & known:
                    return True                          # its subject holds no person ("la fête d'anniversaire de
            prev = w[i - 1] if i else ""                 # mon ami" is not a frame)
            if (x.endswith("'s") and i + 1 < len(w) and x[:-2] not in _PRONOUN and prev not in _POSS_WORDS):
                if {" ".join(w[i + 1:k]) for k in range(i + 2, min(len(w), i + 4) + 1)} & known:
                    return True
    return False


def _capitalised(text: str) -> bool:
    for m in _CAP.finditer(text):
        base = re.split(r"['’]", m.group(0))[0]
        before = text[:m.start()].rstrip()
        if before and before[-1] not in ".!?¿¡" and base not in ("I", "Cubby"):
            return True
    return False


@functools.lru_cache(maxsize=4096)
def framed(text: str) -> bool:
    """The turn asks a property of a subject that is not the speaker or Cubby: the forms read it (on the turn, or on
    the question after an opening), 0170's test does, or a property frame in any case does."""
    from . import fact_route
    t = text or ""
    asked = [t] + ([_OPENING.sub("", t, count=1)] if _OPENING.match(t) else [])
    for q in asked:
        for f in _forms():
            p = f.parse(q)
            if p and not _own(p[0], q):
                return True
    return fact_route.asks(t) is not None or _frame(t)


def names(text: str) -> bool:
    """The turn names something other than the speaker and Cubby: `framed`, or a capitalised word mid-sentence."""
    return framed(text) or _capitalised(text or "")


def _title_at(text: str, m) -> bool:
    """This possessive begins a title: after a quote, before a capital, or itself a capital mid-sentence."""
    before = text[:m.start()].rstrip()
    starts = not before or before[-1] in ".!?¿¡"
    quoted = bool(before) and before[-1] in "«\"“‘'"
    return quoted or m.group(2).isupper() or (m.group(1)[:1].isupper() and not starts)


def _possessive(text: str) -> str | None:
    for m in _POSS.finditer(text or ""):
        if not _title_at(text, m):
            return "person" if m.group(1).casefold() in _MINE else "cubby"
    return None


def _persons(clause: str) -> tuple[bool, bool]:
    """Does the clause speak of the person (first person), of Cubby (second)?"""
    return bool(_I.search(clause) or _FIRST.search(clause)), bool(_SECOND.search(clause))


def _world_wh(text: str) -> bool:
    """A wh-clause that speaks of neither the person nor Cubby ("when victor hugo was born", "what time it is")."""
    for m in _WH.finditer(text):
        clause = _CLAUSE_END.split(text[m.end():], maxsplit=1)[0]
        if not any(_persons(clause)):
            return True
    return False


def whose(text: str) -> str | None:
    """For a question that names nothing: "person", "cubby", "talk" (it speaks to Cubby or of the conversation), or
    None (it asks of the world: as before)."""
    t = text or ""
    got = _possessive(t)
    if got:
        return got
    if _world_wh(t):
        return None
    first, second = _persons(t)
    if _OPENS_WH.match(t):
        return "person" if first else "cubby" if second else None
    from ..speech import turn_lang
    we = bool(_WE.search(t)) or (bool(_ON.search(t)) and turn_lang.read(t) == "fr")
    return "talk" if second or we else "person" if first else None


def unnamed(text: str) -> str:
    """The turn with its names taken out (`turn_lang.names_out`: a capitalised word that does not begin it), for the
    casual and creative tests, which read the turn's own words: "Song Zuying" is not a song (rule 4, written after
    the count before the freeze sent "Dis-moi la date de naissance de Song Zuying." to talk)."""
    from ..speech.turn_lang import names_out
    return names_out(text)


def refuse_alone() -> None:
    """At boot: ``CB_TALK_ROUTE=1`` without ``CB_FACT_ROUTE=1`` is refused, by name. Alone, 0170's frames go to talk
    through the "can you" rule and the last line, and a fact question sent to talk is this order's first kill."""
    from . import fact_route
    if on() and not fact_route.on():
        raise SystemExit("CB_TALK_ROUTE=1 without CB_FACT_ROUTE=1 is refused: talk routing is built on 0170's fact "
                         "route, and alone it sends 0170's framed questions to talk (order 0173)")


def _asks_wh(text: str) -> bool:
    """The turn's ask is a wh-clause about the world, with or without its "?": it opens with the wh-word, or with "do
    you know", "tell me"... before it ("do you know when victor hugo was born"). A wh-clause inside a statement is not
    one ("I can't decide what to cook for dinner."; narrowed after the dry run, listed)."""
    t = text or ""
    m = _OPENING.match(t)
    rest = t[m.end():] if m else t
    return bool(_OPENS_WH.match(rest)) and _world_wh(rest)


def retrieves(text: str) -> bool:
    """Rule 1: residual small talk may go to ask on its world score (as before the flag) only when this holds."""
    return names(text) or _asks_wh(text)


def question(text: str) -> tuple[bool, str] | None:
    """`needs_facts`' verdict for a question under the flag, or None (as before)."""
    if names(text):
        return None
    w = whose(text)
    return None if w is None else (False, {"person": WHY_PERSON, "cubby": WHY_CUBBY, "talk": WHY_TALK}[w])


__all__ = ["WHY_CUBBY", "WHY_FRAMED", "WHY_PERSON", "WHY_TALK", "framed", "names", "on", "question", "refuse_alone",
           "retrieves", "whose"]
