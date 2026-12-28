"""cubby_serve/api_sessions.py -- what an API session keeps of its own on the one chat (order 0067, step 1, behind
``CB_API_ROLES=1``): its conversation, and the mood it shares with its company or user.

- **The conversation** (`CONVERSATION`): the chat's history (the last exchange in the seat's context, the replies a
  candidate is ranked against), the words its user has used (the appraisal's novelty), the last choice and rejection,
  the novelty this conversation has been bringing (order 0079's baseline, ``CB_MOOD_REGULATION=1``; order 0171
  found it shared: one session's turns moved how new another's first turn read), and the offer to look something up
  (order 0079, ``CB_ASK_COMMANDS=1``; order 0172 found it on the brain: one session's offer was taken by another
  session's yes). Order 0172 also moved four more here (Cowork, 2026-12-27 20:40):
  - the talk draws it has made, which seed the next draft with ``CB_TALK_SEED`` off (`_turns`);
  - a turn in it that read as high distress, ``CB_CHAT_CARE=1`` (`_care_high`). It is not in the mood, so that one
    person's distress never reaches a colleague's conversation through the company's shared mood;
  - the facts its spoken answers stood on, ``CB_TALK_FORMAT=2`` (`facts_kept`);
  - the video watched, ``CB_EYE=1`` (`watch`, `watch_lines`). No API session sees the owner's video lines; the
    owner's own chat, with no session, keeps them.
  Each session has its own: no turn sees another session's words (Cowork, 2026-11-13: "a leak between people").
- **The mood** (`MOOD`): the neurochemistry (the hormone ODE and its emotion), the user's state as read (`Afferent`),
  the hormones the turn reads, the last appraisal. Nick, 2026-11-13: "per company / user": a session of a company's
  member shares its company's mood; a signed-in caller without a company has their own; an anonymous session has
  its own. One company's or user's conversations never move another's mood. A turn without a session reads the
  chat's own mood and conversation, as before.

`swapped(chat, session, moods)` puts a session's conversation and mood into the chat for its turn and takes them
out after (the caller holds the turn lock). The chat's own come back as they were, including any it did not have. The stress budget (``CB_STRESS_BUDGET=1``, order 0130) reads the
session's chemistry from the start of its turn and none after it ends (order 0172: between turns it pointed at the
last turn's).

Wired: WIRED (`cubby_serve/rule_api.py`'s turns).
"""
from __future__ import annotations

from contextlib import contextmanager

from cubbyllm.speech.rule_book import RuleBook

__wiring__ = "WIRED"

CONVERSATION = ("history", "_seen_vocab", "last_choice", "last_rejection", "talk_mode",   # talk_mode: order 0118
                "_novelty_seen",                                                           # order 0171
                "lookup_offer", "_turns", "_care_high", "facts_kept", "watch", "watch_lines")   # order 0172
MOOD = ("chem", "afferent", "state", "signals")


def fresh() -> dict:
    return {"history": [], "_seen_vocab": set(), "last_choice": {}, "last_rejection": None, "talk_mode": None,
            "_novelty_seen": None, "lookup_offer": None, "_turns": 0, "_care_high": False, "facts_kept": [],
            "watch": None, "watch_lines": None}


_MISSING = object()                                             # an attribute the chat did not have before the turn


class Session:
    def __init__(self, owner, tenant) -> None:
        self.owner, self.tenant = owner, tenant
        self.conversation = RuleBook(prefix="conversation-rule")
        self.chat = fresh()                                     # this session's own conversation (CONVERSATION)


def mood_key(sid: str, s: Session) -> tuple:
    """Whose mood a session's turns move: its company's, else its user's, else its own."""
    if s.tenant:
        return ("company", s.tenant)
    return ("user", s.owner) if s.owner else ("session", sid)


def new_mood(chat) -> dict:
    """A mood as a new chat starts with it: the chat's own kinds, fresh."""
    return {"chem": type(chat.chem)(), "afferent": type(chat.afferent)(), "state": None, "signals": None}


@contextmanager
def swapped(chat, sid: str | None, s: Session | None, moods: dict):
    if chat is None or s is None:
        yield
        return
    keys = CONVERSATION + (MOOD if hasattr(chat, "chem") else ())
    saved = {k: getattr(chat, k, _MISSING) for k in keys}
    mk = mood_key(sid, s)
    mood = moods.get(mk) or (new_mood(chat) if hasattr(chat, "chem") else {})
    for k, v in list({**fresh(), **s.chat}.items()) + list(mood.items()):   # a key the session lacks starts fresh,
        setattr(chat, k, v)                                                   # never as the chat's own
    if hasattr(chat, "chem") and chat.state is None:
        chat.state = chat._hormones()                          # the hormones of a fresh ODE
    from cubbyllm.affect import stress_budget
    budget = stress_budget.on() and hasattr(chat, "chem")
    if budget:
        stress_budget.watch(chat.chem)                         # this session's chemistry, from its turn's start
    try:
        yield
    finally:
        if budget:
            stress_budget.watch(None)                          # and none after it: a turn cannot read the last one's
        s.chat = {k: getattr(chat, k, None) for k in CONVERSATION}
        if hasattr(chat, "chem"):
            moods[mk] = {k: getattr(chat, k, None) for k in MOOD}
        for k, v in saved.items():
            if v is _MISSING:
                if k in vars(chat):
                    delattr(chat, k)
            else:
                setattr(chat, k, v)


__all__ = ["CONVERSATION", "MOOD", "Session", "fresh", "mood_key", "swapped"]
