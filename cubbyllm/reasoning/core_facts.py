"""cubbyllm/reasoning/core_facts.py -- always-on local core-facts reflex and chooser grounding (order 0141).

All behaviours are flag-gated and OFF by default (off: every call path stays bit-identical to before):
- ``CB_CORE_FACTS=1``: on any casual chat turn mentioning a named entity or non-common concept, pre-fetch up to
  ``max_facts`` verified/profile facts from the local store (``ask_loop`` with ``fallbacks=[]`` — zero network/web —
  or a mounted ``FactStore`` skipping latent rows) and hand them to the talk seat as ``Facts:`` lines; also ground
  ``saying.specifics(user_text)``, ``turn_facts``, ``facts_kept``, and (on self-questions) ``cubby_record.lines()``
  so ``saying.rank`` does not penalize drafts for using backed names/numbers. Implies the two flags below.
- ``CB_FULL_RECORD_CTX=1``: self-questions (``about_cubby``) keep ``turns`` history, mood lines, and the full
  ``cubby_record.json`` block under ``CB_TALK_FORMAT=2``.
- ``CB_NO_QUESTION_BIAS=1``: suppress ``saying.social_reach``'s ``+0.25`` ``"?"`` bonus when the previous reply
  already ended with ``"?"``.

Wired: WIRED (``CubbyBrain._opinion_facts``, ``CubbyChat.candidates``, ``ChatState.talk_context``,
``cubby_record.is_about_cubby``, ``saying.rank``).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

_SELF_WORDS = frozenset({"cubby", "cubbyllm", "grl", "cubbyverse", "grillcheese"})
_CONNECTORS = frozenset({"of", "the", "de", "du", "des", "la", "le", "l'", "d'"})
_STOP = frozenset(
    "about above after again also always around back been before being both could did does doing down each "
    "even ever every feel feels felt from good great have having here into just keep know like little long "
    "look made make many maybe mean might more most much must need never nice next only other over really "
    "said same seem should show some still such sure take talk tell than that their them then there these "
    "they thing think this those time today tomorrow tonight very want well were what when where which while "
    "will with work would year years your yours yourself "
    "aussi avec bien comment dans encore etre faire fait mais meme merci moins nous parce peux plus pour "
    "pourquoi quand quel quelle quoi sans sont suis toujours tout tous tres votre vous".split()
)
_CAP_SPAN = re.compile(
    r"\b[A-ZÀ-Ý][\w'’\-]+"
    r"(?:\s+(?:of|the|de|du|des|la|le)\s+[A-ZÀ-Ý][\w'’\-]+|\s+[A-ZÀ-Ý][\w'’\-]+)*"
)
_WORD = re.compile(r"[A-Za-zÀ-ÿ][\w'’\-]*")


def on() -> bool:
    """``CB_CORE_FACTS=1``: always-on local core-facts reflex (off by default)."""
    return os.environ.get("CB_CORE_FACTS") == "1"


def full_record_on() -> bool:
    """``CB_FULL_RECORD_CTX=1`` (or ``CB_CORE_FACTS=1``): full self-record + history + mood on self-questions."""
    return os.environ.get("CB_FULL_RECORD_CTX") == "1" or on()


def no_question_bias_on() -> bool:
    """``CB_NO_QUESTION_BIAS=1`` (or ``CB_CORE_FACTS=1``): no ``+0.25`` question bonus after a ``?`` reply."""
    return os.environ.get("CB_NO_QUESTION_BIAS") == "1" or on()


def _dedupe(items: list[str], limit: int) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for raw in items:
        s = " ".join(str(raw).split()).strip(" \"“”«»'’.,;:!?")
        if not s:
            continue
        key = s.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(s)
        if len(out) >= limit:
            break
    return out


def subjects(user_text: str, max_n: int = 2) -> list[str]:
    """Extract up to ``max_n`` named-entity or non-common concept spans from a casual chat turn."""
    text = (user_text or "").strip()
    if not text:
        return []
    from ..speech import cubby_record
    from ..speech.identity import _GREETING_Q, asks_about_cubby
    from . import ask_opinion
    from .opener_view import common_words, opener_view

    if asks_about_cubby(text):
        return []
    if _GREETING_Q.search(text) and len(text.split()) <= 3:
        return []

    found: list[str] = []
    op = ask_opinion.subject(text)
    if op:
        found.append(op)

    everyday = cubby_record.EVERYDAY_CAPS
    common = common_words()
    view = opener_view(text, common)
    for m in _CAP_SPAN.finditer(view):
        span = m.group(0).strip()
        parts = [p for p in span.split() if p.lower() not in _CONNECTORS]
        if not parts:
            continue
        if len(parts) == 1 and (parts[0] in everyday or parts[0].lower() in _SELF_WORDS):
            continue
        if all(p.lower() in _SELF_WORDS for p in parts):
            continue
        found.append(span)

    found = _dedupe(found, max_n)
    if len(found) < max_n:
        covered = " ".join(found).lower()
        for m in _WORD.finditer(text):
            w = m.group(0).strip("'’-")
            low = w.lower()
            if len(w) < 4 or not w.isalpha():
                continue
            if low in common or low in _STOP or low in _SELF_WORDS or low in covered:
                continue
            if w in everyday:
                continue
            found.append(w)
            covered += " " + low
            if len(found) >= max_n:
                break
    return _dedupe(found, max_n)


def _store_facts(world, subj: str, limit: int) -> list[str]:
    """Read exact-subject verified facts from a mounted FactStore, skipping latent rows."""
    texts = getattr(world, "texts", None)
    if not texts:
        return []
    from .planner import normalize, parse_fact

    prov = getattr(world, "provenance", None) or {}
    want = normalize(subj)
    if not want:
        return []
    hits: list[str] = []
    for fact in texts:
        if "(latent)" in str(prov.get(fact, "")):
            continue
        parsed = parse_fact(fact)
        if parsed is None:
            continue
        if normalize(parsed.subj) == want:
            hits.append(fact)
            if len(hits) >= limit:
                break
    return hits


def populate(brain, user_text: str, max_facts: int = 6) -> bool:
    """Populate ``brain.chat.turn_facts`` from local stores only when ``CB_CORE_FACTS=1``.

    Returns True when this reflex handled the turn (caller should skip ``_opinion_facts``), False when off.
    """
    if not on():
        return False
    from ..emit import talk_format
    from ..speech.identity import guess_lang
    from . import ask_opinion

    brain.chat.turn_facts = None
    if not talk_format.on():
        return True
    subjs = subjects(user_text)
    if not subjs:
        return True

    lang = guess_lang(user_text)
    lines: list[str] = []
    loop = getattr(brain, "ask_loop", None)
    if loop is not None:
        saved, loop.fallbacks = getattr(loop, "fallbacks", []), []
        try:
            for subj in subjs:
                got = loop.ask(ask_opinion.question(subj, lang))
                lines.extend(ask_opinion.facts(got))
        finally:
            loop.fallbacks = saved
    else:
        world = (getattr(brain, "worlds", None) or {}).get("facts")
        if world is not None:
            for subj in subjs:
                lines.extend(_store_facts(world, subj, max_facts))

    unique: list[str] = []
    seen: set[str] = set()
    for line in lines:
        key = str(line).strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(str(line).strip())
        if len(unique) >= max_facts:
            break
    brain.chat.turn_facts = unique or None
    if hasattr(brain, "trace"):
        brain.trace("core facts", subjects=subjs, facts=len(unique))
    return True


def turn_grounded(chat, user_text: str) -> set[str]:
    """Specifics backed for ``saying.rank`` on this turn (empty when flags are off)."""
    if not on() and not full_record_on():
        return set()
    from ..affect import saying
    from ..speech import cubby_record
    from ..speech.identity import asks_about_cubby

    out: set[str] = set()
    about = asks_about_cubby(user_text or "")
    if on() and not about:
        out |= saying.specifics(user_text or "")
    if on():
        for src in (getattr(chat, "turn_facts", None) or (), getattr(chat, "facts_kept", None) or ()):
            for item in src:
                text = " ".join(str(x) for x in item) if isinstance(item, (list, tuple)) else str(item)
                out |= saying.specifics(text)
    if (on() or full_record_on()) and cubby_record.on() and about:
        for line in cubby_record.lines():
            out |= saying.specifics(line)
    return out


__all__ = ["full_record_on", "no_question_bias_on", "on", "populate", "subjects", "turn_grounded"]
