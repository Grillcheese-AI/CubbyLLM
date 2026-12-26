"""validation/builders/frames_articles_0144.py -- order 0144: a frame's labels said with their articles (Cowork, 2026-12-24).

The article each label takes comes from ``articles_0144``'s counted table ("the" or none in English; le, la, l', les or
none in French). In French, a label after de or à is contracted as French does: du, de la, de l', des; au, à la, à l',
aux. A class after {a} or {un} ("is a country", "est un pays") takes no definite article; {un} is un or une by the
class's counted gender. A label after a colon needs no article.

``apply`` returns the frame with the subject in place and the value's words, or None when the frame needs an article
the table does not cover (an uncovered label): the shard then uses another frame, never a wrong sentence.

``bare_subject`` (Cowork, 2026-12-25 23:49, ruling 4 amended): an uncovered subject takes no article when its class
(``subject_class``: a person, or a taxon named in Latin, "Genus species") was measured to take none at least 99% of
the time on the covered subjects in that language. The caller measures and decides; a value never takes a default.

Wired: STANDALONE (``frames_0144.say`` calls it when given a table).
"""
from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from articles_0144 import bare  # noqa: E402

__wiring__ = "STANDALONE"

VOWEL = "aeiouyéèêàâîôûœ"                           # an h is mostly aspirated in names: de Hambourg
LATIN = re.compile(r"^[A-Z][a-z]+(?: [a-z][a-z-]+){1,2}$")   # "Genus species" or "Genus species subspecies"


def subject_class(kind: str, label: str) -> str | None:
    """The subject's class for a default article: "person", "latin" (a taxon named in Latin), or None."""
    if kind == "person":
        return "person"
    return "latin" if kind == "taxon" and LATIN.match(label or "") else None


def form(label: str, lang: str, arts: dict):
    """``(article, bare label, gender)`` from the table; None: the label is uncovered."""
    b = bare(label, lang)
    row = (arts.get(lang) or {}).get(b) or {}
    return (row["article"], b, row.get("gender")) if row.get("article") else None


def with_article(a: str, b: str, lang: str, prep: str = "") -> str:
    """``b`` with its article ``a``, after the French preposition ``prep`` ("", "de" or "à") as French contracts it."""
    if lang == "en":
        return ("the " + b) if a == "the" else b
    base = {"le": "le " + b, "la": "la " + b, "l'": "l'" + b, "les": "les " + b}.get(a, b)
    if prep == "de":
        return {"le": "du " + b, "les": "des " + b}.get(a) or (("d'" if a == "none" and b[:1].lower() in VOWEL
                                                                else "de ") + base)
    if prep == "à":
        return {"le": "au " + b, "les": "aux " + b}.get(a) or ("à " + base)
    return base


def _o_mode(t: str, lang: str, entity: bool) -> str:
    if not entity:
        return "bare"                                # a date, a number, a string: as it is
    if "{a} {o}" in t or "{un} {o}" in t:
        return "class"
    if ": {o}" in t:
        return "bare"
    if lang == "fr" and " à {o}" in t:
        return "à"
    if lang == "fr" and " de {o}" in t:
        return "de"
    return "plain"


def apply(t: str, s: str, o: str, entity: bool, lang: str, arts: dict, bare_subject: bool = False):
    """``(frame with the subject in place, the value's words)`` or None (an article the table does not cover)."""
    fs = form(s, lang, arts)
    if fs is None and bare_subject:                  # an uncovered subject whose class takes none (measured)
        fs = ("none", bare(s, lang), None)
    if fs is None:
        return None
    mode = _o_mode(t, lang, entity)
    fo = form(o, lang, arts) if mode != "bare" else None
    if mode != "bare" and fo is None:
        return None
    if lang == "fr":
        t = t.replace(" à {s}", " " + with_article(fs[0], fs[1], lang, "à"))
        t = t.replace("{de_s}", with_article(fs[0], fs[1], lang, "de"))
    t = t.replace("{s}", with_article(fs[0], fs[1], lang))
    if mode == "bare":
        return t, o
    if mode == "class":
        if "{un}" in t:
            if fo[2] not in ("m", "f"):
                return None
            t = t.replace("{un}", "un" if fo[2] == "m" else "une")
        return t, fo[1]
    if mode in ("à", "de"):
        t = t.replace(f" {mode} {{o}}", " {o}")
        return t, with_article(fo[0], fo[1], lang, mode)
    return t, with_article(fo[0], fo[1], lang)


__all__ = ["apply", "form", "with_article"]
