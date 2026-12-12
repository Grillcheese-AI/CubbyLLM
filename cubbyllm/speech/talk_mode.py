"""cubbyllm/speech/talk_mode.py -- order 0118: two ways to talk, picked per conversation.

``CB_TALK_MODE=direct|chatty`` (unset by default: today, byte for byte, and nothing here acts) names a new
conversation's mode. The user's own words switch it for that conversation, matched here (the host), never by the model:
``switch`` finds the phrase ("just the answer", "be brief", "réponds juste", "sois bref" -> direct; "explain", "talk
more", "explique", "développe" -> chatty). "explain" and "explique" also raise the reply cap (``talk_cap.MORE``): one
phrase does both. A turn that is only the phrase gets one short line back (``confirm``).

- **direct**: a fact turn says the plain answer, and the talk seat is not called for it (``paraphrase_wanted`` is False:
  no paraphrase is computed); a turn with no facts gets the talk seat's reply cut to its first sentence, at most
  ``CAP`` tokens decoded (``one_sentence``, read by ``chat_draws.draw``).
- **chatty**: a fact turn whose paraphrase the guard kept is said as that paraphrase, the plain answer otherwise
  (the server puts it in ``reply``: ``cubby_serve/talk_turn.py``).

The mode is never a reason to certify or refuse: what the VM certified and what was refused are the same in all three.
The turn's mode rides in a context variable (``during``) so the ask loop and the chat read it without a new argument.

Wired: WIRED (``cubby_serve/talk_turn.py``; ``reasoning/ask_profile.py``, ``ask_dated.py``, ``ask_self.py``;
``speech/chat_draws.py``).
"""
from __future__ import annotations

import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from typing import NamedTuple

__wiring__ = "WIRED"

DIRECT, CHATTY = "direct", "chatty"
MODES = (DIRECT, CHATTY)
CAP = 32                                    # direct, no facts: at most this many tokens decoded

_NOW: ContextVar = ContextVar("cubby_talk_mode", default=None)

_DIRECT = re.compile(r"\b(?:(?:just|only) (?:give me |tell me |say )?the answers?|give me just the answers?|be (?:brief|"
                     r"short|concise)|keep it (?:short|brief)|no (?:need to )?explain(?:ing|ations?)?)\b|"
                     r"\b(?:r[ée]ponds?(?:-moi| moi)? (?:juste|seulement)|(?:juste|seulement) la r[ée]ponse|"
                     r"sois (?:bref|br[èe]ve|concise?)|soyez (?:bref|br[èe]ve|concise?)s?)\b", re.I)
_CHATTY = re.compile(r"\b(?:explain|talk more|say more|expli(?:que[sz]?|quer)|d[ée]velopp(?:e[sz]?|er))\b", re.I)
_FRENCH = re.compile(r"[àâçéèêëîïôûùüÿœ]|\b(?:r[ée]ponds?|juste|seulement|sois|soyez|expli|d[ée]velopp)", re.I)
_FILLER = re.compile(r"\b(?:please|pls|now|from now on|ok(?:ay)?|thanks?|thank you|can you|could you|would you|will you|"
                     r"you|me|and|so|then|just|more|a bit|s'il (?:te|vous) pla[iî]t|stp|svp|merci|d'accord|maintenant|d[ée]sormais|"
                     r"[àa] partir de maintenant|tu peux|peux-tu|pouvez-vous|vous pouvez|moi|et|alors|plus|un peu)\b", re.I)

LINES = {("en", DIRECT): "Okay, just the answer from now on.",
         ("en", CHATTY): "Okay, I'll say more from now on.",
         ("fr", DIRECT): "D'accord, juste la réponse désormais.",
         ("fr", CHATTY): "D'accord, j'en dirai plus désormais."}

_END = re.compile(r"[.!?…]+[\"'’”»)\]]*(?=\s|$)")


class Switch(NamedTuple):
    mode: str          # direct | chatty
    bare: bool         # the turn is only the phrase: confirm it, answer nothing else
    lang: str          # en | fr: the phrase's language


def default() -> str | None:
    """A new conversation's mode (``CB_TALK_MODE``); None when unset (or not a mode): today, and nothing here acts."""
    v = (os.environ.get("CB_TALK_MODE") or "").strip().lower()
    return v if v in MODES else None


def on() -> bool:
    return default() is not None


def of(chat) -> str | None:
    """This conversation's mode: the user's last switch, else the default; None when the flag is unset. A stressed
    Cubby leans direct (``lean``)."""
    if not on():
        return None
    got = getattr(chat, "talk_mode", None)
    return lean(chat) or (got if got in MODES else default())


def lean(chat) -> str | None:
    """Order 0130 (``CB_STRESS_BUDGET=1``): DIRECT while the SAM arm is at its lean, unless the user switched this
    conversation to chatty; None otherwise (and off). Read before the turn's own message moves the chemistry."""
    from ..affect import stress_budget
    if not stress_budget.on() or getattr(chat, "talk_mode", None) == CHATTY:
        return None
    return DIRECT if stress_budget.direct(getattr(chat, "chem", None)) else None


def switch(text: str) -> Switch | None:
    """The mode the user's words ask for, the later phrase winning when both are there; None when neither is."""
    t = text or ""
    direct = [(m.start(), DIRECT, m) for m in _DIRECT.finditer(t)]
    hits = direct + [(m.start(), CHATTY, m) for m in _CHATTY.finditer(t)      # "no need to explain" is direct's
                     if not any(d.start() <= m.start() < d.end() for _a, _k, d in direct)]
    if not hits:
        return None
    _at, mode, m = max(hits, key=lambda h: h[0])
    rest = t
    for _a, _mode, h in hits:
        rest = rest.replace(h.group(0), " ")
    rest = _FILLER.sub(" ", rest)
    bare = not re.search(r"\w", rest)
    return Switch(mode, bare, "fr" if _FRENCH.search(m.group(0)) else "en")


def confirm(mode: str, lang: str) -> str:
    return LINES[("fr" if lang == "fr" else "en", mode)]


@contextmanager
def during(mode: str | None):
    """The turn runs in ``mode`` (None: today)."""
    token = _NOW.set(mode)
    try:
        yield
    finally:
        _NOW.reset(token)


def now() -> str | None:
    return _NOW.get()


def paraphrase_wanted() -> bool:
    """False only in direct: the paraphrase is not said there, so it is not computed."""
    return _NOW.get() != DIRECT


def first_sentence(text: str) -> str | None:
    """The text up to its first sentence end (an end mark, its closing quote or bracket, then a space or the end);
    None when it holds none."""
    m = _END.search(text or "")
    return text[:m.end()].strip() or None if m else None


def one_sentence(pairs: list) -> list:
    """Direct, no facts: each draft cut to its first sentence. A draft with no sentence end is kept whole when it ended
    on its own, dropped when it reached the cap (it was cut, not ended)."""
    from ..emit.base import clean_reply
    out = []
    for raw, hit in pairs:
        text = clean_reply(raw)
        one = first_sentence(text)
        if one is None and (hit or not text.strip()):
            continue
        out.append((one or text.strip(), False))
    return out


__all__ = ["CAP", "CHATTY", "DIRECT", "MODES", "Switch", "confirm", "default", "during", "first_sentence", "now", "of",
           "on", "one_sentence", "paraphrase_wanted", "switch"]
