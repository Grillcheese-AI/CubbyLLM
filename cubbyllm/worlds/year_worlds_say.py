"""cubbyllm/worlds/year_worlds_say.py -- order 0134, step 1i's worlds: a question asked of one place-and-year world,
answered only from that world's facts (``year_worlds.YearWorlds.world``), in English or French.

- **The question:** a year (3 or 4 digits, 1 to 2030) and a place (the longest place name or alias the table
  holds); a season word ("summer", "été") puts that season's facts first. No year or no place: no answer.
- **The reply:** each fact in a fixed line of its kind (``KINDS``), with its number rounded and its sign said in
  words; a fact about a larger place says which ("across Europe"). Nothing is added that no fact holds. No world, or
  no served fact in it: the brain's don't-know line, never a guess.
- **Sources stay internal** (CLAUDE.md, Nick 2026-10-22): a regular reply names no source; the ``Reply`` keeps every
  fact with its source, and ``audit=True`` (owner or auditor) adds them to the text and opens internal facts.

Wired: STANDALONE (its tests; no turn calls it yet, ``CB_YEAR_WORLDS``).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .year_worlds import Fact, YearWorlds

__wiring__ = "STANDALONE"

SEASONS = {"summer": "JJA", "été": "JJA", "ete": "JJA"}
DONT_KNOW = {"en": "I don't have a record of that place in that year.",
             "fr": "Je n'ai pas de relevé de ce lieu pour cette année-là."}
WHICH = {"en": "Which place and which year do you mean?", "fr": "Quel lieu et quelle année voulez-vous dire ?"}
MARGIN = 0.05                   # MoWM's route must lead the next world by this much (Cowork, 2026-12-23, 15:17)


@dataclass
class Reply:
    text: str
    facts: list[Fact]
    lang: str
    asks: bool = False          # the reply asks which place and year instead of answering


def _base(unit: str) -> str:
    m = re.search(r"(\d{4})-(\d{4})", unit)
    return f"{m.group(1)}–{m.group(2)}" if m else ""


def _temp(f: Fact, lang: str) -> str:
    a, base = abs(f.value), _base(f.unit)
    when = {"JJA": ("the summer (June to August)", "l'été (juin à août)", "")}.get(f.season, ("the year", "l'année", "e"))
    e = when[2]  # French agreement: l'été ... froid, l'année ... froide
    if round(a, 1) == 0:
        return (f"{when[0]} was as warm as the {base} average" if lang == "en"
                else f"{when[1]} a été aussi chaud{e} que la moyenne {base}")
    if lang == "en":
        return f"{when[0]} was {a:.1f} °C {'colder' if f.value < 0 else 'warmer'} than the {base} average"
    word = ("froid" if f.value < 0 else "chaud") + e
    return f"{when[1]} a été plus {word} de {a:.1f} °C que la moyenne {base}".replace(".", ",", 1)


def _index(f: Fact, lang: str) -> str:
    return (f"the reconstructed temperature index (no unit) stood at {f.value:.2f}" if lang == "en"
            else f"l'indice de température reconstitué (sans unité) était de {f.value:.2f}".replace(".", ","))


def _harvest(f: Fact, lang: str) -> str:
    return (f"the grapes were picked {f.value:.0f} days after 31 August" if lang == "en"
            else f"les vendanges ont eu lieu {f.value:.0f} jours après le 31 août")


def _sulphur(f: Fact, lang: str) -> str:
    return (f"a volcanic eruption put about {f.value:g} Tg of sulphur into the stratosphere" if lang == "en"
            else f"une éruption volcanique a envoyé environ {f.value:g} Tg de soufre dans la stratosphère")


def _drought(f: Fact, lang: str) -> str:
    return (f"the summer drought index (scPDSI) was {f.value:.1f}" if lang == "en"
            else f"l'indice de sécheresse d'été (scPDSI) était de {f.value:.1f}".replace(".", ","))


def _price(f: Fact, lang: str) -> str:
    grain = f.kind.split("_", 1)[1].lower()
    return (f"{grain} cost {f.value:.3g} {f.unit.lower()}" if lang == "en"
            else f"le prix ({grain}) était de {f.value:.3g} ({f.unit.lower()})")


def _war(f: Fact, lang: str) -> str:
    return (f"a war began with about {f.value:,.0f} deaths in all" if lang == "en"
            else f"une guerre a commencé, avec environ {f.value:,.0f} morts au total".replace(",", " "))


KINDS = {"temperature_anomaly": _temp, "temperature_index": _index, "grape_harvest_date": _harvest,
         "sulphur_injection": _sulphur, "drought_index": _drought, "war_onset": _war}


def say(f: Fact, lang: str) -> str | None:
    fn = KINDS.get(f.kind) or (_price if f.kind.startswith("price_") else None)
    return fn(f, lang) if fn else None


def ask(text: str) -> tuple[int | None, str | None]:
    m = re.search(r"(?<!\d)(\d{3,4})(?!\d)", text)
    year = int(m.group(1)) if m and 1 <= int(m.group(1)) <= 2030 else None
    t = text.lower()
    season = next((v for k, v in SEASONS.items() if re.search(r"(?<!\w)" + k + r"(?!\w)", t)), None)
    return year, season


def answer(worlds: YearWorlds, text: str, audit: bool = False, lang: str | None = None,
           dont_know: dict | None = None) -> Reply:
    if lang is None:
        from ..speech.turn_lang import of as guess_lang  # order 0173 (CB_TALK_ROUTE=1): the turn's characters; off, guess_lang
        lang = guess_lang(text)
    lang = "fr" if lang == "fr" else "en"
    no = (dont_know or DONT_KNOW)[lang]
    year, season = ask(text)
    place = worlds.find_place(text)
    if year is None or place is None:
        return Reply(no, [], lang)
    facts = [f for f in worlds.world(place, year, audit=audit) if say(f, lang)]
    if season:
        facts.sort(key=lambda f: f.season != season)
    if not facts:
        return Reply(no, [], lang)
    parts = []
    for f in facts:
        s = say(f, lang)
        if f.place != place:
            s = (f"across {f.place}, " if lang == "en" else f"en {worlds.name(f.place, lang)}, ") + s
        if audit:
            s += f" [{f.rights}: {f.source}]"
        parts.append(s)
    head = f"In {year}, in {place}: " if lang == "en" else f"En {year}, en {worlds.name(place, lang)} : "
    return Reply(head + "; ".join(parts) + ".", facts, lang)


def routed(worlds: YearWorlds, text: str, route, audit: bool = False, lang: str | None = None,
           dont_know: dict | None = None) -> Reply:
    """Route with MoWM, answer with the exact lookup (Cowork, 2026-12-23, 15:17). The place and the year are read
    from the question itself; ``route(text) -> (world name, score, margin)`` (``MoWMPossibility.route``, over worlds
    mounted as ``place@year``) is the cross-check. A question naming no place or no year, a route to another world,
    or a margin under ``MARGIN`` asks which place and year rather than answer. MoWM's own ``tau_answer`` is not
    used: a similarity is not evidence of a fact, and the world's facts are exact records."""
    if lang is None:
        from ..speech.turn_lang import of as guess_lang  # order 0173 (CB_TALK_ROUTE=1): the turn's characters; off, guess_lang
        lang = guess_lang(text)
    lang = "fr" if lang == "fr" else "en"
    year, _season = ask(text)
    place = worlds.find_place(text)
    if year is None or place is None:
        return Reply(WHICH[lang], [], lang, asks=True)
    name, _score, margin = route(text)
    if name != f"{place}@{year}" or margin is None or margin < MARGIN:
        return Reply(WHICH[lang], [], lang, asks=True)
    return answer(worlds, text, audit=audit, lang=lang, dont_know=dont_know)
