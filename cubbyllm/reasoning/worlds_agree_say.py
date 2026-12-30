"""cubbyllm/reasoning/worlds_agree_say.py -- the reply line of a turn `worlds_agree` refused (order 0163, item 1b), in
English and French, under ``CB_WORLDS_AGREE=1`` (only `worlds_agree.check` calls it).

- ``worlds_disagree`` (Cowork's wording, 05:02): "My sources disagree: {A} according to {world A}, {B} according to
  {world B}." / « Mes sources ne concordent pas : {A} selon {monde A}, {B} selon {monde B}. » Every value shown, each
  with its world, in the order the record shows them.
- ``subject_in_doubt`` (2c amended: the side placed as the asked subject only, and the reply says the other world's
  entry may be another person; the wording approved by Cowork, 06:19): "I can't confirm this one: {A}
  according to {world A}, but the entry under that name in {world B} may be another person." / « Je ne peux pas le
  confirmer : {A} selon {monde A}, mais l'entrée à ce nom dans {monde B} est peut-être celle d'une autre personne. »
- **A world's name** is its own ``display`` ({"en", "fr"}) when it carries one. No world does today, so `DISPLAY`
  holds them by world name, as Cowork approved them (2026-12-26, 06:19: the wiki world "my encyclopedia", not
  "graph": a person reading the chat shouldn't need the word). None is a source's name (the reply never names a
  source: `speech.audience.SOURCE_NAMES`, the mouth's guard). A world in neither is "another of my sources".
- **A date** a world writes as ISO ("1870-09-18") or the store says ("18 September 1870", "86 BC") is said in the
  line's language ("18 September 1870", « 18 septembre 1870 »); the record keeps each value as its world holds it.
- **The language** is the question's (`speech.identity.guess_lang`, the brain's own guess).

Wired: WIRED (`worlds_agree.check`).
"""
from __future__ import annotations

from .worlds_agree_rules import ISO, MONTHS, SAID, as_date

__wiring__ = "WIRED"

DISPLAY = {"wiki": {"en": "my encyclopedia", "fr": "mon encyclopédie"},
           "wikidata": {"en": "my reference database", "fr": "ma base de référence"}}
OTHER = {"en": "another of my sources", "fr": "une autre de mes sources"}
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
        "décembre")


def name(world, lang: str) -> str:
    """A world's display name in the language: its own ``display``, else `DISPLAY` by its name, else `OTHER`."""
    own = getattr(world, "display", None) if not isinstance(world, str) else None
    table = own if isinstance(own, dict) else DISPLAY.get(world if isinstance(world, str) else getattr(world, "name", ""))
    return (table or OTHER).get(lang) or (table or OTHER)["en"]


def said(value, lang: str) -> str:
    """A value as the line says it: a date (ISO, or said in English) in the line's language, anything else as it is."""
    text = str(value).strip()
    got = as_date(text) if ISO.match(text) or SAID.match(text) else None
    if got is None:
        from ..sources import date_precision as D       # order 0169 (CB_DATE_PRECISION=1): "le XIIe siècle"
        return D.fr(text) if lang == "fr" and D.on() else str(value)
    y, mo, d = got
    year = f"{-y} BC" if y < 0 and lang != "fr" else f"{-y} av. J.-C." if y < 0 else str(y)
    if not mo:
        return year
    if not 1 <= mo <= 12:
        return str(value)
    month = MOIS[mo - 1] if lang == "fr" else MONTHS[mo - 1]
    if not d:
        return f"{month} {year}"
    return f"{'1er' if lang == 'fr' and d == 1 else d} {month} {year}"


def line(reason: str, shown: list, other: list, lang: str) -> str:
    """The reply for a refusal: `shown` [(value, world name)], `other` the world names of the side in doubt."""
    fr = lang == "fr"
    by = " selon " if fr else " according to "
    parts = [f"{said(v, lang)}{by}{name(w, lang)}" for v, w in shown]
    if reason == "worlds_disagree":
        return ("Mes sources ne concordent pas : " if fr else "My sources disagree: ") + ", ".join(parts) + "."
    there = name(other[0], lang) if other else name("", lang)
    if fr:
        return f"Je ne peux pas le confirmer : {', '.join(parts)}, mais l'entrée à ce nom dans {there} est peut-être celle d'une autre personne."
    return f"I can't confirm this one: {', '.join(parts)}, but the entry under that name in {there} may be another person."


__all__ = ["DISPLAY", "line", "name", "said"]
