"""cubbyllm/worlds/firm/lexicon_mount.py -- the other language, from a mounted lexicon (order 0139; ``CB_FIRM_LEXICON=1``).

Cowork, 2026-12-23 17:46 and 17:52: a header's words, and its column concepts' ask-words, get their French or English
equivalents at mount time from one bilingual source, never from a hand list. Two sources, both already on disk:
- **WordNet 3.0 joined with WOLF 1.0b4** (``lexicon_en_fr.jsonl``, its own component, licences and notice beside it):
  nouns only; a word's equivalents are the other language's literals of the noun synsets holding it; a word with
  more than ``LIMIT`` noun synsets is left alone (fixed at 5 by Cowork, never tuned on a firm); a multi-word literal
  is never split, so it is left out.
- **Wikidata's property labels and aliases** (``wikidata_properties_en_fr.json``, CC0), for relation words (a start,
  an end, a cost): a header that is, whole, a property's label or alias (either language) gets the property's
  single-word labels and aliases in the other language, when at most ``LIMIT`` properties carry it.
A header word takes only the other language's words: a spelling that is an English noun is read as English, else as
French (so the English "fee" never takes the French "fee", a fairy).
WOLF was built automatically and is noisy ("comptable" for "able"). What keeps a bad widening from speaking is on the
VM's side: the kind check, the no-echo check and the place read again; a widening that names two columns refuses.
The words added are counted apart from ``binder.FITTED`` and the concepts (``TypedFirm.widened``).

Wired: STANDALONE (read by ``typed`` at mount, behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

import functools
import json
import os
from collections import defaultdict

from . import words as W

__wiring__ = "STANDALONE"

FLAG = "CB_FIRM_LEXICON"
LIMIT = 5                       # Cowork 17:52: more than 5 noun synsets (or properties) and the word is left alone


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


def _single(w: str) -> bool:
    return bool(w) and " " not in w and "_" not in w and "-" not in w.strip("-")


@functools.lru_cache(maxsize=1)
def _wordnet() -> tuple[dict[str, frozenset[str]], dict[str, frozenset[str]]]:
    """(English noun -> its French single-word literals, French literal -> its English single-word lemmas), over the
    noun synsets holding the word in its own language; a word in more than ``LIMIT`` of them has no entry."""
    from cubbyllm.local_paths import data_dir
    syn = {"en": defaultdict(list), "fr": defaultdict(list)}
    path = data_dir("lexicon_en_fr.jsonl")
    if not path.exists():                                # the flag on and no lexicon: say so, never read without it
        raise FileNotFoundError(f"{FLAG}=1 but the lexicon is not at {path} (set CUBBY_DATA)")
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            s = json.loads(line)
            if s.get("pos") != "n":
                continue
            en = [W.fold(x) for x in s.get("en", [])]
            fr = [W.fold(x) for x in s.get("fr", [])]
            for w in en:
                syn["en"][w].append(fr)
            for w in fr:
                syn["fr"][w].append(en)
    maps = []
    for lang in ("en", "fr"):
        m = {}
        for w, others in syn[lang].items():
            if _single(w) and len(others) <= LIMIT:
                got = frozenset(x for o in others for x in o if _single(x) and x != w)
                if got:
                    m[w] = got
        maps.append(m)
    maps.append(frozenset(syn["en"]))                     # every English noun, for the language a word is read in
    return tuple(maps)


@functools.lru_cache(maxsize=1)
def _properties() -> dict[str, frozenset[str]]:
    """folded label or alias (whole) -> the OTHER language's single-word labels and aliases of its properties, when
    at most ``LIMIT`` properties carry it."""
    from cubbyllm.local_paths import data_dir
    path = data_dir("wikidata_properties_en_fr.json")
    if not path.exists():
        raise FileNotFoundError(f"{FLAG}=1 but the property table is not at {path} (set CUBBY_DATA)")
    props = json.loads(path.read_text(encoding="utf-8"))["properties"]
    hits: dict[str, list[set[str]]] = defaultdict(list)
    for p in props.values():
        names = {lang: {W.fold(x) for x in [p.get("label", {}).get(lang) or ""] + list(p.get("aliases", {}).get(lang, []))}
                 - {""} for lang in ("en", "fr")}
        for lang, other in (("en", "fr"), ("fr", "en")):
            for n in names[lang]:
                hits[n].append(names[other])
    return {n: frozenset(x for o in many for x in o if _single(x) and x != n)
            for n, many in hits.items() if len(many) <= LIMIT}


def widen(header: str, ask_words: set[str]) -> set[str]:
    """The stems a header gains from the lexicon: its words' and its ask-words' other-language equivalents, and its
    property's single-word names. Empty when the flag is off."""
    if not on() or not header:
        return set()
    en2fr, fr2en, english = _wordnet()
    words = {t for t in W.tokens(header) if t not in W.STOP and not any(c.isdigit() for c in t) and len(t) > 2}
    words |= {W.fold(a) for a in ask_words}
    got: set[str] = set()                                # the other language only: a spelling that is an English
    for w in words:                                      # noun is read as English, else as French ("fee", not "fee")
        got |= en2fr.get(w, frozenset()) if w in english else fr2en.get(w, frozenset())
    got |= _properties().get(" ".join(W.fold(header).split()), frozenset())
    return {W.stem(x) for x in got if x not in W.STOP} - {W.stem(w) for w in words}
