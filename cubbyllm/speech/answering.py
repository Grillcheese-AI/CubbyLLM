"""cubbyllm/speech/answering.py -- does a draft answer the user's turn? (order 0106 part C: ``CB_TALK_PICK=1``, off by
default; read by `affect.saying.rank` when the chat turn hands it the user's turn).

0104 found that on half the failed turns a good draft was among the four and another was spoken: today's chooser
gives every draft the same value and orders them by claim surface, novelty, effort and reach, and nothing in it asks
whether a draft answers the turn. This term does, from the host's own reading of the turn, in [0, 1]:
- **a thanks or a praise** (`THANKS`, `PRAISE`): 1 when the draft accepts it (`ACCEPTS`: "you're welcome", "glad",
  "happy to hear", "avec plaisir", "merci", ...);
- **a turn about Cubby** (`identity.asks_about_cubby`, or a question to "you"/"tu"/"vous"): 1 when the draft says
  something of the record (its name, its makers, its languages, what it is), else 0.5 when it speaks of itself in the
  first person ("I'm", "I do", "je suis");
- **anything the user told or asked:** the share of the turn's content words the draft takes up (`TAKE_UP` of them
  is full marks).
The term is the largest that applies; a draft that answers none of these scores 0, the safe line too. It is added
to the chooser's score with a fixed weight (`WEIGHT`, not bent by the body's state), so with the flag off the order
is today's. Inputs: the user's turn, the record and the draft's text only (the order's list; no model call).

Wired: WIRED (`affect.saying.rank`, from `chat.CubbyChat.candidates`).
"""
from __future__ import annotations

import functools
import os
import re

__wiring__ = "WIRED"

WEIGHT = 0.75           # chosen on 0104's pools (order 0106, "The chosen scorer"); fixed before any held pool
TAKE_UP = 2             # content words of the turn a draft takes up for full marks

THANKS = re.compile(r"\b(thanks?|thank you|thx|ty|cheers|appreciate|merci)\b", re.I)
PRAISE = re.compile(r"\b(you(?:'re| are)|ur|u r|your (?:answers?|jokes?|replies)|t'es|tu es|vous êtes|tes réponses)\b"
                    r".{0,40}\b(great|kind|nice|sweet|funny|smart|best|better|easier|less annoying|beat|good|helpful|"
                    r"sympa|gentil|drôle|super|génial|juste|bien)\b|\b(good job|well done|love (?:it|this|you)|bravo)\b",
                    re.I)
ACCEPTS = re.compile(r"\b(you(?:'re| are) welcome|my pleasure|glad|happy to (?:hear|help)|thanks|thank you|"
                     r"that's (?:kind|sweet|nice)|anytime|avec plaisir|de rien|merci|content|ravi|ça me fait plaisir)\b",
                     re.I)
_ASKS_YOU = re.compile(r"\b(you|your|tu|toi|ton|ta|tes|vous|votre)\b[^?]*\?|\?[^?]*\b(you|tu|vous)\b", re.I)
_SELF = re.compile(r"\b(i['’]m|i am|i do|i feel|i can|i have|my name|je suis|j['’]ai|je peux|je ressens|moi,? je)\b",
                   re.I)
_WORD = re.compile(r"[^\W\d_]{4,}", re.U)
_TOKEN = re.compile(r"[^\W_]+", re.U)
_YOU = re.compile(r"\b(you|your|yours|u|ur|tu|te|t['’]|toi|ton|ta|tes|vous|votre|vos)\b", re.I)
_MINE = re.compile(r"\b(?:my|mon|ma|mes)\s+([^\W\d_]+)", re.I)
_YOURS = re.compile(r"\b(?:your|ur|ton|ta|tes|votre|vos)\s+([^\W\d_]+)", re.I)
_ASKS_YOU2 = re.compile(r"\b(?:who|what|how|why|where|when|do|does|did|can|could|are|were|is|would|will|qui|quoi|"
                        r"comment|pourquoi|est[- ]ce)\b.*\b(?:you|u|t['’]|tu|toi|vous)\b", re.I)
_I_DID = re.compile(r"\b(?:i|j['’]ai|je|i['’]ve)\s+([^\W\d_]{3,})", re.I)
ECHO = 5                # a run of this many of the user's words, said back: an echo, not an answer
_STOP = frozenset("""about after again also always another because been before being could does doing done each even
every from have having here into just know like made make many more most much must never only other over really same
should some such than that their them then there these they thing think this those very want well were what when
where which while will with would your yours you're today morning tonight still avec dans pour sans sont cette comme
mais plus tout tous très bien fait faire quoi quand elle elles nous vous leur leurs être avoir était sera""".split())


def on() -> bool:
    """``CB_TALK_PICK=1``: the chooser adds this term (above)."""
    return os.environ.get("CB_TALK_PICK") == "1"


@functools.lru_cache(maxsize=1)
def _record_words() -> frozenset:
    from .cubby_record import load
    r = load()
    words = {str(r.get("name") or "Cubby"), "GrillCheese", "GRL", "CubbyLLM"}
    words |= {str(x) for x in (r.get("languages") or ())}
    words |= {str(v) for v in ((r.get("language_names") or {}).get("fr") or {}).values()}
    for k in ("kind",):
        v = r.get(k)
        words |= {str(x) for x in (v.values() if isinstance(v, dict) else [v]) if x}
    return frozenset(w.lower() for w in words if w)


def _content(text: str) -> set[str]:
    return {w.lower()[:6] for w in _WORD.findall(text or "") if w.lower() not in _STOP}


def kinds(user_text: str) -> set[str]:
    """The host's reading of the turn: thanks, praise, about_cubby (any of them, or none)."""
    from .identity import asks_about_cubby
    t = user_text or ""
    out = set()
    if THANKS.search(t):
        out.add("thanks")
    if PRAISE.search(t):
        out.add("praise")
    if asks_about_cubby(t) or _ASKS_YOU.search(t) or _ASKS_YOU2.search(t):
        out.add("about_cubby")
    return out


def _run(a: str, b: str) -> int:
    """The longest run of words ``a`` and ``b`` share, in order."""
    x, y = [w.lower() for w in _TOKEN.findall(a or "")], [w.lower() for w in _TOKEN.findall(b or "")]
    best, prev = 0, [0] * (len(y) + 1)
    for i in range(1, len(x) + 1):
        cur = [0] * (len(y) + 1)
        for j in range(1, len(y) + 1):
            if x[i - 1] == y[j - 1]:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def takes_as_own(draft: str, user_text: str) -> bool:
    """The draft says back the user's own thing or deed as Cubby's ("my car" of the user's car, "j'ai attendu")."""
    mine = {m.lower() for m in _MINE.findall(user_text or "")}
    did = {m.lower() for m in _I_DID.findall(user_text or "")}
    yours = {m.lower() for m in _YOURS.findall(user_text or "")}      # Cubby's thing, given back to the user
    return bool(mine & {m.lower() for m in _MINE.findall(draft or "")}) or bool(
        did & {m.lower() for m in _I_DID.findall(draft or "")}) or bool(
        yours & {m.lower() for m in _YOURS.findall(draft or "")})


def answers(draft: str, user_text: str) -> float:
    """How far ``draft`` answers ``user_text``, in [0, 1] (above)."""
    d, k = draft or "", kinds(user_text)
    if _run(d, user_text) >= ECHO or takes_as_own(d, user_text):
        return 0.0
    score = 0.0
    if k & {"thanks", "praise"} and ACCEPTS.search(d):
        score = 1.0
    if "about_cubby" in k:
        low = d.lower()
        if any(w in low for w in _record_words()):
            score = max(score, 1.0)
        elif _SELF.search(d):
            score = max(score, 0.5)
    told = _content(user_text)
    if told and _YOU.search(d):                       # taking a thing up is speaking to the user about it
        score = max(score, min(1.0, len(told & _content(d)) / TAKE_UP))
    return score
