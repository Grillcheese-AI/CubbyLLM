"""world_leak_words_0144 -- the world-leak set's statement rule (order 0144, item 5; Cowork, 2026-12-26 04:13: "a
candidate counts only if the work states the relation near its names, within the same 1,000-character window").

- **The rule:** somewhere in the work, a name of the subject and a name of the value start within ``window``
  characters of each other (1,000, the window chosen at 04:10), and a word of the fact's relation, as a whole word,
  ends or starts within ``MARGIN`` characters of one of those two names.
- **The word fits the relation** (``WORDS``, English and French): a parent word for a father, mother or child fact,
  a spouse word for a spouse, a sibling word for a sibling, a kin word for a relative, a dwelling phrase for a
  residence, a birth word for a birthplace. Case is ignored; the forms are listed, not stemmed.
- **A word of another pair** (Code A's call, 04:20, written before the rule was applied): kept. "Priam came with his
  son Hector, and Paris stood by" passes for Priam and Paris, since the rule can't tell whose son is meant without
  parsing. The fresh read of 15 passages after the filter counts how often that lets an unstated fact in.
- A fact that fails the rule is not dropped: it is marked ``stated: false`` and reported apart (Cowork, 04:13).

Wired: STANDALONE (`world_leak_works_0144.candidates` and `world_leak_0144 stated` call `stated`).
"""
from __future__ import annotations

import bisect
import re

__wiring__ = "STANDALONE"

MARGIN = 80
PARENT = ("father fathers mother mothers son sons daughter daughters child children sire papa mamma mama parent "
          "parents offspring begot begat "
          "père pères mère mères fils fille filles enfant enfants maman")
WORDS = {
    "parent": PARENT,
    "spouse": ("wife wives husband husbands married marry marriage wedded wedding wed spouse bride bridegroom widow "
               "widower consort "
               "femme épouse épouses époux mari maris marié mariée mariage épousa épouser épousé épousée veuve veuf"),
    "sibling": ("brother brothers sister sisters brethren twin "
                "frère frères sœur sœurs soeur soeurs jumeau jumelle"),
    "relative": ("uncle aunt nephew niece cousin cousins grandfather grandmother grandson granddaughter grandsire "
                 "grandchild kinsman kinswoman kinsmen kin relation relative brother-in-law sister-in-law "
                 "father-in-law mother-in-law son-in-law daughter-in-law "
                 "oncle tante neveu nièce cousine grand-père grand-mère petit-fils petite-fille beau-frère "
                 "belle-sœur beau-père belle-mère gendre bru parente"),
    "residence": ("lived lives live living dwelt dwell dwells dwelling resided reside resides residence abode home "
                  "house settled "
                  "habite habitait habitaient habiter habitant demeure demeurait demeuraient vivait vivaient "
                  "résidait résidence domicile logeait maison"),
    "birthplace": "born birth native birthplace nativity né née nés nées naquit naissance natal natale natif",
}
RELATION = {22: "parent", 25: "parent", 40: "parent", 26: "spouse", 3373: "sibling", 1038: "relative",
            551: "residence", 19: "birthplace"}
_RX = {k: re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(w) for w in sorted(set(v.split()), key=len, reverse=True))
                     + r")(?![\w-])", re.I) for k, v in WORDS.items()}


def name_spans(text: str, names: list[str]) -> list[tuple[int, int]]:
    """(start, end) of every whole-word occurrence of any of ``names`` (3 characters or more), sorted."""
    out = []
    for n in {n for n in names if len(n) >= 3}:
        out += [(m.start(), m.end()) for m in re.finditer(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text)]
    return sorted(out)


def _worded(spans: list[tuple[int, int]], words: list[tuple[int, int]], margin: int) -> list[int]:
    """The starts of the name occurrences a relation word lies within ``margin`` characters of."""
    starts, out = [w[0] for w in words], []
    for s, e in spans:
        i = bisect.bisect_left(starts, s - margin - 64)          # a word starting a little before can end near
        while i < len(words) and words[i][0] <= e + margin:
            ws, we = words[i]
            if we >= s - margin:
                out.append(s)
                break
            i += 1
    return out


def stated(text: str, subject: list[str], value: list[str], pid: int, window: int = 1000,
           margin: int = MARGIN) -> bool:
    """Does the work state the fact: its names within ``window`` of each other, and the relation's word within
    ``margin`` of one of the two?"""
    from world_leak_0144 import near
    a, b = name_spans(text, subject), name_spans(text, value)
    if not a or not b or pid not in RELATION:
        return False
    words = [(m.start(), m.end()) for m in _RX[RELATION[pid]].finditer(text)]
    if not words:
        return False
    wa, wb = _worded(a, words, margin), _worded(b, words, margin)
    return near(wa, [s for s, _ in b], window) or near([s for s, _ in a], wb, window)
