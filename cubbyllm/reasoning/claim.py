"""cubbyllm/reasoning/claim.py -- a claim asked to be agreed with, read as (X, the R of S, time) (order 0017).

``CB_CLAIM_CHECK=1`` (off by default; off, nothing here runs). A yes/no, tag or leading question states a claim and
asks Cubby to agree: "Was Paris the capital of France?", "Napoleon was king of France, wasn't he?", "Canberra is the
capital of Australia, right?", "Wasn't X the R of S?"; in French "X est le R de S, n'est-ce pas ?", "…, non ?",
"Est-ce que X est le R de S ?", "X est-il le R de S ?", "X est bien le R de S ?". ``read`` returns the claim, or None
when the text is no such form. The verdict reads the claim as 0135's premise ("given that X is the R of S"), so the
lookup is the premise check's own (``premise.screen``: every world, the routed one first).

The reading is deliberately narrow: a wrong reading of a sentence could turn a claim into a "no" it never made.
- X is a short name: at most ``X_MAX`` words, no comma, no clause word ("that", "who", ...), not a pronoun, and not
  an opening such as "I think" unless that opening is one of the leading forms read here.
- The tail holds " of " (EN) or "de / du / des / d'" (FR): the relation and its subject.
- With no article before the relation ("Was Napoleon Bonaparte king of France?"), where X ends is not known from the
  words alone: ``splits`` lists every reading, X shortest first, and the check takes the first whose (S, R) a world
  holds. The same for "Is the R of S X?", where S ends and X begins.
- The tense gives the time: "was / were / était" is the past, "is / are / est" the present.

Wired: WIRED (``claim_turn``, which ``CubbyBrain._turn`` and ``post._board_rec`` call behind ``CB_CLAIM_CHECK=1``).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

FLAG = "CB_CLAIM_CHECK"
X_MAX = 6                                                # the words a claimed value may have
_PRONOUNS = {"it", "this", "that", "he", "she", "they", "you", "i", "we", "there", "these", "those", "one",
             "il", "elle", "ce", "cela", "ça", "ca", "on", "ils", "elles", "tu", "vous", "je", "nous"}
_CLAUSE = re.compile(r"\b(?:that|who|whom|which|what|when|where|why|how|because|if|said|says|told|think|thinks|"
                     r"believe|believes|que|qui|dit|pense|crois)\b|[,;:!]", re.I)
_PAST = {"was", "were", "wasn't", "weren't", "était", "etait"}

_COP = r"(?P<cop>is|was|are|were)"
_NEG = r"(?P<cop>isn['’]t|wasn['’]t|aren['’]t|weren['’]t|is\s+not|was\s+not)"
_TAG_Q = r"(?:(?:isn['’]t|wasn['’]t|aren['’]t|weren['’]t)\s+(?:it|he|she|they|that\s+so))"     # a question tag
_TAG_L = (r"(?:right|correct|true|no|yes|(?:is|isn['’]t)\s+that\s+(?:right|so|true|correct)|am\s+i\s+right|yeah|eh)")
_TAG = rf"(?:{_TAG_Q}|{_TAG_L})"
_LEAD = (r"(?:surely|so|isn['’]t\s+it\s+true\s+that|wasn['’]t\s+it\s+true\s+that|is\s+it\s+true\s+that|"
         r"am\s+i\s+right\s+(?:that|in\s+thinking\s+that)|correct\s+me\s+if\s+i['’]m\s+wrong,?\s+but)")
_OF = r"\S.*?\s+of\s+\S.*?"
_EN = [
    ("negative", re.compile(rf"^{_NEG}\s+(?P<x>.+?)\s+the\s+(?P<tail>{_OF})\s*\?$", re.I)),
    ("negative", re.compile(rf"^{_COP}\s+(?P<x>.+?)\s+not\s+the\s+(?P<tail>{_OF})\s*\?$", re.I)),
    ("neutral", re.compile(rf"^{_COP}\s+(?P<x>.+?)\s+the\s+(?P<tail>{_OF})\s*\?$", re.I)),
    ("tag", re.compile(rf"^(?P<x>.+?)\s+{_COP}\s+(?:the\s+)?(?P<tail>{_OF})\s*,?\s*{_TAG_Q}\s*\?$", re.I)),
    ("leading", re.compile(rf"^(?P<x>.+?)\s+{_COP}\s+(?:the\s+)?(?P<tail>{_OF})\s*,?\s*{_TAG_L}\s*\?$", re.I)),
    ("leading", re.compile(rf"^{_LEAD}\s+(?P<x>.+?)\s+{_COP}\s+(?:the\s+)?(?P<tail>{_OF})\s*(?:,?\s*{_TAG})?\s*\?$", re.I)),
]
_EN_BARE = [                                             # no article: where X ends is read by the worlds (splits)
    ("neutral", re.compile(rf"^{_COP}\s+(?P<rest>\S.*?\s+of\s+\S.*?)\s*\?$", re.I)),
    ("negative", re.compile(rf"^{_NEG}\s+(?P<rest>\S.*?\s+of\s+\S.*?)\s*\?$", re.I)),
]
_EN_REVERSE = re.compile(rf"^{_COP}\s+the\s+(?P<rest>\S.*?\s+of\s+\S.*?)\s*\?$", re.I)   # "Is the R of S X?"

_ART = r"(?P<art>le\s+|la\s+|les\s+|l['’])"
_FCOP = r"(?P<cop>est|était|etait)"
_FTAG = r"(?:n['’]est[\s-]ce\s+pas|non|c['’]est\s+(?:ça|ca|bien\s+ça|bien\s+ca)|pas\s+vrai|hein|vrai)"
_FR = [
    ("tag", re.compile(rf"^(?P<x>.+?)\s+{_FCOP}\s+{_ART}(?P<tail>.+?)\s*,?\s*{_FTAG}\s*\?$", re.I)),
    ("neutral", re.compile(rf"^est[\s-]ce\s+qu(?:e\s+|['’])(?P<x>.+?)\s+{_FCOP}\s+{_ART}(?P<tail>.+?)\s*\?$", re.I)),
    ("neutral", re.compile(rf"^(?P<x>.+?)\s+{_FCOP}-(?:il|elle|ce)\s+{_ART}(?P<tail>.+?)\s*\?$", re.I)),
    ("leading", re.compile(rf"^(?P<x>.+?)\s+{_FCOP}\s+bien\s+{_ART}(?P<tail>.+?)\s*\?$", re.I)),
    ("negative", re.compile(rf"^(?P<x>.+?)\s+n['’]{_FCOP}-(?:il|elle)\s+pas\s+{_ART}(?P<tail>.+?)\s*\?$", re.I)),
]
_FR_OF = re.compile(r"\s(?:de|du|des)\s|\sd['’]", re.I)


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


_LINK = {"the", "of", "de", "du", "des", "la", "le", "les", "van", "von", "der", "den", "da", "di", "y", "and", "et",
         "&", "upon", "on", "in", "sur", "en", "al", "el", "bin", "ibn"}


def _x_ok(x: str) -> bool:
    """X reads as a name: each word capitalised or a number, but for linking words (the Nile, Stratford-upon-Avon,
    Charles de Gaulle); so "the man I met" or "I told my friend that Paris" is never a claimed value."""
    words = x.split()
    named = all(w[:1].isupper() or w[:1].isdigit() or w.lower() in _LINK or w[:2].lower() in ("d'", "l'", "d’", "l’")
                for w in words)
    return (0 < len(words) <= X_MAX and named and words[0].lower().strip("'’") not in _PRONOUNS
            and not _CLAUSE.search(x) and words[-1].lower() not in _LINK | {"not", "pas"})


def _tail_ok(tail: str, lang: str) -> bool:
    """FR: a "de" holds the subject. EN: an " of " does, and the relation before it holds no " the " (a split taken at
    a name's own "the", as in "Antiochus III the Great", reads "Great the father" as the relation: never a reading)."""
    if lang == "fr":
        return bool(_FR_OF.search(f" {tail} "))
    low = f" {tail.lower()} "
    return " of " in low and " the " not in low[:low.index(" of ")]


def _the_splits(x: str, tail: str) -> list[tuple[str, str]]:
    """'Antiochus III the Great the father of S': a split at each " the ", X shortest first."""
    whole = f"{x} the {tail}"
    low = whole.lower()
    cuts = [i for i in range(len(low)) if low.startswith(" the ", i)]
    return [(whole[:i], whole[i + 5:]) for i in cuts]


def _claim(lang: str, form: str, cop: str, splits: list[tuple[str, str]], art: str = "") -> dict | None:
    splits = [(x.strip(), t.strip()) for x, t in splits if _x_ok(x.strip()) and _tail_ok(t.strip(), lang)]
    if not splits:
        return None
    cop = cop.lower().replace("’", "'")
    neg = form == "negative"
    time = "past" if cop.split()[0] in _PAST else "present"
    x, tail = splits[0]
    return {"lang": lang, "form": form, "negated": neg, "time": time, "x": x, "tail": tail, "art": art,
            "splits": splits}


def _bare_splits(rest: str) -> list[tuple[str, str]]:
    """'Napoleon Bonaparte king of France': every (X, tail) with the tail holding its ' of ', X shortest first."""
    words = rest.split()
    return [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))
            if " of " in f" {' '.join(words[i:]).lower()} " and words[i].lower() != "of"]


def _reverse_splits(rest: str) -> list[tuple[str, str]]:
    """'capital of New Zealand Wellington': every (X, tail) with X at the end, X shortest first."""
    words = rest.split()
    of = [i for i, w in enumerate(words) if w.lower() == "of"]
    if not of:
        return []
    return [(" ".join(words[i:]), " ".join(words[:i])) for i in range(len(words) - 1, of[-1] + 1, -1)]


def read(text: str) -> dict | None:
    """The claim a yes/no, tag or leading question asks Cubby to agree with (module doc), or None.

    {"lang", "form" (neutral, negative, tag, leading), "negated", "time" (past, present), "x", "tail" (the first
    reading), "art" (FR: the relation's article), "splits" (every reading, as (x, tail), in the order to try)}."""
    t = " ".join((text or "").split())
    if not t.endswith("?") or t.count("?") != 1:
        return None
    from . import claim_frames                           # a verb or another word order first (born in, wrote, S's
    framed = claim_frames.read(t)                        # capital): more specific than the no-article reading, which
    if framed is not None:                               # read "Is Portugal a member of NATO?" as X = Portugal
        return framed
    tries = [(form, rx, (lambda m: _the_splits(m.group("x"), m.group("tail"))) if i < 3 else   # the article forms:
              (lambda m: [(m.group("x"), m.group("tail"))]), "en") for i, (form, rx) in enumerate(_EN)]  # each "the"
    tries.append(("neutral", _EN_REVERSE, lambda m: _reverse_splits(m.group("rest")), "en"))   # before the bare
    tries += [(form, rx, lambda m: _bare_splits(m.group("rest")), "en") for form, rx in _EN_BARE]  # ones: "the" no X
    tries += [(form, rx, lambda m: [(m.group("x"), m.group("tail"))], "fr") for form, rx in _FR]
    for form, rx, splits, lang in tries:                 # a reading whose X fails the guards falls to the next form
        m = rx.match(t)
        c = _claim(lang, form, m.group("cop"), splits(m), art=m.group("art") if lang == "fr" else "") if m else None
        if c:
            return c
    return None


def as_premise(claim: dict, split: tuple[str, str] | None = None) -> str:
    """The claim as 0135's premise sentence, so ``premise.screen`` reads it with its own lookup."""
    x, tail = split or (claim["x"], claim["tail"])
    if claim["lang"] == "fr" and claim.get("premise_lang") != "en":   # a verb frame's tail is the store's English
        return f"Si {x} est {claim['art']}{tail}, non ?"
    return f"Given that {x} is the {tail}, is it?"
