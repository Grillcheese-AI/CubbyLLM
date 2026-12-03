"""cubbyllm/speech/fact_kinds.py -- when a fact must be right (order 0079, Nick, 2026-12-03), behind ``CB_FACT_KINDS=1``
(off by default; off, `cubby_record.chat_check` is as before).

Nick: "cubby can reply with non factual data as long as it states it so"; "hypothesis are not facts, philosophy
neither, point of views differ between culture and religions. Cubby should judge fact when having the right fact is
required"; common knowledge is said plainly, facts bound to a frame (a religion, a tradition, a story) are said with
their frame, beliefs are neither right nor wrong; and no record is not "wrong": a new discovery, a name Cubby does
not know, is said plainly as unknown, never "that's not true" or "that doesn't exist".

What check d (the name-and-number guard, `cubby_record.chat_check`) does with the flag on:
- **A turn that needs a fact** (`needs_fact`: the router's fact route, or a question asking for one, `asks_fact`):
  strict as before; a name, a number or an "X is a Y" the facts do not hold is refused, hedged or not, unless the
  sentence names its frame ("in the books", "according to tradition", "Christians believe").
- **Any other turn:** such a claim passes when its sentence says what it is: unchecked ("I read somewhere ..., I
  can't check it", "if I remember right"), a guess or a view ("maybe", "I'd say", "one way to see it"), or framed;
  stated flat it is refused (the rewrite adds the hedge). Common knowledge has no name or number and never reached it.
- **Calling something false or nonexistent** (`denies`: "that's not true", "that doesn't exist", "ça n'existe pas")
  is refused unless a Facts line says the record holds otherwise (`OTHERWISE`, written by the host from the ask's
  record, `record_kind`).

Wired: WIRED (`cubby_record.chat_check`, `AskLoop.ask` for `record_kind`, with the flag).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

OTHERWISE = "the record says otherwise"


def on() -> bool:
    return os.environ.get("CB_FACT_KINDS") == "1"


_LEAD = re.compile(r"^\W*(?:(?:hey|so|ok|okay|and|but|alors|dis|et)\W+)?(?:do you (?:happen to )?know|can you tell me|"
                   r"could you tell me|any idea|tu sais|sais[- ]tu|savez[- ]vous|est[- ]ce que tu sais)\W+", re.I)
_WH = re.compile(r"^\W*(?:(?:hey|so|ok|okay|and|but|alors|dis|et)\W+)?(?:who|whom|whose|when|where|which|what year|what "
                 r"(?:date|day|number|age)|how (?:many|much|old|long|tall|far|big|high|deep)|what(?:'s| is| was| are| "
                 r"were)|qui|quand|o[ùu]|quel(?:le)?s?|combien|en quelle ann[ée]e|c['’]est quoi|"
                 r"qu['’]est[- ]ce que c['’]est)\b", re.I)
_YESNO = re.compile(r"^\W*(?:did|was|were|is it true|est[- ]ce vrai|est[- ]ce que)\b", re.I)
_NOT_FACT = re.compile(r"\b(?:you|your|yours|yourself|i|my|me|we|our|tu|toi|ton|ta|tes|vous|votre|je|moi|mon|ma|mes|nous|"
                       r"think|feel|favou?rite|best|worst|greatest|coolest|funniest|nicest|prettiest|most beautiful|"
                       r"most interesting|underrated|overrated|plus (?:grand|beau|belle)s?|"
                       r"prefer|like|love|should|would|recommend|opinion|believe|"
                       r"up|new|wrong|going on|happening|penses|pense|crois|pr[ée]f[èe]res?|aimes?|devrais|conseilles?|"
                       r"avis|meilleure?s?|neuf)\b", re.I)
_HOWTO = re.compile(r"^\W*how\b(?! (?:many|much|old|long|tall|far|big|high|deep)\b)|^\W*comment\b", re.I)


def asks_fact(user_text: str) -> bool:
    """A question asking for a checkable fact: a date, a name, a number, what happened, who did what; not a question
    about Cubby or the user, a matter of taste, a view, or a how-to. A yes/no question counts only with a name or a
    number in it ("Did Einstein win a Nobel?", not "Was it fun?")."""
    text = (user_text or "").strip()
    for q in re.findall(r"[^.!?\n]*\?", text) or ([text] if _WH.match(_LEAD.sub("", text)) else []):
        q = _LEAD.sub("", q.strip())
        if _NOT_FACT.search(q) or _HOWTO.match(q):
            continue
        if _WH.match(q) or (_YESNO.match(q) and re.search(r"\W[A-ZÀ-Ý][\w'’-]+|\d", q.strip())):
            return True
    return False


# a claim said as unchecked, a guess, or a view (Nick: "as long as it states it so")
_HEDGE = re.compile(
    r"\b(?:i (?:read|heard|saw) (?:somewhere|once|that)|i(?:'ve|’ve| have) (?:read|heard)|someone (?:told|said)|"
    r"if i (?:remember|recall)(?: (?:right|rightly|correctly))?|i (?:can(?:'t|’t|not)|couldn(?:'t|’t)) (?:check|verify|"
    r"confirm)|i(?:'m|’m| am) not (?:sure|certain)|not (?:sure|certain)|don(?:'t|’t) quote me|i (?:might|may|could) be "
    r"wrong|i think|i believe|i guess|i suppose|i(?:'d|’d| would) say|i wonder|maybe|perhaps|probably|possibly|"
    r"might|could be|apparently|supposedly|reportedly|rumou?r|in my (?:view|opinion)|to me|for me|personally|"
    r"one way to see it|some (?:people )?(?:say|think|would say|argue)|others (?:say|think)|many (?:people )?(?:say|"
    r"think|believe)|it depends|"
    r"j['’]ai (?:lu|entendu)(?: quelque part| dire)?|on m['’]a dit|il para[iî]t|si je me souviens bien|"
    r"je ne (?:peux|pourrais) pas (?:le )?(?:v[ée]rifier|confirmer)|sans pouvoir (?:le )?v[ée]rifier|"
    r"je ne suis pas (?:s[ûu]re?|certaine?)|pas s[ûu]re?|je peux me tromper|je crois|je pense|il me semble|"
    r"je suppose|je dirais|peut[- ][êe]tre|sans doute|probablement|apparemment|[àa] mon avis|pour moi|selon moi|"
    r"personnellement|certains (?:disent|pensent)|d['’]autres (?:disent|pensent)|[çc]a d[ée]pend)\b", re.I)
# a statement bound to its frame: a religion, a tradition, a culture, a story (Nick: "bindable facts")
_FRAME = re.compile(
    r"\b(?:in (?:the|some|many|a few|most|their|that|this|his|her) (?:tradition|traditions|culture|cultures|religion|"
    r"religions|faith|faiths|story|stories|tale|tales|book|books|novel|novels|film|films|movie|movies|series|show|game|"
    r"games|legend|legends|myth|myths|mythology|folklore|scripture|scriptures|bible|gospels?|quran|koran|torah|"
    r"universe|saga|comics?)|according to (?:the )?(?:tradition|legend|myth|mythology|story|book|books|bible|scripture|"
    r"folklore|faith|church|quran|koran|torah)|(?:christians|muslims|jews|buddhists|hindus|catholics|protestants|"
    r"believers|the faithful|followers|some cultures|many cultures) (?:believe|say|hold|teach)|(?:legend|tradition|"
    r"the story|the myth|folklore) (?:has it|says|goes|tells)|the story goes|"
    r"selon (?:la )?(?:tradition|l[ée]gende|mythe|mythologie|bible|foi|croyance)|d['’]apr[èe]s (?:la )?(?:tradition|"
    r"l[ée]gende|mythologie|bible)|dans (?:la |les |le |l['’]|certaines |certains |beaucoup de )?(?:tradition|"
    r"traditions|culture|cultures|religion|religions|l[ée]gende|l[ée]gendes|mythe|mythes|mythologie|conte|contes|"
    r"r[ée]cit|livre|livres|roman|romans|film|films|s[ée]rie|jeu|saga|bible|coran|torah)|(?:les chr[ée]tiens|les "
    r"musulmans|les juifs|les bouddhistes|les hindous|les catholiques|les croyants|certaines cultures) (?:croient|"
    r"disent|pensent)|la l[ée]gende (?:dit|veut|raconte)|on raconte que)\b", re.I)
# a short sentence after the claim that says it is unchecked ("... in 1902. I can't check it, though.")
_AFTER = re.compile(r"\b(?:can(?:'t|’t|not) (?:check|verify|confirm)|not (?:sure|certain)|don(?:'t|’t) quote me|"
                    r"might be wrong|could be wrong|ne (?:peux|pourrais) pas (?:le )?v[ée]rifier|pas s[ûu]re?|"
                    r"peux me tromper)\b", re.I)


def _sentences(text: str) -> list[str]:
    return [s for s in re.findall(r"[^.!?…\n]+[.!?…]*", text or "") if s.strip()]


def excused(token: str, reply: str, needs_fact: bool) -> bool:
    """The ungrounded name, number or kind `token` is said as what it is in every sentence of the reply it is in:
    framed (any turn), or unchecked, a guess or a view (a turn that needs no fact). Not found: not excused."""
    sents = _sentences(reply)
    rx = re.compile(rf"(?<![\w-]){re.escape(token)}(?![\w-])", re.I)
    hits = [i for i, s in enumerate(sents) if rx.search(s)]
    if not hits:
        return False
    for i in hits:
        s, nxt = sents[i], sents[i + 1] if i + 1 < len(sents) else ""
        if _FRAME.search(s):
            continue
        if needs_fact:
            return False
        if _HEDGE.search(s) or (len(nxt.split()) <= 10 and _AFTER.search(nxt)):
            continue
        return False
    return True


_OPEN_QUOTE = re.compile(r"[«“\"‘']\s*$")


def quoted_opener(token: str, reply: str) -> bool:
    """The word opens a quoted sentence everywhere it is ("« Qu'est-ce qui vous donne envie ... »", "« Vas-y »"): a
    sentence's first word, not a name (0079's API test, 2026-12-03)."""
    starts = [m.start() for m in re.finditer(rf"(?<![\w-]){re.escape(token)}(?![\w-])", reply or "")]
    return bool(starts) and all(_OPEN_QUOTE.search(reply[max(0, i - 3):i]) for i in starts)


_DENY = re.compile(
    r"\b(?:that|this|it)(?:'s|’s| is| was)(?: (?:just|simply|actually))? (?:not true|untrue|false|made up|a myth|fake|"
    r"not real|not a real (?:thing|place|person|book|film|movie|event))\b|\b(?:that|this|it|which|there) "
    r"(?:isn(?:'t|’t)|is not|wasn(?:'t|’t)|was not) (?:true|real|a (?:real )?thing)\b|\b(?:that|this|it|he|she|they|"
    r"which|there|such a \w+) (?:doesn(?:'t|’t)|does not|didn(?:'t|’t)|did not|never) exist(?:s|ed)?\b|\bnever existed\b|"
    r"\bthere(?:'s|’s| is| was) no such (?!thing as\b)\w+|\b(?:that|it) never happened\b|"
    r"\bc['’]est (?:faux|pas vrai|un mythe|invent[ée]e?)\b|\bce n['’]est pas vrai\b|\b(?:[çc]a|cela|il|elle|ils|elles) "
    r"n['’](?:existe|existent|existait|a jamais exist[ée]|ont jamais exist[ée])\b|\bn['’]a jamais exist[ée]\b|"
    r"\bil n['’]y a (?:pas|aucune?) (?:de )?tel(?:le)?s?\b|\b(?:[çc]a|cela) ne s['’]est jamais (?:produit|pass[ée])\b", re.I)


_AS_IF = re.compile(r"\b(?:like|as if|as though|comme si|comme)\s+$", re.I)   # "a repair that looks like it never happened"


def denies(reply: str, lines: list[str] | tuple = ()) -> str | None:
    """Why the reply calls something false or nonexistent with no Facts line saying the record holds otherwise."""
    if says_otherwise(lines):
        return None
    for m in _DENY.finditer(reply or ""):
        if not _AS_IF.search(reply[max(0, m.start() - 12):m.start()]):
            return f"calls it false or nonexistent with no record saying so: '{m.group(0)}'"
    return None


def says_otherwise(lines) -> bool:
    return any(OTHERWISE in str(x).lower() for x in lines or ())


# a refused ask, as the host records it: no record of what was asked, or a record that holds otherwise
_OTHERWISE_REASONS = frozenset({"time_mismatch"})      # the record holds the fact, for another time


def record_kind(rec: dict) -> str:
    """'verified', 'clarify' (more than one by that name), 'profile' (what the record holds about the subject: "What
    is Winter Journey?" walks its author; test40, 2026-12-03, where it was read as none), 'contested' (the record
    holds two values), 'otherwise' (the record holds it otherwise: another time) or 'none' (no record of it)."""
    if rec.get("verified"):
        return "verified"
    if rec.get("clarify"):
        return "clarify"
    reason = str(rec.get("reason") or "")
    if reason == "profile" and rec.get("profile") and rec.get("trace"):
        return "profile"
    if reason == "contested":
        return "contested"
    return "otherwise" if reason in _OTHERWISE_REASONS else "none"


__all__ = ["OTHERWISE", "asks_fact", "denies", "excused", "on", "record_kind", "says_otherwise"]
