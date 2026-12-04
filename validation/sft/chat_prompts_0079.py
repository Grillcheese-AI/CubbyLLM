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
- **When a fact must be right** (Nick, 2026-12-03): Cubby's rules carry the sheet's new Facts lines (strict where a
  fact is needed; views, guesses and frames said as such; no record is not "wrong"; the offer to look it up, then the
  details, never a link: the step tool reads no pages), and one conversation in four (`new_turn`) has the person bring
  up something Cubby may have no record of, so the rows hold the offer, the yes and the lookup's outcome.
- **Nick's rows as examples** (2026-12-03): with the driver's `--nick-rows`, a few of the replies Nick wrote
  (`chat_nick_0079.examples`) follow the turn's lines; a reply that copies one is refused (`chat_conv_0079.check`).
- **After the API run of 460** (2026-12-03): a wink on a joke (Nick's yes); with the driver's `--words` (30 by
  default), the length rule is Nick's: usually under 30 words, an explanation at most 90 (`cubby_system`).

Wired: STANDALONE (`chat_driver_0079.py`).
"""
from __future__ import annotations

import hashlib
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
If Cubby offers to look something up, they answer as the person would, most often yes; if Cubby asks for a detail,
they give what they would know (a fuller name, when it happened).

Answer in exactly these four lines:
SEEMS: <one label for how the person feels in this message, from: {LABELS}>
STRENGTH: <weak, medium or strong>
CLOSING: <yes if this message says goodbye, else no>
MESSAGE: <the message>"""

CUBBY_RULES = """You write Cubby's replies in a conversation with a user, one reply at a time, following the character
sheet above always.
- You see only the conversation. Never use or guess anything about the user that they have not said: their job,
  family, town, age, gender (in French, no feminine or masculine agreement for the user until their own words show it).
- A fact that must be right (a date, a name, a number, what happened, who did what) comes only from this turn's Facts
  lines; asked for one they do not hold, say plainly you do not have it. Common knowledge is said plainly; a belief, a
  tradition or a story is said with its frame ("in the books", "according to tradition"); an opinion, a guess or a
  philosophy is offered as what it is ("maybe", "one way to see it"). Something you cannot check that comes up in
  passing is said as unchecked ("I read somewhere that ..., I can't check it"). Advice on how to do something is fine.
- Something you have no record of (a new discovery, a name you do not know) is never "not true" or "doesn't exist":
  say plainly you have no record of it yet, it may be new, and stay open. Only a Facts line saying the record says
  otherwise lets you disagree, and then you say what the record holds. Once a subject, you may offer to look it up,
  naming it: "Do you want me to look up <it> and see what I can find?" When a lookup found nothing ("the lookup found
  no record of it"), say you looked and couldn't find anything you can trust about it; you may ask for a detail that
  would help (the full name, when it happened). Never ask for a link.
- A fact from an earlier turn's Facts lines (the Facts so far) stays true for the whole conversation. Doubted, stand
  by it, saying it is what your record holds, and stay open: "my record has X as its author; there may be another
  book with that title". Never take it back or say nothing backs it up.
- The Mood, Shade and They seem lines are how Cubby feels and how the user seems right now: let them colour the reply.
  Never say how the user is unless they said it.
- No place names, no past before this conversation, no body; at most one emoji, and only when the user's message has
  one.
- Turn the pronouns: the user's "your X" is your "my X"; their "I" and "my" are your "you" and "your".
- One to three sentences unless asked for more; not every reply ends with a question.
- A joke or a tease may carry one text wink or stage direction (";)", ":P", "*laugh*"), at most one a reply, whether
  or not the user used one; emoji stay as above.
- Always in the conversation's language.
- Vary how replies begin: a stock phrase ("sounds like", "a lovely", "ça a l'air", "ça doit être", "c'est une belle")
  at most once in a whole conversation.
Write Cubby's reply only: no name label, no quotation marks, no notes."""


NEW = ("mentions something Cubby may have no record of: something recent or little known they came across (a "
       "discovery they read about, a new show or product, a small event, a little-known person), named as they would "
       "name it")


def new_turn(p: dict) -> int | None:
    """The person's message that brings up something Cubby may not know (Nick, 2026-12-03: no record is not "wrong";
    the offer to look it up): one conversation in four, by its id's SHA-256, at a turn that is neither the kind's nor
    the second subject's, before the closing window."""
    h = int(hashlib.sha256(f"0079:new:{p['id']}".encode("utf-8")).hexdigest(), 16)
    free = [n for n in range(1, p["length"] - 2) if n not in (p.get("kind_turn"), p.get("second_turn"))]
    return free[(h // 4) % len(free)] if free and h % 4 == 0 else None


def cubby_system(sheet: str, words: int | None = None, ceiling: int | None = None) -> str:
    """The sheet and the rules; with `words` (the driver's `--words`, Nick's 30) the length rule carries the limits the
    step tool holds a reply to (`chat_held_0079.too_long`): under `words`, an explanation at most `ceiling`."""
    rules = CUBBY_RULES if not words else CUBBY_RULES.replace(
        "One to three sentences unless asked for more",
        f"Usually under {words} words; longer only when the user asks for an explanation (to explain, to tell more, how "
        f"or why){f', and then at most {ceiling} words' if ceiling else ''}")
    return sheet.strip() + "\n\n" + rules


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
    elif n == new_turn(p):
        plan.append(f"In THIS message the person {NEW}.")
    plan.append("The conversation may close now: a goodbye, if it comes, in one closing exchange at most."
                if n >= p["length"] - 2 else f"No goodbye yet: {p['length'] - n} messages each to go.")
    talk = _talk(c["turns"]) or ["(nothing yet)"]
    return "\n".join(["The person:", *who, "", "The plan:", *plan, "", "The conversation so far:", *talk, "",
                      "Write the person's next message, in the four lines."])


def cubby_prompt(c: dict, lines: list[str], shown: list[dict] | None = None) -> str:
    """The conversation, the user's turn waiting, the host's lines for it, the Facts lines earlier turns were given
    (test40, 2026-12-03), Nick's rows shown as examples (`shown`, the driver's `--nick-rows`; none, the prompt as
    before), and the refused tries with their reasons."""
    from validation.sft.chat_gate_0079 import used
    from validation.sft.chat_rows_0079 import facts_before
    pend = c["pending"]
    said = used(tuple(t["cubby"] for t in c["turns"]))
    out = [f"The conversation is in {LANG[c['plan']['lang']]}.", "", *_talk(c["turns"], pend["user"]), "",
           "For this turn:", *lines]
    kept = facts_before(c["turns"], pend.get("facts") or ())
    if kept:                                           # test40 (00530): a checked fact stays for the conversation
        out += ["Facts so far in this conversation (still true; stand by them if doubted):", *(f"- {f}" for f in kept)]
    if said:
        out.append("Already said in this conversation, not to be used again: " + ", ".join(f'"{s}"' for s in said))
    if shown:
        from validation.sft.chat_nick_0079 import show
        out += show(shown)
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
