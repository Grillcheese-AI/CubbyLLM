"""cubbyllm/speech/reply_lang.py -- order 0166 (CB_REPLY_LANG=1): the reply speaks the question's language, whatever
the names in it.

**One reader a turn** (`read`): the question with every name the placement found taken out (the subject, the seed, the
walk's entities, a claim's value), then `guess_lang` on what is left. It is set once on the record as ``lang`` (`of`),
and every reply kind reads that field:
- the refusal's line (`keep`: the facts' ``dont_know_line``; on the board door the loop gave a refusal no line, and
  the board's English one stood in);
- the disagreement, the claim's lines, the premise's;
- the loop's ask-backs (`keep`);
- the answer lines that had only an English wording ("as of", the hedge, an event's date, the class walk, the
  namesakes' lines). Their French twins are the table `LINES`, word for word.

**When the placement found no name** (Cowork, 2026-12-26, 15:58; written after the count's 7 rows were seen, and
checked on the same 467 no-name questions, 467 right): the question with every capitalized word taken out instead.

**When what is left is too little to read** (one rule on both paths: Cowork, 16:06 and 16:10; written after four short
forms were seen, 4 of 4, still 467 of 467; no spent row with a name takes it):
- two words or more left: `guess_lang` on them;
- else a lone function word of one language ("Et", "Ou", "And", "Or"), the one word left or the question's first:
  that language;
- else the question's first word put back with what is left, read by `guess_lang` ("Who Désiré Dihau?": "Who").

**A date in French** (order 0169, with ``CB_DATE_PRECISION=1`` too; Cowork's ruling A): at `keep`, a French record's
certified answer that has a French form ("the 12th century": « le XIIe siècle ») is said in it
(`date_precision.in_french`).

**Off** (the default): no ``lang`` on a record, no line added, every line as it was.

Wired: WIRED (`ask_memory._keep` and `_checked`, `worlds_agree.check`, `ask_class.check`, `ask_namesake_answer`,
`ask_source_namesakes`, `ask_claims.branch_clarify`, `statement_time.say_ended`, `claim_turn`, `premise`).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

LONE = {"et": "fr", "ou": "fr", "alors": "fr", "puis": "fr", "and": "en", "or": "en", "so": "en", "then": "en"}

LINES = {                                      # key: (English, French). The English is the line as it was, word for word
    "as_of": ("As of {y}, {x}.", "En date de {y} : {x}."),
    "changed": (" Reports on {day} say this may have changed.", " Des articles du {day} disent que cela a pu changer."),
    "tradition": ("According to tradition, {}.", "Selon la tradition, {}."),
    "approx": ("Around {}.", "Vers {}."),
    "ad": ("AD {}", "{} apr. J.-C"),             # (no last dot: every event line ends on its own)
    "class": ("{x}, where {v} is.", "{x}, où se trouve {v}."),
    "also": ("If you meant something else, there is also {parts}. Want to know about {which}?",
             "Si vous pensiez à autre chose, il existe aussi {parts}. Voulez-vous en savoir plus sur {which} ?"),
    "also_one": ("{a} named {lab}{many}", "{lab} ({kind}{many})"),
    "also_many": (" ({n} of them)", ", {n} entrées"),
    "also_and": (" and ", " et "),
    "also_which": (("it", "one of them"), ("celui-ci", "l'un d'eux")),
    "dont_know_item": ("I do not know", "je ne sais pas"),
    "which_one": ("Which one do you mean?", "Lequel voulez-vous dire ?"),
    "which_hop": ("{ent} has more than one {rel}. Which one do you mean?",
                  "{ent} a plus d'une valeur pour {rel}. Laquelle voulez-vous dire ?"),
    "leads_to": ("leads to {}", "mène à {}"),
    "or": (" or ", " ou "),
    "no_way_on": ("the store has no way on from {}", "la base de faits ne mène nulle part depuis {}"),
    "not_certified": ("the VM did not certify this path", "la VM n'a pas certifié ce chemin"),
}
_facts = None


def on() -> bool:
    return os.environ.get("CB_REPLY_LANG") == "1"


def line(key: str, lang: str | None) -> str:
    """A line of `LINES` in `lang` (English when None or not French)."""
    en, fr = LINES[key]
    return fr if lang == "fr" else en


def twin(english: str, lang: str | None) -> str:
    """The French twin of an English line of `LINES` when `lang` is French; else the line as given."""
    if lang == "fr":
        for en, fr in LINES.values():
            if en == english:
                return fr
    return english


def _words(name: str) -> list[str]:
    return re.findall(r"[^\W_]+", str(name or ""))


def drop_names(text: str, names) -> str:
    """`text` without each name: whole first (any case, any separator between its words: "Jean-Baptiste" for the seed
    "jean baptiste"), then each of its words where the text writes it with a capital ("La Salle" for the seed
    "rene robert cavelier sieur de la salle"; "la capitale" keeps its "la")."""
    out = str(text or "")
    names = sorted({" ".join(_words(n)) for n in names or () if _words(n)}, key=len, reverse=True)
    for n in names:
        out = re.sub(r"(?<![^\W_])" + r"[\W_]+".join(map(re.escape, n.split())) + r"(?![^\W_])", " ", out, flags=re.I)
    for n in names:
        for w in n.split():
            if len(w) > 1:
                out = re.sub(rf"(?<![^\W_]){re.escape(w)}(?![^\W_])", lambda m: " " if m.group(0)[:1].isupper()
                             else m.group(0), out, flags=re.I)
    return " ".join(out.split())


def caps_out(text: str) -> str:
    """`text` without its capitalized words (the first one too): the no-name rule's reading."""
    return " ".join(w for w in re.findall(r"[^\W_]+|[^\w\s]+", str(text or "")) if not w[:1].isupper())


def _short(question: str, rest: str) -> str:
    """Under two words left (both paths): a lone function word, the one left or the question's first, gives its
    language; else the first word back with what is left."""
    from .identity import guess_lang
    left, first = _words(rest), (_words(question) or [""])[0]
    for w in left[:1] + [first]:
        if w.lower() in LONE:
            return LONE[w.lower()]
    return guess_lang(f"{first} {rest}") if first else guess_lang(question or "")


def read(question: str, names) -> str:
    """The question's language, its names taken out (the module's docstring gives the fallbacks)."""
    from .identity import guess_lang
    rest = drop_names(question, names) if names else caps_out(question)   # no name found: its capitalized words out
    from . import turn_lang                              # order 0173 (CB_TALK_ROUTE=1): what is left, by its characters
    if turn_lang.on():                                   # (short turns too); off, as before
        return turn_lang.read(rest if _words(rest) else question or "")
    return guess_lang(rest) if len(_words(rest)) >= 2 else _short(question, rest)


def names_of(rec: dict) -> list[str]:
    """The names a loop record's placement found: its seed, the walk's entities, the subject the worlds check named."""
    rec = rec or {}
    out = [rec.get("seed")] + list(rec.get("entities") or []) + [(rec.get("worlds_agree") or {}).get("subject")]
    return [str(x) for x in out if x]


def of(rec: dict, question: str | None = None, names=()) -> str | None:
    """The record's ``lang``, read once and set on it; None when the flag is off (the caller's line as it was)."""
    if not on():
        return None
    if rec.get("lang") not in ("en", "fr"):
        rec["lang"] = read(question if question is not None else rec.get("question") or "",
                           list(names) + names_of(rec))
    return rec["lang"]


def dont_know(lang: str) -> str:
    """The facts' ``dont_know_line`` in `lang` (the line the chat and the claim path say)."""
    global _facts
    from .identity import T, load_facts
    if _facts is None:
        _facts = load_facts()
    return T(_facts, "dont_know_line", lang)


def _fr_branch(cl: dict) -> None:
    ent, rel = cl.pop("parts")
    cl["question"] = line("which_hop", "fr").format(ent=ent, rel=rel)
    for c in cl.get("choices") or []:
        d = str(c.get("detail") or "")
        if d.startswith("leads to "):
            c["detail"] = line("leads_to", "fr").format(d[len("leads to "):].replace(" or ", line("or", "fr")))
        elif d.startswith("the store has no way on from "):
            c["detail"] = line("no_way_on", "fr").format(d[len("the store has no way on from "):])
        elif d == LINES["not_certified"][0]:
            c["detail"] = line("not_certified", "fr")


def keep(rec: dict, question: str | None = None) -> None:
    """At the loop's keep, under the flag: the record's ``lang``; an ask-back the loop wrote in English, in French
    when the question is; a refusal with no line of its own, the facts' line (``dont_know`` set, so no door counts it
    spoken). Off: nothing. Order 0173 (``CB_TALK_ROUTE=1``, this flag off): the refusal's line only, in the language
    `turn_lang.read` gives the question, so the board never falls back on its English one; no ``lang`` set."""
    lang = of(rec, question)
    if lang is None:
        from . import turn_lang
        if turn_lang.on() and _no_line(rec, rec.get("clarify")):
            rec["reply"], rec["dont_know"] = dont_know(turn_lang.read(question or rec.get("question") or "")), True
        return
    cl = rec.get("clarify")
    if isinstance(cl, dict) and "parts" in cl:
        _fr_branch(cl) if lang == "fr" else cl.pop("parts")
    elif isinstance(cl, dict) and lang == "fr" and cl.get("question") == LINES["which_one"][0]:
        cl["question"] = line("which_one", "fr")
    if _no_line(rec, cl):
        rec["reply"], rec["dont_know"] = dont_know(lang), True
    if lang == "fr":
        from ..sources import date_precision            # order 0169 (CB_DATE_PRECISION=1): a date in French
        date_precision.in_french(rec)


def _no_line(rec: dict, cl) -> bool:
    """A refusal the loop gave no line: no answer, not verified, no reply, no ask-back, no prose."""
    return rec.get("answer") is None and not rec.get("verified") and not rec.get("reply") and not cl and not rec.get("prose")


__all__ = ["LINES", "LONE", "caps_out", "dont_know", "drop_names", "keep", "line", "names_of", "of", "on", "read", "twin"]
