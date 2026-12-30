"""cubbyllm/speech/talk_echo.py -- order 0177 (``CB_TALK_NO_ECHO=1``): talk says something back, not the turn.

Item 0's count: the seat says the turn back (an echo) in 495 of 3,139 committed talk rows, and an echo in the
prompt's history breeds the next (5.5% with none among the 4 talk exchanges inline, 37% to 78% with one or more).
Cowork's ruling (2026-12-28 13:05), all three behind this one flag:

- **(a) the guard:** a draft that echoes the turn is not spoken (`why`, from `chat._guard`), at any length, by the
  scorer's own definitions (`kind`, = `validation/score_0171.talk_kind`'s): a turn of fewer than 4 folded words said
  back as it is ("Salut" for "Salut"), a turn of 4 or more held in the draft or 0.85 alike, a short turn 0.85 alike.
  Each draft dropped is noted on ``chat.talk_echo``.
- **(b) the history:** an exchange whose reply echoed its turn is kept out of the prompt's inline history (`kept`,
  from `ChatState.with_history`), so one echo written before the flag, or missed, does not breed the next.
- **(c) the redraws:** when every draft of a turn echoes, up to two more draws (`redraw`, from `chat_draws.draw`),
  seeded from the turn's own seed +1 and +2 (a batch; a draft at a time: +k times the draws, + its place), so a read
  is the same twice. They do not move the draw count, so the turns after keep their seeds. If every draft still
  echoes, the guard drops them all and the turn says Cubby's unsure line in the turn's language, as when every draft
  fails. Their number and time are noted.

``CB_TALK_NO_ECHO=1`` needs ``CB_TALK_ROUTE=1`` (which needs ``CB_FACT_ROUTE=1``), and is refused with 0171's
``CB_TALK_WHOLE=1``: the boot says so by name (`refuse_alone`), so no unmeasured state is turned on. Off, nothing
here runs and every reply is byte-identical.

Wired: WIRED (``cubbyllm/speech/chat.py`` ``_guard``; ``chat_state.with_history``; ``chat_draws.draw``;
``cubby_serve/cli.py`` refuses it alone at boot).
"""
from __future__ import annotations

import difflib
import os
import time

from .talk_whole import fold

__wiring__ = "WIRED"

FLAG = "CB_TALK_NO_ECHO"
WHY = "the turn said back (order 0177)"
ECHO_MIN_WORDS = 4               # score_0171: under it, only the turn as it is ("short echo") or 0.85 alike ("near")
NEAR = 0.85                      # score_0171 / count_0171: the near echo
REDRAWS = 2                      # Cowork, 13:05: up to two more draws, then the unsure line


def on() -> bool:
    return os.environ.get(FLAG) == "1"


def refuse_alone() -> None:
    """At boot: ``CB_TALK_NO_ECHO=1`` without ``CB_TALK_ROUTE=1``, or with ``CB_TALK_WHOLE=1``, is refused by name."""
    if not on():
        return
    from ..reasoning import talk_route
    from . import talk_whole
    if not talk_route.on():
        raise SystemExit("CB_TALK_NO_ECHO=1 without CB_TALK_ROUTE=1 is refused: it was built and read on 0173's talk "
                         "route (which needs CB_FACT_ROUTE=1), and alone it is unmeasured (order 0177)")
    if talk_whole.on():
        raise SystemExit("CB_TALK_NO_ECHO=1 with CB_TALK_WHOLE=1 is refused: the two guards were not read together "
                         "(order 0177)")


def kind(reply: str, turn: str) -> str | None:
    """"short echo", "echo" or "near echo" when the reply says the turn back, else None (score_0171's order)."""
    r, q = fold(reply), fold(turn)
    if not r or not q:
        return None
    short = len(q.split()) < ECHO_MIN_WORDS
    if short and r == q:
        return "short echo"
    alike = q in r
    near = not alike and difflib.SequenceMatcher(None, r, q).ratio() >= NEAR
    if not short and (alike or near):
        return "echo"
    return "near echo" if short and near else None


def new_turn(chat) -> None:
    """A talk turn begins: its notes start empty (called where its drafts are drawn)."""
    chat.talk_echo = {"dropped": [], "redraws": 0, "redraw_s": 0.0}


def _notes(chat) -> dict:
    notes = getattr(chat, "talk_echo", None)
    if notes is None:
        new_turn(chat)
        notes = chat.talk_echo
    return notes


def why(chat, reply: str, turn: str) -> str | None:
    """(a) The reason the draft is not sent (noted with its kind), or None."""
    k = kind(reply, turn)
    if k is None:
        return None
    dropped = _notes(chat)["dropped"]
    if not any(d["draft"] == reply for d in dropped):
        dropped.append({"draft": reply, "kind": k})
    return WHY


def kept(history: list) -> list:
    """(b) The exchanges whose reply does not echo its turn, in order."""
    return [h for h in history if kind(str(h.get("reply") or ""), str(h.get("user") or "")) is None]


def redraw(chat, pairs: list, turn: str, again) -> list:
    """(c) ``pairs`` [(draft, reached its cap)], or, when every draft echoes, ``again(k)``'s for k = 1, 2 until one
    does not (the last drawn otherwise)."""
    from ..emit.base import clean_reply
    notes = _notes(chat)
    t0 = time.perf_counter()
    k = 0
    while pairs and k < REDRAWS and all(kind(clean_reply(raw), turn) for raw, _ in pairs):
        k += 1
        pairs = again(k)
    notes["redraws"] = k
    notes["redraw_s"] = round(time.perf_counter() - t0, 3) if k else 0.0
    return pairs
