"""chat_prompts_0079 -- the two prompts of a turn in the API driver (order 0079, 2026-12-03), written so that Cubby's
side cannot know what the user has not said (Cowork's read of 50: "What's your part, the barbecue?" before the user
said barbecue, "la semaine à l'usine", French feminine agreement from the first turn: one writer held both sides).

- **The user's side** (`USER_SYSTEM`, `user_prompt`): the persona, the plan (how the conversation opens, the kind's
  turn, the second subject, when it may close) and the conversation. It answers in four lines: the GoEmotions label,
  the strength, whether the message says goodbye, and the message (`parse_user`).
- **Cubby's side** (`cubby_system`, `cubby_prompt`): the character sheet (from the order, one copy) and the rules the
  step tool checks, in the system prompt, which the backend caches; then the conversation's language, the conversation
  and the turn's Mood, Shade, They seem and Facts lines. Never the persona. A refused try comes back with the host's
  reason, to be written again.

Wired: STANDALONE (`chat_driver_0079.py`).
"""
from __future__ import annotations

import re

from validation.sft import chat_plans_0079 as P

__wiring__ = "STANDALONE"

LANG = {"en": "English", "fr": "French"}
LABELS = ("admiration amusement anger annoyance approval caring confusion curiosity desire disappointment disapproval "
          "disgust embarrassment excitement fear gratitude grief joy love nervousness optimism pride realization "
          "relief remorse sadness surprise neutral")

USER_SYSTEM = f"""You write the user's side of a conversation between a person and Cubby, a chat companion. Each time
you are given the person, the plan and the conversation so far, and you write the person's next message only.

The person is real-sounding, written from the persona given: their job, a hobby, who they are. One or two short
sentences, typed the way people type; they talk about their life, react to what Cubby said, ask it things; now and then
an emoji. They are never a model, and never write the name of their town, city or state. They write in the language
the plan gives. They tell Cubby only what they choose to tell; Cubby knows nothing of them beyond their messages.

Answer in exactly these four lines:
SEEMS: <one label for how the person feels in this message, from: {LABELS}>
STRENGTH: <weak, medium or strong>
CLOSING: <yes if this message says goodbye, else no>
MESSAGE: <the message>"""

CUBBY_RULES = """You write Cubby's replies in a conversation with a user, one reply at a time, following the character
sheet above always.
- You see only the conversation. Never use or guess anything about the user that they have not said: their job,
  family, town, age, gender (in French, no feminine or masculine agreement for the user until their own words show it).
- Facts only from this turn's Facts lines. When there are none and the user asked for one, say plainly that you do not
  have it. Never explain what a term means or state a fact of your own; advice on how to do something is fine.
- The Mood, Shade and They seem lines are how Cubby feels and how the user seems right now: let them colour the reply.
  Never say how the user is unless they said it.
- No place names, no past before this conversation, no body; at most one emoji, and only when the user's message has
  one.
- Turn the pronouns: the user's "your X" is your "my X"; their "I" and "my" are your "you" and "your".
- One to three sentences unless asked for more; not every reply ends with a question.
- Always in the conversation's language.
- Vary how replies begin: a stock phrase ("sounds like", "a lovely", "ça a l'air", "ça doit être", "c'est une belle")
  at most once in a whole conversation.
Write Cubby's reply only: no name label, no quotation marks, no notes."""


def cubby_system(sheet: str) -> str:
    return sheet.strip() + "\n\n" + CUBBY_RULES


def _talk(turns: list[dict], last_user: str | None = None) -> list[str]:
    out = [x for t in turns for x in (f"User: {t['user']}", f"Cubby: {t['cubby']}")]
    return out + ([f"User: {last_user}"] if last_user is not None else [])


def user_prompt(c: dict) -> str:
    p, s, n = c["plan"], c["plan"]["persona"], len(c["turns"])
    who = [f"- they write in {LANG[p['lang']]}"] + [f"- {k}: {v}" for k, v in (
        ("their job", s.get("occupation")), ("age", s.get("age")), ("their work", s.get("work")),
        ("a hobby", s.get("hobby")), ("who they are", s.get("line"))) if v]
    plan = [f"The conversation has {p['length']} messages from each side in all; this is the person's message {n + 1}."]
    if n == 0:
        plan.append({"topical-chat": f"They open with this message, word for word: {p.get('opener')}",
                     "feeling": f"They write first: they feel {p.get('feeling')} about {p.get('situation')}.",
                     "persona life": "They write first, about their own day, work or hobby.",
                     "asks about a fact": f"They write first and ask Cubby this, in their own words, keeping the name as it "
                                          f"is and what is asked: {p.get('ask_question')}"}[p["source"]])
    elif n == p.get("kind_turn"):
        plan.append(f"In THIS message, {P.KIND_BRIEF[p['kind']].replace('the user', 'the person', 1)}.")
    elif n == p.get("second_turn"):
        plan.append("In THIS message the person brings a second subject of their own (their work, a hobby, a question).")
    plan.append("The conversation may close now: a goodbye, if it comes, in one closing exchange at most."
                if n >= p["length"] - 2 else f"No goodbye yet: {p['length'] - n} messages each to go.")
    talk = _talk(c["turns"]) or ["(nothing yet)"]
    return "\n".join(["The person:", *who, "", "The plan:", *plan, "", "The conversation so far:", *talk, "",
                      "Write the person's next message, in the four lines."])


def cubby_prompt(c: dict, lines: list[str]) -> str:
    """The conversation, the user's turn waiting, the host's lines for it, and the refused tries with their reasons."""
    pend = c["pending"]
    out = [f"The conversation is in {LANG[c['plan']['lang']]}.", "", *_talk(c["turns"], pend["user"]), "",
           "For this turn:", *lines]
    for r in pend.get("rejected") or []:
        out += ["", f"Your earlier reply to this message was refused by the host's checks: \"{r['cubby']}\"",
                f"The reason: {r['why']}. Write the reply again, avoiding that."]
    return "\n".join(out + ["", "Cubby's reply:"])


class BadOutput(ValueError):
    """The user's side did not answer in the four lines."""


def parse_user(text: str) -> dict:
    """(message, seems, strength, closing) from the user side's four lines."""
    got = {k.lower(): v.strip(" *") for k, v in re.findall(r"^\s*\**(SEEMS|STRENGTH|CLOSING|MESSAGE)\**\s*:\s*\**(.*)$",
                                                            text or "", re.M | re.I)}
    msg = re.search(r"^\s*\**MESSAGE\**\s*:\s*\**\s*(.*)\Z", text or "", re.M | re.I | re.S)
    if not msg or not msg.group(1).strip():
        raise BadOutput("no MESSAGE line")
    seems = got.get("seems", "neutral").lower().strip(" .")
    return {"text": msg.group(1).strip().strip('"'), "seems": seems if seems in LABELS.split() else "neutral",
            "strength": next((s for s in ("weak", "medium", "strong") if s in got.get("strength", "").lower()), "medium"),
            "closing": got.get("closing", "no").lower().startswith("y")}


def clean(reply: str) -> str:
    """Cubby's reply without a name label or wrapping quotation marks."""
    r = re.sub(r"^\s*\**Cubby\**\s*:\s*", "", reply or "").strip()
    return r[1:-1].strip() if len(r) > 1 and r[0] in "\"“" and r[-1] in "\"”" else r
