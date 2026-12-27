"""cubbyllm/speech/talk_whole.py -- order 0171, rules a and b (``CB_TALK_WHOLE=1``; off by default, and off the talk
path is unchanged): a talk draft that carries a template slot, or says the question back, is not sent. The guard
(``CubbyChat._guard``) returns the reason, so the next candidate that passes is said, or the turn's "I'm not sure"
line. Every draft dropped here is noted on the chat (``chat.talk_dropped``: the draft and the reason) for the bench.

- **A slot (a):** a form in ``SLOTS``: "[word]", "{word}", "<word>", "$N" or "$name", "%s", "___". The code's own
  templates are f-strings, so a slot in a draft is the model's text (order 0171's item 0: "[date]," 12 times).
- **An echo (b):** the draft, case, punctuation and spacing set aside, is the question or holds it, when the folded
  question has at least ``ECHO_MIN_WORDS`` words (a greeting said back, "Hi!" to "Hi", is a reply).
  With ``NEAR`` set, a draft that is not an echo but is at least ``NEAR`` alike (``difflib``) is one too; it is None
  until Cowork rules on it (order 0171: "Pourrait-tu …" for "Pourrais-tu …").

Wired: WIRED (``cubbyllm/speech/chat.py`` ``_guard``; ``cubbyllm/speech/chat_draws.py`` resets the turn's notes).
"""
from __future__ import annotations

import difflib
import os
import re

__wiring__ = "WIRED"

FLAG = "CB_TALK_WHOLE"
SLOT = "a template slot (order 0171)"
ECHO = "the question said back (order 0171)"
ECHO_MIN_WORDS = 4
NEAR: float | None = None
SLOTS = {
    "[word]": re.compile(r"\[[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ_ ]{0,30}\]"),
    "{word}": re.compile(r"\{[A-Za-z_][\w ]{0,30}\}|\{\d*\}"),
    "<word>": re.compile(r"<[A-Za-z_][\w ]{0,30}>"),
    "$N": re.compile(r"\$\d+\b|\$[A-Za-z_]\w*"),
    "%s": re.compile(r"%[sd]\b"),
    "___": re.compile(r"_{3,}"),
}
_PUNCT = re.compile(r"[^\w]+", re.U)


def on() -> bool:
    return os.environ.get(FLAG, "0") == "1"


def fold(s: str) -> str:
    """Case, punctuation and spacing set aside (a curly apostrophe is a straight one, then punctuation)."""
    return " ".join(_PUNCT.sub(" ", (s or "").lower().replace("’", "'")).split())


def slot(reply: str) -> str | None:
    """The first slot form the draft carries, or None."""
    for name, rx in SLOTS.items():
        if rx.search(reply or ""):
            return name
    return None


def echo(reply: str, question: str, near: float | None = None) -> bool:
    """True when the draft says the question back (b); ``near`` (default ``NEAR``) adds the near echo."""
    r, q = fold(reply), fold(question)
    if not r or len(q.split()) < ECHO_MIN_WORDS:
        return False
    if q in r:
        return True
    near = NEAR if near is None else near
    return bool(near) and difflib.SequenceMatcher(None, r, q).ratio() >= near


def why(chat, reply: str, question: str) -> str | None:
    """The reason the draft is not sent (noted on ``chat.talk_dropped``), or None."""
    w = SLOT if slot(reply) else ECHO if echo(reply, question) else None
    if w is not None:
        notes = getattr(chat, "talk_dropped", None)
        if notes is None:
            notes = chat.talk_dropped = []
        if not any(n["draft"] == reply for n in notes):
            notes.append({"draft": reply, "why": w, "slot": slot(reply)})
    return w


def new_turn(chat) -> None:
    """A talk turn begins: its notes start empty (called where its drafts are drawn)."""
    chat.talk_dropped = []
