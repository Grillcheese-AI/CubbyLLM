"""cubbyllm/speech/talk_whole.py -- order 0171, rules a and b (``CB_TALK_WHOLE=1``; off by default, and off the talk
path is unchanged): a talk draft that carries a template slot, or says the question back, is not sent. The guard
(``CubbyChat._guard``) returns the reason, so the next candidate that passes is said, or the turn's "I'm not sure"
line. Every draft dropped here is noted on the chat (``chat.talk_dropped``: the draft and the reason) for the bench.

- **A slot (a):** a form in ``SLOTS``: "[word]", "{word}", "<word>", "$N", "%s", "___". The code's own templates
  are f-strings, so a slot in a draft is the model's text (order 0171's item 0: "[date]," 12 times). "$N" is the
  code's own slot form, the reasoning slot table's ``$E1``, ``$N2``, ``$R1``, ``$K1``, ``$S3`` (``reasoning/slots.py``),
  and nothing else: a dollar amount ("It costs $20.") or LaTeX ("$f(x)$") is not a slot (Cowork, 18:04: narrowed
  after the freeze).
- **An echo (b):** the draft, case, punctuation and spacing set aside, is the question or holds it, when the folded
  question has at least ``ECHO_MIN_WORDS`` words (a greeting said back, "Hi!" to "Hi", is a reply).
  A draft at least ``NEAR`` alike (``difflib`` on the folded text) is one too: "Pourrait-tu …" said back to
  "Pourrais-tu …" (Cowork, 16:28, (y)). Both numbers were set before the freeze, 0.85 after item 0's log rows were
  seen. An answer that repeats the question's words ("Le lieu de naissance de X est Sofia.", 0.70) is not one.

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
NEAR: float | None = 0.85
SLOTS = {
    "[word]": re.compile(r"\[[A-Za-zÀ-ÿ_][A-Za-zÀ-ÿ_ ]{0,30}\]"),
    "{word}": re.compile(r"\{[A-Za-z_][\w ]{0,30}\}|\{\d*\}"),
    "<word>": re.compile(r"<[A-Za-z_][\w ]{0,30}>"),
    "$N": re.compile(r"\$[EKNRS]\d+\b"),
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


def ratio(reply: str, question: str) -> float:
    """How alike the folded draft and question are (``difflib``), as each drop is logged."""
    return round(difflib.SequenceMatcher(None, fold(reply), fold(question)).ratio(), 3)


def why(chat, reply: str, question: str) -> str | None:
    """The reason the draft is not sent (noted on ``chat.talk_dropped`` with its ratio), or None."""
    w = SLOT if slot(reply) else ECHO if echo(reply, question) else None
    if w is not None:
        notes = getattr(chat, "talk_dropped", None)
        if notes is None:
            notes = chat.talk_dropped = []
        if not any(n["draft"] == reply for n in notes):
            notes.append({"draft": reply, "why": w, "slot": slot(reply), "ratio": ratio(reply, question)})
    return w


def new_turn(chat) -> None:
    """A talk turn begins: its notes start empty (called where its drafts are drawn)."""
    chat.talk_dropped = []
