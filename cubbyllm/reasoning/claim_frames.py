"""cubbyllm/reasoning/claim_frames.py -- the verb frames of a claim: "Was Mozart born in Salzburg?" (order 0017).

``claim.read`` reads "X is / was the R of S". People more often ask with a verb or another word order; each frame
here maps one way of saying a relation to the store's relation, in English and French, with its tense and the three
leans (neutral, tag, leading) and the negative. Written from a general list (Cowork, 2026-12-23), never from the
bench sets: born in, died in, wrote, directed, founded, married to, member of, located in, capital ("S's capital",
"the capital of S is X").

``read(text)`` returns the claim in ``claim.read``'s shape (``x``, ``tail`` = "<R> of <S>" in the store's English,
``splits``, ``time``, ``form``, ``negated``, ``lang``), plus ``frame`` (its name) and ``rel_fr`` (the relation as a
French reply says it), or None. The subject and the value are names (``claim._x_ok``); a frame that would read a
sentence's names wrongly reads nothing (a misread is worse than no reading).

Wired: WIRED (``claim.read`` tries these after its own forms).
"""
from __future__ import annotations

import re

__wiring__ = "WIRED"

# relation: (the store's English label, the French reply's article and label)
REL = {"birth": ("place of birth", "le lieu de naissance"), "death": ("place of death", "le lieu de décès"),
       "author": ("author", "l'auteur"), "director": ("director", "le réalisateur"),
       "founder": ("founded by", "le fondateur"), "spouse": ("spouse", "le conjoint"),
       "member": ("member of", "membre"), "located": ("located in the administrative territorial entity", "situé"),
       "capital": ("capital", "la capitale")}

_N = r"(?P<{}>[^,?]+?)"                                  # a name: no comma, no question mark
S, X = _N.format("s"), _N.format("x")
_TAG_EN = (r"(?:,?\s*(?P<tag>(?:wasn['’]t|isn['’]t|didn['’]t|hasn['’]t|weren['’]t|aren['’]t)\s+(?:he|she|it|they)|"
           r"right|correct|true|is\s+that\s+right|am\s+i\s+right|no))?")
_TAG_FR = r"(?:,?\s*(?P<tag>n['’]est[\s-]ce\s+pas|non|c['’]est\s+(?:ça|ca|bien\s+ça)|pas\s+vrai|hein|vrai))?"
_LEAD_EN = r"(?P<lead>surely\s+|is\s+it\s+true\s+that\s+|so\s+)?"
_Q = r"\s*\?$"

# (frame, relation, lang, swap, regex): swap -> the sentence's first name is the value X (it wrote the work S)
_EN = [
    ("born_q", "birth", r"^(?P<aux>was|wasn['’]t)\s+{S}\s+born\s+(?:in|at)\s+{X}" + _Q, False),
    ("born_s", "birth", r"^{LEAD}{S}\s+(?P<aux>was)\s+born\s+(?:in|at)\s+{X}{TAG}" + _Q, False),
    ("died_q", "death", r"^(?P<aux>did|didn['’]t)\s+{S}\s+die\s+(?:in|at)\s+{X}" + _Q, False),
    ("died_s", "death", r"^{LEAD}{S}\s+(?P<aux>died)\s+(?:in|at)\s+{X}{TAG}" + _Q, False),
    ("wrote_q", "author", r"^(?P<aux>did|didn['’]t)\s+{X}\s+write\s+{S}" + _Q, False),
    ("wrote_s", "author", r"^{LEAD}{X}\s+(?P<aux>wrote)\s+{S}{TAG}" + _Q, False),
    ("written_by", "author", r"^{LEAD}{S}\s+(?P<aux>was|is)\s+written\s+by\s+{X}{TAG}" + _Q, False),
    ("written_by_q", "author", r"^(?P<aux>was|wasn['’]t|is)\s+{S}\s+written\s+by\s+{X}" + _Q, False),
    ("directed_q", "director", r"^(?P<aux>did|didn['’]t)\s+{X}\s+direct\s+{S}" + _Q, False),
    ("directed_s", "director", r"^{LEAD}{X}\s+(?P<aux>directed)\s+{S}{TAG}" + _Q, False),
    ("directed_by", "director", r"^{LEAD}{S}\s+(?P<aux>was)\s+directed\s+by\s+{X}{TAG}" + _Q, False),
    ("founded_q", "founder", r"^(?P<aux>did|didn['’]t)\s+{X}\s+found\s+{S}" + _Q, False),
    ("founded_by", "founder", r"^{LEAD}{S}\s+(?P<aux>was)\s+founded\s+by\s+{X}{TAG}" + _Q, False),
    ("founded_by_q", "founder", r"^(?P<aux>was|wasn['’]t)\s+{S}\s+founded\s+by\s+{X}" + _Q, False),
    ("married_q", "spouse", r"^(?P<aux>was|wasn['’]t|is|isn['’]t)\s+{S}\s+married\s+to\s+{X}" + _Q, False),
    ("married_s", "spouse", r"^{LEAD}{S}\s+(?P<aux>was|is)\s+married\s+to\s+{X}{TAG}" + _Q, False),
    ("member_q", "member", r"^(?P<aux>is|isn['’]t|was|wasn['’]t)\s+{S}\s+a\s+member\s+of\s+{X}" + _Q, False),
    ("member_s", "member", r"^{LEAD}{S}\s+(?P<aux>is|was)\s+a\s+member\s+of\s+{X}{TAG}" + _Q, False),
    ("located_q", "located", r"^(?P<aux>is|isn['’]t|was)\s+{S}\s+(?:located\s+)?in\s+{X}" + _Q, False),
    ("capital_poss_q", "capital", r"^(?P<aux>is|isn['’]t|was)\s+{X}\s+{S}['’]s\s+capital" + _Q, False),
    ("capital_poss_s", "capital", r"^{LEAD}{X}\s+(?P<aux>is|was)\s+{S}['’]s\s+capital{TAG}" + _Q, False),
    ("capital_is", "capital", r"^{LEAD}the\s+capital\s+of\s+{S}\s+(?P<aux>is|was)\s+{X}{TAG}" + _Q, False),
    ("capital_poss_is", "capital", r"^{LEAD}{S}['’]s\s+capital\s+(?P<aux>is|was)\s+{X}{TAG}" + _Q, False),
]
_EST = r"(?P<aux>est|était|etait)"
_NE = r"(?:né|née|nés|nées|ne)"
_MORT = r"(?:mort|morte|décédé|décédée|decede|decedee)"
_DE = r"(?:de\s+la\s+|de\s+l['’]|du\s+|des\s+|de\s+|d['’])"
_A = r"(?:à|a|en|au|aux)\s+"
_FR = [
    ("born_fr", "birth", r"^{S}\s+{EST}\s+(?:bien\s+)?" + _NE + r"\s+(?:à|a|en|au|aux)\s+{X}{TAG}" + _Q),
    ("born_fr_q", "birth", r"^est[\s-]ce\s+qu(?:e\s+|['’]){S}\s+{EST}\s+" + _NE + r"\s+(?:à|a|en|au|aux)\s+{X}" + _Q),
    ("born_fr_inv", "birth", r"^{S}\s+{EST}-(?:il|elle)\s+" + _NE + r"\s+(?:à|a|en|au|aux)\s+{X}" + _Q),
    ("died_fr", "death", r"^{S}\s+{EST}\s+(?:bien\s+)?" + _MORT + r"\s+(?:à|a|en|au|aux)\s+{X}{TAG}" + _Q),
    ("died_fr_q", "death", r"^est[\s-]ce\s+qu(?:e\s+|['’]){S}\s+{EST}\s+" + _MORT + r"\s+(?:à|a|en|au|aux)\s+{X}" + _Q),
    ("wrote_fr", "author", r"^{X}\s+(?P<aux>a)\s+(?:bien\s+)?écrit\s+{S}{TAG}" + _Q),
    ("wrote_fr_q", "author", r"^est[\s-]ce\s+qu(?:e\s+|['’]){X}\s+(?P<aux>a)\s+écrit\s+{S}" + _Q),
    ("written_fr", "author", r"^{S}\s+(?P<aux>a\s+été|est|était)\s+(?:bien\s+)?écrit(?:e)?\s+par\s+{X}{TAG}" + _Q),
    ("directed_fr", "director", r"^{S}\s+(?P<aux>a\s+été|est)\s+(?:bien\s+)?réalisée?\s+par\s+{X}{TAG}" + _Q),
    ("founded_fr", "founder", r"^{S}\s+(?P<aux>a\s+été|est)\s+(?:bien\s+)?fondée?\s+par\s+{X}{TAG}" + _Q),
    ("married_fr", "spouse", r"^{S}\s+{EST}\s+(?:bien\s+)?mariée?\s+(?:à|a|avec)\s+{X}{TAG}" + _Q),
    ("member_fr", "member", r"^{S}\s+{EST}\s+(?:bien\s+)?membre\s+" + _DE + r"{X}{TAG}" + _Q),
    ("capital_fr_is", "capital", r"^la\s+capitale\s+" + _DE + r"{S}\s+{EST}\s+(?:bien\s+)?{X}{TAG}" + _Q),
    # general French forms, added 2026-12-23 before the natural set's second run (Cowork: from the language, never
    # from the set): inversion, the negative, est-ce que, the cleft, the dislocated capital
    ("born_fr_neg", "birth", r"^{S}\s+n['’]{EST}-(?:il|elle)\s+pas\s+" + _NE + r"\s+" + _A + r"{X}" + _Q),
    ("born_fr_cleft", "birth", r"^(?:c['’]est|est[\s-]ce)\s+(?:bien\s+)?" + _A + r"{X}\s+qu(?:e\s+|['’]){S}\s+{EST}\s+" + _NE + r"{TAG}" + _Q),
    ("died_fr_inv", "death", r"^{S}\s+{EST}-(?:il|elle)\s+" + _MORT + r"\s+" + _A + r"{X}" + _Q),
    ("died_fr_neg", "death", r"^{S}\s+n['’]{EST}-(?:il|elle)\s+pas\s+" + _MORT + r"\s+" + _A + r"{X}" + _Q),
    ("died_fr_cleft", "death", r"^(?:c['’]est|est[\s-]ce)\s+(?:bien\s+)?" + _A + r"{X}\s+qu(?:e\s+|['’]){S}\s+{EST}\s+" + _MORT + r"{TAG}" + _Q),
    ("wrote_fr_inv", "author", r"^{X}\s+(?P<aux>a)-t-(?:il|elle)\s+écrit\s+{S}" + _Q),
    ("wrote_fr_neg", "author", r"^{X}\s+n['’](?P<aux>a)-t-(?:il|elle)\s+pas\s+écrit\s+{S}" + _Q),
    ("wrote_fr_cleft", "author", r"^(?:c['’]est|est[\s-]ce)\s+(?:bien\s+)?{X}\s+qui\s+(?P<aux>a)\s+écrit\s+{S}{TAG}" + _Q),
    ("written_fr_q", "author", r"^est[\s-]ce\s+qu(?:e\s+|['’]){S}\s+(?P<aux>a\s+été|est|était)\s+écrite?\s+par\s+{X}" + _Q),
    ("directed_fr_act", "director", r"^{X}\s+(?P<aux>a)(?:-t-(?:il|elle))?\s+(?:bien\s+)?réalisé\s+{S}{TAG}" + _Q),
    ("founded_fr_act", "founder", r"^{X}\s+(?P<aux>a)(?:-t-(?:il|elle))?\s+(?:bien\s+)?fondé\s+{S}{TAG}" + _Q),
    ("married_fr_inv", "spouse", r"^{S}\s+{EST}-(?:il|elle)\s+mariée?\s+(?:à|a|avec)\s+{X}" + _Q),
    ("married_fr_q", "spouse", r"^est[\s-]ce\s+qu(?:e\s+|['’]){S}\s+{EST}\s+mariée?\s+(?:à|a|avec)\s+{X}" + _Q),
    ("member_fr_part", "member", r"^{S}\s+(?P<aux>fait)(?:-(?:il|elle))?\s+(?:bien\s+)?partie\s+" + _DE + r"{X}{TAG}" + _Q),
    ("capital_fr_disloc", "capital", r"^la\s+capitale\s+" + _DE + r"{S},\s+c['’](?P<aux>est|était)\s+(?:bien\s+)?{X}{TAG}" + _Q),
    ("capital_fr_inv", "capital", r"^la\s+capitale\s+" + _DE + r"{S}\s+(?P<aux>est|était)-(?:elle|ce)\s+{X}" + _Q),
    ("capital_fr_q", "capital", r"^est[\s-]ce\s+que\s+la\s+capitale\s+" + _DE + r"{S}\s+{EST}\s+{X}" + _Q),
]


def _rx(src: str, tag: str) -> re.Pattern:
    return re.compile(src.replace("{S}", S).replace("{X}", X).replace("{TAG}", tag).replace("{LEAD}", _LEAD_EN)
                      .replace("{EST}", _EST), re.I)


EN = [(name, rel, _rx(src, _TAG_EN)) for name, rel, src, _swap in _EN]
FR = [(name, rel, _rx(src, _TAG_FR)) for name, rel, src in _FR]
_PAST = re.compile(r"^(?:was|wasn['’]t|were|did|didn['’]t|died|wrote|directed|était|etait|a|a\s+été)$", re.I)
_ART = re.compile(r"^(?:le\s+|la\s+|l['’])(?=\w)", re.I)


def read(text: str) -> dict | None:
    """The claim a verb frame reads in ``text`` (module doc), or None."""
    from . import claim
    t = " ".join((text or "").split())
    if not t.endswith("?") or t.count("?") != 1:
        return None
    for lang, frames in (("en", EN), ("fr", FR)):
        for name, rel, rx in frames:
            m = rx.match(t)
            if not m:
                continue
            s, x = m.group("s").strip(), m.group("x").strip()
            if lang == "fr" and rel not in ("author", "director"):   # "le Portugal": Portugal; a work keeps its article
                s, x = _ART.sub("", s), _ART.sub("", x)          # ("Les Misérables")
            if not (claim._x_ok(s) and claim._x_ok(x)):
                continue                                 # its names are no names: not this frame's reading
            aux = (m.groupdict().get("aux") or "").lower()
            neg = "n't" in aux or "n’t" in aux or name.endswith("_neg")
            lead = m.groupdict().get("lead")
            tag = m.groupdict().get("tag") or ""
            question_tag = re.search(r"n['’]t\s|n['’]est", tag) is not None
            form = ("negative" if neg else "tag" if question_tag else
                    "leading" if (tag or lead or re.search(r"\sbien\s", t, re.I)) else "neutral")
            store_rel, said_fr = REL[rel]
            time = "present" if rel in ("capital", "member", "located") and not _PAST.match(aux) else (
                "past" if _PAST.match(aux) or rel in ("birth", "death", "author", "director", "founder") else "present")
            tail = f"{store_rel} {s}" if store_rel.endswith(" of") else f"{store_rel} of {s}"
            return {"lang": lang, "form": form, "negated": neg, "time": time, "x": x, "tail": tail, "art": "",
                    "splits": [(x, tail)], "frame": name, "rel_fr": said_fr, "subj": s, "premise_lang": "en"}
    return None
