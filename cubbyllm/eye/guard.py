"""The eye's check on a reply about a watched video (order 0096). The eye perceives light and change over the frame:
not a person, an object, a word, a joke or a sound. A reply sentence that says what the video shows or says is refused,
and so is a taste the record does not hold ("I liked it" needs the taste behind it, as a feeling needs the mood).
Numbers and names are the name-and-number guard's (`cubby_record.chat_check`, with the `Watch:` lines as context).

Left alone: a question ("what was it about?"), and a sentence saying the eye cannot tell ("I can't see who is in it").

Wired: WIRED (`cubbyllm.speech.chat.CubbyChat._guard`).
"""
from __future__ import annotations

import re

from .lines import LIKE

__wiring__ = "WIRED"

_SPLIT = re.compile(r"(?<=[.!?…])\s+|\n+")
_SHOWS = re.compile(
    r"\b(shows?|showing|showed|shown|depicts?|depicting|features?|featuring|says?|said|saying|talks? about|talking|"
    r"sings?|singing|sang|is about|was about|it's about|tells?|told|happens?|happened|appears?|wearing|wore|"
    r"(?:we|you|i|one) (?:see|saw|hear|heard)|there(?:'s| is| are| was| were)|"
    r"montre|montrait|on (?:y )?voit|on entend|il y a(?:vait)?|parle de|parlait de|raconte|chante|appara[iî]t)\b", re.I)
_THINGS = re.compile(
    r"\b(man|men|woman|women|person|people|guy|guys|girl|boy|kid|kids|child|children|baby|actor|actress|host|singer|"
    r"crowd|audience|dancer|face|faces|character|characters|someone|somebody|dog|cat|bird|animal|horse|car|cars|truck|"
    r"house|tree|trees|sky|sea|ocean|beach|street|city|room|kitchen|food|ball|game|song|music|voice|words?|text|"
    r"subtitles?|joke|jokes|laugh|laughing|dialogue|line|lines|story|plot|"
    r"homme|hommes|femme|femmes|personne|gens|enfant|enfants|chien|chat|voiture|maison|arbre|chanson|musique|voix|"
    r"blague|histoire)\b", re.I)
_SPEECH = re.compile(r"\b(says?|said|saying|talks? about|talking about|sings?|singing|sang|tells?|told|is about|was about|"
                     r"it's about|(?:we|you|i|one) (?:hear|heard)|on entend|parle de|parlait de|raconte|chante)\b", re.I)
_USER = re.compile(r"\b(you|your|yours|tu|ton|ta|tes|vous|votre)\b", re.I)
_VIDEO = re.compile(r"\b(video|clip|film|movie|footage|scene|scenes|frame|frames|it|vid[ée]o|film|sc[eè]ne)\b", re.I)
_CANNOT = re.compile(r"\b(can't|cannot|can not|couldn't|don't|do not|didn't|no idea|not able|unable|"
                     r"ne (?:peux|pouvais|sais|vois)|pas (?:vu|su))\b", re.I)
_LIKED = re.compile(r"\b(i (?:really )?(?:liked|loved|enjoyed|like|love|enjoy)|i'm a fan|"
                    r"j'ai (?:bien |beaucoup )?(?:aim[ée]|ador[ée])|(?:m'a|ça m'a) (?:bien )?plu)\b", re.I)
_DISLIKED = re.compile(r"\b(i (?:didn't|did not|don't|do not) (?:really )?(?:like|enjoy|love)|i (?:disliked|hated)|"
                       r"not for me|(?:je n'ai|j'ai) pas (?:aim[ée]|ador[ée])|(?:ne m'a|m'a) pas plu)\b", re.I)


def content_claim(sentence: str) -> bool:
    s = sentence.strip()
    if not s or s.endswith("?") or _CANNOT.search(s):
        return False
    if _THINGS.search(s) and not _USER.search(s):        # a person, an object, a word or a sound: the eye has none
        return True
    return bool(_SPEECH.search(s) and _VIDEO.search(s))  # what it says or is about


def check(reply: str, rec: dict | None) -> str | None:
    """None when the reply keeps to what the eye perceives and the record holds; else why it is refused."""
    if not rec:
        return None
    taste = float(rec.get("taste") or 0.0)
    for sent in _SPLIT.split(reply or ""):
        if content_claim(sent):
            return f"eye: says what the video shows ({sent.strip()[:60]})"
        if sent.strip().endswith("?"):
            continue
        if _DISLIKED.search(sent):
            if taste > -LIKE:
                return "eye: a dislike the taste does not hold"
        elif _LIKED.search(sent) and taste < LIKE:
            return "eye: a liking the taste does not hold"
    return None
