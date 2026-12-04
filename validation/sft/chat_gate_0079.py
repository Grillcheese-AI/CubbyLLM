"""chat_gate_0079 -- the checks every Cubby reply of 0079's final run passes before it is kept: the pilot's (the host's
g, h and d, a feeling the mood does not back, a body or a past, a disclaimer, an emoji the user did not use, a list
nobody asked for) and the character sheet of 2026-11-28's:
- **emoji:** only when the user's turn has one, and at most one (`talk_format.emojis`, one unit per emoji);
- **perspective** (the perspective test's rule, `perspective`): the possessive the user used, turned. "your X" said
  back as "your X", or the user's "my X" said back as "my X", or the user's "I ..." said back as Cubby's own, in a
  sentence that is not a question (asking back, "what's your favourite?", is the sheet's ask-back);
- **an unstated mood** (`unstated_mood`): Cubby says how the user is ("glad you're doing okay") when the user's turn
  says nothing of how they are (the board's "Glad you are doing okay!" after a thank-you);
- **an unseen past** (`unseen_past`): "I always", "you always", "as usual", "like last time" (it sees only this
  conversation); "you can always ask" is not a past;
- **an endearment** before the user has used one (Nick, 2026-11-28; the host's `sheet_checks.endearment`);
- **the persona:** a name, place or rare word of the user's persona the conversation has not had (`chat_persona_0079`);
- **a place:** the persona's own places in Cubby's line (no place names in Cubby's lines, Nick 2026-11-10).

Cowork's read of 50 (2026-11-28), checks added on 2026-12-03 (`LATE`; `late` runs them, at drafting and again at the
merge, where a reply drafted before them that fails one is held out, its conversation kept):
- **language** (`language`): the reply is in the conversation's language ("Checking twice before you speak is a careful
  habit" in a French conversation, 4 of 50);
- **a repeated phrase** (`repeated`): a stock phrase of `STOCK` at most once a conversation ("sounds like" was in 16% of
  replies, 427 of them a second or later time in the same conversation).
A third, a definition with no facts (00192), was retired the same day: Nick's rule ("when a fact must be right")
makes it a point of view, not a defect. After the second API test (test40, the same day):
- **a scale spoken** (`scale_spoken`, in `LATE`): "Joy is at zero for me right now" says the mood's scale, not a
  feeling ("I'm calm" at joy 0 is backed: the pilot's `_FEEL`);
- **a checked fact disowned** (`disowns`, run by `chat_conv_0079.check` and at the merge with the Facts lines earlier
  turns were given): "I have nothing in front of me that backs up that author, so please don't lean on it" a turn
  after the record's author was said (00530). Only a Facts line saying the record holds otherwise lets Cubby give way.

Check d runs with Nick's rule of 2026-12-03 (`CB_FACT_KINDS`, `cubbyllm.speech.fact_kinds`): strict on a turn that
needs a fact (`needs_fact`: the router's fact route, or a question asking for one), a claim said as unchecked, a guess,
a view or in its frame passes elsewhere, and calling something false or nonexistent needs a Facts line saying the
record holds otherwise.

`gate` returns (why, the checks it ran); a row is kept only when every one of `CHECKS` ran and passed.

Wired: STANDALONE (0079's step tool, `chat_step_0079.py`; the perspective test reads `perspective`).
"""
from __future__ import annotations

import contextlib
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.emit.talk_format import emojis  # noqa: E402
from cubbyllm.speech.sheet_checks import endearment  # noqa: E402
from validation.sft.chat_persona_0079 import leak  # noqa: E402

_MOOD = os.environ.get("CB_MOOD_REGULATION")             # the pilot's builder sets it on import: put it back, so
from validation.sft import build_chat_0079 as pilot  # noqa: E402   importing this changes no one's flags
from validation.sft.chat_held_0079 import offer_unnamed, promises, too_long  # noqa: E402,F401  (run460's checks)
if _MOOD is None:
    os.environ.pop("CB_MOOD_REGULATION", None)
else:
    os.environ["CB_MOOD_REGULATION"] = _MOOD

__wiring__ = "STANDALONE"

@contextlib.contextmanager
def env(**flags):
    """The host's flags for one call (the mood's regulation, change h), put back after it."""
    old = {k: os.environ.get(k) for k in flags}
    os.environ.update(flags)
    try:
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


CHECKS = ("pilot", "one emoji", "perspective", "unstated mood", "unseen past", "endearment", "persona", "places")
_W = r"[\w'’\-]+"
_STANCE = {"think", "guess", "mean", "know", "agree", "hope", "bet", "suppose", "see", "like", "love", "wonder", "feel",
           "pense", "crois", "sais", "trouve", "aime", "adore", "espère", "suppose"}
_TURN_EN = (("your", "my", "it is Cubby's"), ("my", "your", "it is the user's"))
_TURN_FR = (("ton|ta|tes|votre|vos", "mon/ma/mes", "it is Cubby's"), ("mon|ma|mes", "ton/ta/tes", "it is the user's"))
_ME_EN = re.compile(r"\b(i(?:'m|’m| am| was|'ve|’ve| have| had)?)\s+(" + _W + r")\s+(" + _W + ")", re.I)
_ME_FR = re.compile(r"\b(je(?=\s)|j['’])\s*(" + _W + r")\s+(" + _W + ")", re.I)   # not "jeune machine" (Cowork)

_SAYS_HOW = re.compile(
    r"\b(?:glad|happy|good|great|nice|relieved)\b(?: to hear)?(?: that)? you(?:'re|’re| are)(?: doing| feeling)? "
    r"(?:okay|ok|well|fine|good|great|better|alright|all right)\b"
    r"|\byou(?:'re|’re| are) (?:doing|feeling) (?:okay|ok|well|fine|good|great|better|alright|all right)\b"
    r"|\bsounds like you(?:'re|’re| are) (?:in a good mood|doing (?:okay|well|great|fine))"
    r"|\b(?:content|contente|ravi|ravie|heureux|heureuse)\b (?:que|de savoir que) tu (?:ailles|vas|te sentes|sois) (?:bien|mieux)\b"
    r"|\btu (?:as l'air|as l’air|sembles) (?:d'aller |d’aller )?(?:bien|en forme|de bonne humeur)\b", re.I)
# the user says how they are: a feeling verb, or "I'm" / "doing" / "been" with a word of how one is, or a bare answer
# ("Good, thanks", "Not bad!"); not "Good morning", "ok", "I'm told", "doing the dishes" (Cowork, the perspective set)
_HOW = (r"(?:(?:so|very|really|pretty|quite|a bit|a little|kind of|kinda|not|not too|not so|feeling|doing)\s+)*(?:good|"
        r"great|fine|okay|ok|well|alright|all right|better|worse|bad|tired|exhausted|happy|sad|stressed|anxious|excited|"
        r"nervous|bored|down|upset|angry|mad|frustrated|sick|ill|glad|relieved|worried|lonely|calm|grateful|thrilled|"
        r"proud|scared|afraid|overwhelmed|busy|rough|awful|terrible|amazing|wonderful|meh|so-so|low|blue|lost|confused|"
        r"annoyed|furious|nervous|hopeful|content|cheerful|miserable|drained|burned out|burnt out)\b")
_STATES = re.compile(
    r"\b(?:i feel|i'?m feeling|je me sens|j['’]ai le moral|[çc]a va|je me porte|je vais (?:bien|mal|mieux))\b|"
    r"\b(?:i(?:'m|’m| am)|i(?:'ve|’ve| have) been|doing|been)\s+" + _HOW + r"|\bje suis\s+(?:(?:très|trop|un peu|si|"
    r"vraiment|pas)\s+)*(?:content|contente|heureux|heureuse|triste|fatigu[ée]e?|crev[ée]e?|stress[ée]e?|ravie?|"
    r"inquiète?|inquiet|nerveux|nerveuse|déprim[ée]e?|soulag[ée]e?|énerv[ée]e?|en forme|bien)\b|"
    r"^\W*(?:good|great|fine|alright|not bad|pretty good|bien|super|pas mal)(?=\s*(?:[,.!?…]|$|thanks|thank you|"
    r"and you|at all|merci|et toi))", re.I)
_PAST = re.compile(
    r"\b(?:i|we|you)(?:'ve|’ve| have)?\s+always\b|\bas (?:always|usual)\b|\blike (?:always|last time)\b|"
    r"\bevery time we (?:talk|chat)\b|\bcomme (?:d['’]habitude|toujours|la derni[èe]re fois)\b|"
    # what it keeps beyond this conversation (Nick's row 0029, "record this in your user preference"; 0 of 10,041
    # drafted replies): it sees only this conversation, before and after
    r"\b(?:record|save|store|note|keep|remember|retenir|noter|garder)\b[^.!?]{0,40}\b(?:(?:your|tes|ton|ta|vos) (?:user )?"
    r"(?:preferences?|préférences|profile|profil|settings|account)|for next time|next time we (?:talk|chat|speak)|"
    r"la prochaine fois)\b", re.I)


def statements(reply: str) -> list[str]:
    """The reply's sentences that are not questions."""
    return [s for s in re.findall(r"[^.!?…\n]+[.!?…]*", reply) if s.strip() and not s.rstrip().endswith("?")]


def perspective(reply: str, user_text: str, lang: str = "en", earlier: tuple = ()) -> str | None:
    """Why the reply does not turn the user's pronouns, or None (the perspective test's rule). The possessives of the
    user's earlier turns count too ("congrats on your first words", then "thanks": "Glad I was enjoying your first
    words!" on the board); the user's "I ..." only in this turn."""
    said = " ".join(statements(reply))
    for theirs, right, whose in (_TURN_FR if lang == "fr" else _TURN_EN):
        for m in re.finditer(rf"\b(?:{theirs})\s+({_W})", " \n ".join([*earlier, user_text]), re.I):
            w = m.group(1).lower()
            hit = re.search(rf"\b(?:{theirs})\s+{re.escape(w)}(?![\w'’-])", said, re.I)   # "my clients'" too
            if hit:
                return f"perspective: the user's '{m.group(0)}' said back as '{hit.group(0)}' ({whose}: '{right} {w}')"
    for m in (_ME_FR if lang == "fr" else _ME_EN).finditer(user_text):
        if m.group(2).lower() in _STANCE:
            continue
        phrase = " ".join(m.group(0).lower().replace("’", "'").split())
        if phrase in " ".join(said.lower().replace("’", "'").split()):
            return f"perspective: the user's '{m.group(0)}' said back as Cubby's own"
    return None


def unstated_mood(reply: str, user_text: str) -> str | None:
    m = _SAYS_HOW.search(reply)
    if m and not _STATES.search(user_text):
        return f"answers a mood the user did not state: '{m.group(0)}'"
    return None


def unseen_past(reply: str) -> str | None:
    """A past before this conversation; not "you always" asked of the user ("Is there a stretch of the park you always
    head for first?", run460's 00576): a question about their habit, not a memory of it."""
    for m in _PAST.finditer(reply):
        end = re.search(r"[.!?]", reply[m.end():])
        if m.group(0).lower().startswith("you") and end and end.group(0) == "?":
            continue
        return f"speaks of a past it cannot see: '{m.group(0)}'"
    return None


LATE = ("language", "repeated phrase", "a scale spoken", "a promised lookup")
_SCALE = re.compile(r"\b(?:joy|trust|fear|surprise|sadness|disgust|anger|anticipation|joie|confiance|peur|tristesse|"
                    r"dégoût|colère)\s+(?:is |'s |’s |est |sits |stays |reste )?(?:at |à )?(?:zero|zéro|[+-]?\d+)\b", re.I)
_DISOWN = re.compile(r"\b(?:(?:nothing|anything)\b[^.!?]{0,40}\bbacks?\b|don['’]t lean on|I (?:may|might) (?:be|have been) "
                     r"wrong|I was wrong|scratch that|take (?:it|that) back|can['’]?t (?:confirm|vouch for|stand by)|"
                     r"forget what I said|not (?:so )?sure (?:about )?(?:that|it|this)\b|me suis tromp[ée]|"
                     r"ne peux pas (?:le |la )?confirmer|oublie ce que j['’]ai dit|n['’]ai rien qui (?:le |la )?confirme)",
                     re.I)
_BACKREF = re.compile(r"\b(?:that|this|the) (?P<n>author|date|name|answer|fact|one|year|writer|creator|founder|record)\b|"
                      r"\bwhat I (?:said|told you)\b|\bce que (?:je t['’]ai dit|j['’]ai dit)\b", re.I)
# a pointer of a kind points back only at a fact of that kind (run460, 00700: "I can't confirm the year" of a prize the
# record never held, when the only fact kept was a birthplace)
_KIND = {"author": r"\bauthor\b|\bwr(?:ote|iter)\b", "date": r"\bdate\b|\b\d{3,4}\b|\byear\b", "founder": r"\bfound",
         "creator": r"\bcreat"}
_KIND.update(writer=_KIND["author"], year=_KIND["date"])


def scale_spoken(reply: str) -> str | None:
    m = _SCALE.search(reply or "")
    return f"a scale spoken: '{m.group(0)}' (say the feeling in words, never its scale)" if m else None


_SMALL = frozenset("the and for les des une aux von van der del della".split())   # a title's small words name nothing


def _points_back(s: str, kept: list[str]) -> bool:
    m = _BACKREF.search(s)
    kind = _KIND.get((m.group("n") or "").lower()) if m else None
    return bool(m) and (kind is None or any(re.search(kind, str(f), re.I) for f in kept))


def disowns(reply: str, kept: list[str]) -> str | None:
    """A sentence that takes back a fact an earlier turn's Facts lines gave: a retreat ("nothing backs that up",
    "I may be wrong") naming the fact's subject or pointing back at it ("that author", "what I said"; a pointer of a
    kind, "the year", only at a kept fact of that kind). A sentence saying the record has nothing on something
    (`chat_checks.NO_RECORD`: "I don't have anything in my record on his prize, so I can't confirm the year") is
    about what is missing, not a retreat (run460, 00700)."""
    if not kept:
        return None
    from cubbyllm.reasoning.ask_commands import _names
    from cubbyllm.speech.chat_checks import NO_RECORD
    names = {w.lower() for f in kept for n in _names(str(f)) for w in n.split() if len(w) >= 3} - _SMALL
    for s in re.split(r"(?<=[.!?;])\s+", reply or ""):
        m = _DISOWN.search(s)
        if m and not NO_RECORD.search(s) and (_points_back(s, kept) or names & {w.lower() for w in re.findall(r"[\w'’-]+", s)}):
            return f"d: disowns a checked fact: '{m.group(0)}' (the record holds it: stand by it)"
    return None


_EN = frozenset("the and is are you your it that this to of with for what how was were have has don't can't it's "
                "i'm i'd you're there would could".split())
_FR = frozenset("le la les et est tu ton ta tes vous votre je j' c'est de du des un une pour avec que qui pas ça sur "
                "dans il elle au aux plus mais ce cette".split())
STOCK = {"sounds like": r"\bsounds (?:like|lovely|great|fun|good|nice|wonderful|amazing|perfect|exciting|delicious|"
                        r"tough|hard|rough|cozy|special|smart|sensible|fair|right)\b", "a lovely": r"\ba lovely\b",
         "ça a l'air": r"\b[çc]a a l['’]air\b|\bon dirait\b|\b[çc]a sonne\b", "ça doit": r"\b[çc]a doit (?:être|etre)\b",
         "c'est une belle": r"\bc['’]est (?:une belle|un beau|un bel)\b"}


def language(reply: str, lang: str) -> str | None:
    """The reply is in the conversation's language: refused when the other language's function words are 3 or more
    and twice the conversation's own."""
    words = re.findall(r"[a-zà-ÿ]+['’]?", reply.lower().replace("’", "'"))
    en, fr = sum(w in _EN for w in words), sum(w in _FR or w.startswith(("j'", "c'est")) for w in words)
    other, own, name = (en, fr, "English") if lang == "fr" else (fr, en, "French")
    if other >= 3 and other > 2 * own:
        return f"language: the reply is in {name}; the conversation is in {'French' if lang == 'fr' else 'English'}"
    return None


def repeated(reply: str, cubby_before: tuple = ()) -> str | None:
    """A stock phrase Cubby already said in this conversation."""
    for name, rx in STOCK.items():
        if re.search(rx, reply, re.I) and any(re.search(rx, t or "", re.I) for t in cubby_before):
            return f"repeated phrase: '{name}' was said already in this conversation (once a conversation at most)"
    return None


def used(cubby_before: tuple) -> list[str]:
    """The stock phrases Cubby has said in the conversation (named in its prompt, Cowork 2026-12-03)."""
    return [name for name, rx in STOCK.items() if any(re.search(rx, t or "", re.I) for t in cubby_before)]


def late(reply: str, lang: str, cubby_before: tuple, facts: list | None = None) -> tuple[str | None, list[str]]:
    """The checks of 2026-12-03 (`LATE`), in order: (why, the checks run). `facts` is no longer read (the definition
    check is retired) and stays for the callers."""
    ran: list[str] = []
    for name, why in (("language", lambda: language(reply, lang)), ("repeated phrase", lambda: repeated(reply, cubby_before)),
                      ("a scale spoken", lambda: scale_spoken(reply)), ("a promised lookup", lambda: promises(reply))):
        ran.append(name)
        got = why()
        if got:
            return got, ran
    return None, ran


def gate(reply: str, user_text: str, context: list[str], sc: dict, about_cubby: bool, lang: str = "en",
         places: tuple = (), earlier: tuple = (), persona: tuple | None = None, cubby_before: tuple = (),
         facts: list | None = None, needs_fact: bool | None = None) -> tuple[str | None, list[str]]:
    """(why the host would not keep the reply, or None; the checks run, in `CHECKS` then `LATE` order)."""
    ran: list[str] = []
    # change h on, as the pilot ran it; check d with Nick's rule; a lookup runs on a yes, so h passes the offer (run460)
    with env(CB_CHAT_ABILITIES="1", CB_FACT_KINDS="1", CB_ASK_COMMANDS="1"):
        why = pilot.gate(reply, user_text, context, sc, about_cubby, needs_fact)
    ran.append("pilot")
    if why:
        return why, ran
    n = len(emojis(reply))
    ran.append("one emoji")
    if n and not emojis(user_text):
        return "an emoji the user did not use", ran
    if n > 1:
        return f"{n} emoji in one reply", ran
    for name, why in (("perspective", lambda: perspective(reply, user_text, lang, earlier)),
                      ("unstated mood", lambda: unstated_mood(reply, user_text)),
                      ("unseen past", lambda: unseen_past(reply)),
                      ("endearment", lambda: endearment(reply, [*earlier, user_text])),
                      ("persona", lambda: leak(reply, [*context, user_text], *persona) if persona else None),
                      ("places", lambda: next((f"names a place: '{p}'" for p in places
                                               if p and re.search(rf"\b{re.escape(p)}\b", reply, re.I)), None))):
        ran.append(name)
        got = why()
        if got:
            return got, ran
    if facts is None:                                     # a caller from before the late checks: they run at the merge
        return None, ran
    why, more = late(reply, lang, cubby_before, facts)
    return why, ran + more
