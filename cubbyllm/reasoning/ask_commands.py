"""cubbyllm/reasoning/ask_commands.py -- a request written as a command goes to the lookup (order 0079, item 7:
``CB_ASK_COMMANDS=1``, off by default; read by `brain_route.BrainRoute.needs_facts` and by `AskLoop.ask`).

"lookup marie curie then tell me the discoveries" went to chat on the board (2026-11-27) and got "I'm in, sweetie."
With the flag on, a turn that asks Cubby to look up, find, search or tell it about a subject needs facts (the router),
and the ask loop is asked about that subject (`restate`): "What are the discoveries of marie curie?", "What is the
capital of peru?". Marie Curie's discoveries are stored the other way round (radium's discoverer is her), so the loop
refuses that one today, which is the honest answer until 0081's reverse lookup (Nick's call). A subject that is the
user or Cubby ("tell me about your day", "tell me about yourself") or a pronoun ("tell me about it") is not a command.

Two wordings the loop could not read, from the final run's fact turns (Cowork's read of 50, 2026-11-28), restated
under the same flag: a question behind a preamble ("Random one for you: when was Mirza Fatali Akhundov born?" ->
"When was Mirza Fatali Akhundov born?", `_question`), and French in inverted order ("Quand Louis Marx est-il né ?" ->
"Quand est né Louis Marx ?", "Quand est-ce que X est né ?" too, `_fr_order`). Both came back empty though the bare
question verifies.

The offer to look it up (Nick, 2026-12-03), under the same flag: with no record, Cubby may ask "Do you want me to look
it up and see what I can find?"; the router keeps the offer's subject (`pending`: named in the offer, else the user's
longest name) and a yes ("yes", "sure", "oui", "vas-y") goes to the lookup with it (`answer_to`). After an offered
lookup that found nothing, Cubby may ask for more details; a name in the user's answer is looked up again.

Asking after a named thing (Nick's writing cards, 2026-12-03), under the same flag: "Have you heard of X?", "Que
sais-tu sur X ?", "Tu connais X ?", "Tu as entendu parler de X ?" went "about Cubby himself" or to chat; when what is
asked after holds a name (a capital), the loop is asked "What is X?" ("C'est quoi X ?"). "Have you heard of me?",
"tu connais la cuisine thaï ?" stay as they were.

Wired: WIRED (`brain_route.BrainRoute.needs_facts` and `route`, `brain.CubbyBrain.turn`, `AskLoop.ask`).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

_CMD = re.compile(r"^\W*(?:(?:can|could|would|will) you\s+|please\s+|pls\s+)?(?:look\s*up|find(?: out about)?|"
                  r"search(?: for| up)?|google|tell me about|recherche|cherche|trouve|parle[- ]moi d[eu']\s*)\s*"
                  r"(?P<rest>.+)$", re.I)
# a question asked inside "do you know ...": "hey do you know who Howard K Smith is? my teacher mentioned him" went
# "about Cubby himself" and never reached the loop (0079's batch, 2026-11-28); "what do you know about X" too
_EMBED = re.compile(r"^\W*(?:hey|so|ok|okay|and|say|dis|alors)?[\s,]*(?:do you know|can you tell me|could you tell me|"
                    r"do you happen to know|tu sais|sais[- ]tu|savez[- ]vous|est[- ]ce que tu sais)\s+(?P<q>(?:who|what|when|"
                    r"where|which|how many|how much|how old|qui|quand|o[ùu]|quel\w*|combien)\b(?!,)[^?]*)", re.I)
_ABOUT = re.compile(r"^\W*(?:hey|so)?[\s,]*what do you know about\s+(?P<s>[^?]+)", re.I)
# asking after a named thing: "have you heard of X", "que sais-tu sur X", "tu connais X ?" went "about Cubby himself"
# or to chat (Nick's cards, 2026-12-03); a lookup when what is asked after holds a name
_HEARD = re.compile(r"^\W*(?:hey|so|ok|dis|alors)?[\s,]*(?:(?:have|did) you (?:ever )?hear(?:d)? (?:of|about)|"
                    r"(?:do you )?know anything about|(?P<fr>(?:est[- ]ce que )?tu connais|connais[- ]tu|"
                    r"que sais[- ]tu (?:sur|de)|qu['’]est[- ]ce que tu (?:sais|as) sur|tu (?:sais|as) quoi sur|"
                    r"tu as (?:d[ée]j[àa] )?entendu parler d(?:e|u|es|['’])))\s*(?P<s>[^?]+)", re.I)
_TAIL_VERB = re.compile(r"^(?P<wh>\w+(?:\s+(?:many|much|old)\s+\w+)?)\s+(?P<rest>.+?)\s+(?P<v>is|was|are|were|est|était)"
                        r"(?:\s+(?P<tail>\w+(?:\s+\w+)?))?$", re.I)   # "when X was born" -> "When was X born?"


def _embedded(text: str) -> str | None:
    """The question inside "do you know who X is", put back in question order ("Who is X?"), unless it is about
    Cubby ("do you know who made you?")."""
    m = _ABOUT.match(text or "")
    if m and not _NOT.match(m.group("s").strip()):
        return f"What is {m.group('s').strip().rstrip('.!')}?"
    m = _HEARD.match(text or "")
    s = m.group("s").strip().rstrip(" .!…") if m else ""
    # "know anything about how the Ryukyuan kings were buried": a question about a matter, not a named thing (run460)
    if s and not _NOT.match(s) and re.search(r"[A-ZÀ-Ý]", s) and not _HOW.match(s):
        return f"C'est quoi {s} ?" if m.group("fr") else f"What is {s}?"
    m = _EMBED.match(text or "")
    if not m:
        return None
    q = " ".join(m.group("q").split()).rstrip(" .!")
    if re.search(r"\b(?:you|your|yourself|toi|tu|vous|te)\b", q, re.I):
        return None
    v = _TAIL_VERB.match(q)
    q = f"{v.group('wh')} {v.group('v')} {v.group('rest')}" + (f" {v.group('tail')}" if v.group("tail") else "") if v else q
    return q[:1].upper() + q[1:] + (" ?" if re.match(r"^(?:qui|quand|o[ùu]|quel|combien)", q, re.I) else "?")


_NOT = re.compile(r"^(?:you|your|yours|yourself|me|my|myself|us|our|it|this|that|them|him|her|toi|moi|ton|ta|tes|"
                  r"nous|ça|cela)\b", re.I)
_HOW = re.compile(r"(?:how|why|whether|if|what|who|when|where|which|comment|pourquoi|si|quand|qui|o[ùu])\b", re.I)
_ASKS = re.compile(r"\b(?:do you (?:happen to )?know|can you tell me|could you tell me|tu sais|sais[- ]tu|savez[- ]vous)\b", re.I)
# what a reply says it has no record of: "I have no record of Mirum", "Shiftwell doesn't ring a bell"
_LACKS = re.compile(r"\b(?:record of|never heard of|(?:anything|nothing)(?: else| more)? (?:on|about)|doesn['’]t ring a bell|"
                    r"ne me dit rien|aucune trace d|jamais entendu parler d|rien (?:sur|à propos d))", re.I)
_THEN = re.compile(r"\s*,?\s*\b(?:and then|then|and|puis|et puis|ensuite|et)\s+(?=(?:tell|give|show|list|what|dis|donne)\b)",
                   re.I)
_ASKED = re.compile(r"^(?:tell me|give me|show me|list|what (?:are|is|were|was)|dis[- ]moi|donne[- ]moi)\s+(?:about\s+)?"
                    r"(?:the |her |his |its |their |les |ses |leurs? |la |le )?(?P<what>.+?)\W*$", re.I)


def on() -> bool:
    return os.environ.get("CB_ASK_COMMANDS") == "1"


def _parts(text: str) -> tuple[str, str | None] | None:
    m = _CMD.match((text or "").strip())
    if not m:
        return None
    rest = m.group("rest").strip().rstrip("?.!… ")
    head, *tail = _THEN.split(rest, maxsplit=1)
    subject = head.strip(" ,")
    if not subject or _NOT.match(subject):
        return None
    asked = _ASKED.match(tail[0].strip()) if tail else None
    return subject, (asked.group("what").strip() if asked else None)


def is_command(text: str) -> bool:
    return _parts(text) is not None or _embedded(text) is not None


_WH = r"(?:who|what|when|where|which|how many|how much|how old|qui|quand|o[ùu]|quel(?:le)?s?|combien)"
_LEAD = re.compile(rf"(?:[:;.!?,]|\s[-–—])\s+(?P<q>{_WH}\b[^?.!:;]*\?)", re.I)
_FR_INV = re.compile(r"^(?P<wh>quand|o[ùu]|comment|qui)\s+(?P<s>.+?)\s+(?P<v>est|était|a|avait|sont|ont)-(?:t-)?"
                     r"(?:il|elle|ils|elles)\s+(?P<rest>[^?]*?)\s*\?\s*$", re.I)
_FR_ESTCE = re.compile(r"^(?P<wh>quand|o[ùu]|comment)\s+est-ce\s+qu(?:e\s+|['’])(?P<s>.+?)\s+(?P<v>est|était|a|avait)\s+"
                       r"(?P<rest>[^?]+?)\s*\?\s*$", re.I)


def _question(text: str) -> str | None:
    """The question after a preamble ("Random one for you: when was X born?"), unless it is about Cubby or the user."""
    m = _LEAD.search(text or "")
    if not m or re.search(r"\b(?:you|your|yourself|i|my|me|toi|tu|vous|te|je|moi|mon|ma)\b", m.group("q"), re.I):
        return None
    q = " ".join(m.group("q").split())
    return q[:1].upper() + q[1:]


def question_after(text: str) -> str | None:
    """The question after a greeting or a preamble, put in the order the loop reads ("Bonjour ! Petite question :
    quand est mort Jack Kevorkian ?"), or None; the router routes by it (0079's API test, 2026-12-03)."""
    q = _question(text)
    return _fr_order(q) if q else None


def _fr_order(q: str) -> str:
    """French inverted order put back as the loop reads it: "Quand X est-il né ?" -> "Quand est né X ?"."""
    m = _FR_INV.match(q) or _FR_ESTCE.match(q)
    if not m:
        return q
    wh = m.group("wh")
    return f"{wh[:1].upper() + wh[1:]} {m.group('v')} {m.group('rest').strip()} {m.group('s').strip()} ?".replace("  ", " ")


_OFFER = re.compile(r"\b(?:do you want|would you like|want|shall|should) (?:me to |i )?(?:look (?:it |that |this |them |him |"
                    r"her )?up|look into|search(?: for)?|check|find out about)(?P<s>[^?.!]*)\?|\b(?:tu veux|veux[- ]tu|tu "
                    r"voudrais|voudrais[- ]tu|voulez[- ]vous|vous voulez) que je (?:cherche|regarde|v[ée]rifie|fasse une "
                    r"recherche(?: sur)?|me renseigne(?: sur)?)(?P<f>[^?.!]*)\?", re.I)
_TAIL = re.compile(r"(?:^|\s+)(?:and|to|for you|so|et|pour|afin)\b.*$|^\s*(?:up|for|about|on|into|des infos sur|des informations sur|"
                   r"ce que je trouve sur|sur|ça|ca|cela)\s+", re.I)
_SPAN = re.compile(r"(?:[A-ZÀ-Ý][\w'’.-]*)(?:\s+(?:of|the|de|du|des|la|le|von|van|da|di)?\s*[A-ZÀ-Ý][\w'’.-]*)*")
_YES = re.compile(r"^\W*(?:(?:oh|ah|well|hmm|euh|bah|alors)\W+)?(?:yes|yeah|yep|yup|yea|sure|ok(?:ay)?|please|go (?:ahead|for it)|do it|why not|absolutely|of course|"
                  r"definitely|that would be|sounds good|oui|ouais|vas[- ]y|allez[- ]y|volontiers|d['’]accord|bien s[ûu]r|"
                  r"carr[ée]ment|je veux bien|avec plaisir|pourquoi pas)\b", re.I)
_NO = re.compile(r"^\W*(?:no|nah|nope|not now|no need|non|pas besoin|pas la peine|laisse tomber)\b", re.I)
_DETAILS = re.compile(r"\b(?:do you (?:know|have|remember) (?:the|its|his|her|their|any|more|when|where|who)|(?:any|a few|some) "
                      r"more details|the full name|when (?:it|that|this) happened|tu (?:connais|sais|as) (?:le nom complet|"
                      r"quand|o[ùu]|plus de d[ée]tails|d['’]autres d[ée]tails)|plus de d[ée]tails|le nom complet)\b", re.I)
LOOKUP_ROUTES = ("a yes to the offer to look it up", "details for the lookup")


def _names(text: str) -> list[str]:
    """Capitalised spans not opening a sentence (or of two words or more): names the user brought, longest first."""
    out = []
    for sent in re.split(r"(?<=[.!?;:])\s+|\n", text or ""):
        for m in _SPAN.finditer(sent):
            span = m.group(0).strip(" .")
            if (m.start() > 0 and sent[:m.start()].strip()) or len(span.split()) > 1:
                if span not in ("I", "OK", "Cubby") and not re.fullmatch(r"I['’]\w+", span):
                    out.append(span)
    return sorted(out, key=lambda s: -len(s))


def _ask_about(subject: str, lang: str) -> str:
    return restate(f"cherche {subject}" if lang == "fr" else f"look up {subject}")


_EMO = "[\U0001F300-\U0001FAFF\u2600-\u27BF]"
_GLUE = frozenset("and or but by of in on at to for with from is was are were the a an de du des la le les et ou à en "
                  "par est".split())


def _asked(user_text: str) -> str | None:
    """The question the user asked, in the order the loop reads ("I don't know, but do you know who invented the dial
    phone?" -> "Who invented the dial phone?"), or None; not one about "he" or "it" (the loop cannot read those)."""
    k = _ASKS.search(user_text or "")
    q = (_embedded(user_text[k.start():]) if k else None) or _embedded(user_text) or _question(user_text)
    return _fr_order(q) if q and not re.search(r"\b(?:he|she|it|they|him|her|them|il|elle|ils|elles)\b", q, re.I) else None


def _lacked(reply: str, user_text: str) -> str | None:
    """The name the reply says it has no record of: the first within six words after "no record of", "anything on"
    ("I don't have anything on Setthathirath ... in front of Danny"), else the user's longest in that sentence
    ("Shiftwell doesn't ring a bell"). An emoji ends a sentence too."""
    said = [(s, m) for s in re.split(r"(?<=[.!?;])\s+|\s*" + _EMO + r"\s*", reply or "") for m in [_LACKS.search(s)] if m]
    for s, m in said:
        tail = s[m.end():]
        near = [n.group(0).strip(" .") for n in _SPAN.finditer(tail) if len(tail[:n.start()].split()) <= 6]
        near = [n for n in near if n not in ("I", "Cubby") and not re.fullmatch(r"I['’]\w+", n)]
        if near:
            return near[0]
    return next((n for n in _names(user_text) if any(n in s for s, _ in said)), None)


def _named_back(reply: str, user_text: str) -> str | None:
    """The user's longest name that the reply names too, unless the user wrote it before a noun ("the Ryukyuan kings":
    it qualifies the subject, it is not the subject)."""
    for n in _names(user_text):
        after = re.search(re.escape(n) + r"\s+([a-zà-ÿ][\w'’-]*)", user_text)
        if n in (reply or "") and not (after and after.group(1).lower() not in _GLUE):
            return n
    return None


def pending(reply: str, user_text: str, looked_none: bool = False) -> dict | None:
    """What the router keeps after Cubby's reply (Nick, 2026-12-03): an offer to look something up, with its subject,
    or, after an offered lookup that found nothing, a request for more details. None otherwise. The subject is the one
    named in the offer; an offer that names nothing ("look it up") is of what the user brought: a name of theirs the
    reply says it has no record of, else one the reply names too, else the user's question; else nothing (the API run
    of 460: 00545's "how the Ryukyuan kings were buried" looked up "Ryukyuan", a language family; 00603 "Salut Cubby").
    The drafting gate refuses an offer that keeps nothing (`chat_gate_0079.offer_unnamed`)."""
    m = _OFFER.search(reply or "")
    if m:
        lang = "fr" if m.group("f") is not None else "en"
        named = _TAIL.sub("", _TAIL.sub("", (m.group("s") or m.group("f") or "").strip())).strip(" ,")
        if named and not _NOT.match(named):
            return {"kind": "offer", "ask": _ask_about(named, lang)}
        subject = _lacked(reply, user_text) or _named_back(reply, user_text)
        q = None if subject else _asked(user_text)
        return {"kind": "offer", "ask": _ask_about(subject, lang) if subject else q} if subject or q else None
    if looked_none and _DETAILS.search(reply or ""):
        return {"kind": "details", "lang": "fr" if re.search(r"\b(?:tu|le nom|d[ée]tails)\b", reply, re.I) else "en"}
    return None


def answer_to(kept: dict | None, text: str) -> str | None:
    """The question the lookup is asked now: the offer's, on a yes; the details' name, after a request for them."""
    if not kept:
        return None
    if kept["kind"] == "offer":
        return kept["ask"] if _YES.match(text or "") and not _NO.match(text or "") else None
    names = _names(text) if not _NO.match(text or "") else []
    return _ask_about(names[0], kept.get("lang", "en")) if names else None


def restate(text: str) -> str:
    """The question the loop is asked for a command, or the text as it is."""
    got = _parts(text)
    if got is None:
        q = _embedded(text) or _question(text)
        if q:
            return _fr_order(q)
        bare = (text or "").strip()
        return _fr_order(bare) if _fr_order(bare) != bare else text
    subject, what = got
    fr = bool(re.match(r"^\W*(?:recherche|cherche|trouve|parle)", text.strip(), re.I))
    if what:
        return f"Quels sont les {what} de {subject} ?" if fr else f"What are the {what} of {subject}?"
    return f"C'est quoi {subject} ?" if fr else f"What is {subject}?"
