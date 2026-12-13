"""cubby_serve/talk_turn.py -- order 0118: a `/turn` in the conversation's talk mode (``CB_TALK_MODE``; unset: the turn
as before, nothing here acts). The rules are `cubbyllm/speech/talk_mode.py`'s; this is where the server applies them.

- The user's switch phrase sets the conversation's mode (``chat.talk_mode``: the board's one chat, or an API session's,
  swapped in with its conversation by `api_sessions.swapped`); a turn that is only the phrase is answered with one line.
- The turn runs in its mode (``talk_mode.during``): in direct, the ask loop computes no paraphrase and the chat cuts its
  reply to one sentence.
- After it, in chatty, a fact turn whose paraphrase the guard kept says it: the host puts it in ``reply``, which the board
  speaks before ``answer`` (``dashboard/board/chat.js``), so the page does not choose. Every record gets ``talk_mode``.

Every ``/turn`` passes here, so the inner voice's thought (order 0132 step 3, ``CB_MONOLOGUE=1``) is added here too.

Wired: WIRED (`cubby_serve/post.py`'s `/turn`).
"""
from __future__ import annotations

from cubbyllm.speech import talk_mode

__wiring__ = "WIRED"


def run(brain, text: str, turn) -> dict:
    """``turn(text) -> rec``, in this conversation's mode; with ``CB_MONOLOGUE=1`` (order 0132 step 3) the turn's
    thought rides on it (``monologue``), written after the turn: the record is otherwise the same."""
    rec = _run(brain, text, turn)
    from cubbyllm.speech import monologue
    if monologue.on() and rec.get("kind") != "talk_mode":
        rec = aloud(brain, text, rec)
    return rec


def aloud(brain, text: str, rec: dict) -> dict:
    """The talk seat's thought on this turn, grounded (``cubbyllm.speech.monologue``); in think mode (0120) the route
    the seat proposed, from the harness's row. No seat, or no thought: the record as it was."""
    from cubbyllm.speech import monologue
    h = getattr(brain, "harness", None)
    row = (getattr(h, "turns", None) or {}).get(rec.get("turn_id"), {}).get("row") or {} if h is not None else {}
    proposal = list((row.get("think") or {}).get("items") or []) or None
    thought = monologue.think(monologue.seat(brain), text, rec, proposal)
    return dict(rec, monologue=thought) if thought else rec


def _run(brain, text: str, turn) -> dict:
    if not talk_mode.on():
        lean = talk_mode.lean(getattr(brain, "chat", None))   # order 0130 (CB_STRESS_BUDGET=1): stressed, direct
        if lean is None:
            return turn(text)
        with talk_mode.during(lean):
            return said(turn(text), lean)
    chat = getattr(brain, "chat", None)
    hit = talk_mode.switch(text)
    if hit is not None and chat is not None:
        chat.talk_mode = hit.mode
    mode = talk_mode.of(chat) if chat is not None else talk_mode.default()
    if hit is not None and hit.bare:
        return {"kind": "talk_mode", "question": text, "reply": talk_mode.confirm(hit.mode, hit.lang),
                "talk_mode": mode, "verified": False}
    with talk_mode.during(mode):
        rec = turn(text)
    return said(rec, mode)


def said(rec: dict, mode: str | None) -> dict:
    """What the turn says in its mode; the certified part of the record is never touched."""
    rec = dict(rec, talk_mode=mode)
    if mode == talk_mode.CHATTY and rec.get("prose") and not rec.get("reply"):
        rec["reply"] = rec["prose"]
    return rec


def reset(chat) -> None:
    """A new conversation (the board's chat cleared) starts in the default mode."""
    if chat is not None and getattr(chat, "talk_mode", None) is not None:
        chat.talk_mode = None


__all__ = ["aloud", "reset", "run", "said"]
