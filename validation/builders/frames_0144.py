"""validation/builders/frames_0144.py -- order 0144's wordings: a core fact said in one of its property's frames.

The frames are in ``frames_0144.json``: 6 per property per language (English and French) for every property on the
approved list (``core_facts_0144.PROPS``), the value always last. The last ``HELD`` of each list never enter training:
they are the "new wording" test (0144, step 2). Ended facts ("until <year>") also go to that test (Cowork, 2026-12-23).

- ``train(pid, lang)`` / ``held(pid, lang)``: the frames on each side; a held-out frame asked of the training side
  raises (``frame(..., side="train")``).
- ``say(fact, frame, lang)``: ``(sentence, prompt, value)``. ``prompt`` is the sentence up to the value, so a read asks
  with it and scores the trunk's continuation against ``value``. A dated fact is said with its date first ("In 2023,
  the population of France was ...", "Until 1792, ..."), in the tense the date asks for; French dates are said in
  French ("29 octobre 1923", "4 av. J.-C."). Every value is Wikidata's, as the facts builder gives it.

Wired: STANDALONE (the 0144 shard build and its read; nothing in ``cubbyllm/`` imports it).
"""
from __future__ import annotations

import functools
import json
import pathlib
import re

__wiring__ = "STANDALONE"

PATH = pathlib.Path(__file__).with_name("frames_0144.json")
N, HELD = 6, 2
PAST = {"in", "until", "from_until", "past"}   # past tense: dated past, ended, or a dead subject; else present
MONTHS_FR = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
             "novembre", "décembre")
MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December")
DAY = re.compile(r"^\d{1,2}(er)? \S+ \S")             # "29 October 1923": a day, not a month or a year


@functools.lru_cache(maxsize=1)
def frames() -> dict:
    d = json.loads(PATH.read_text(encoding="utf-8"))
    return {int(k): v for k, v in d.items() if not k.startswith("_")}


def train(pid: int, lang: str) -> list[str]:
    return frames()[pid][lang][:N - HELD]


def held(pid: int, lang: str) -> list[str]:
    return frames()[pid][lang][N - HELD:]


def frame(pid: int, lang: str, i: int, side: str) -> str:
    """Frame ``i`` of the side asked; a held-out frame on the training side raises (the split is pinned)."""
    if side == "train" and i >= N - HELD:
        raise ValueError(f"frame {i} of P{pid} is held out: never in training")
    return frames()[pid][lang][i]


def fr_date(text: str) -> str:
    """An English date the store said ("1 January 2025", "March 1952", "500 BC") in French."""
    out = text
    for en, fr in zip(MONTHS_EN, MONTHS_FR):
        out = re.sub(rf"\b{en}\b", fr, out)
    out = re.sub(r"^1 ", "1er ", out)
    return re.sub(r"\b(\d+) BC\b", r"\1 av. J.-C.", out)


def _de(s: str) -> str:
    low = s.lower()
    if low.startswith("le "):
        return "du " + s[3:]
    if low.startswith("les "):
        return "des " + s[4:]
    return ("d'" if low[:1] in "aeiouyéèêàâîôûœ" else "de ") + s   # an h is mostly aspirated in names: de Hambourg


def _when(w: dict | None, lang: str) -> str:
    """The date phrase that opens a dated fact ("In 2023, ", "Depuis le 9 mai 2016, ")."""
    if not w or w["how"] == "past":                # "past": a dead or dissolved subject's undated value, no date
        return ""
    fr = lang == "fr"
    d = fr_date(w["date"]) if fr else w["date"]
    day = bool(DAY.match(d))
    how = w["how"]
    if how == "from_until":
        f = fr_date(w["from"]) if fr else w["from"]
        if fr:
            return f"Entre {'le ' if DAY.match(f) else ''}{f} et {'le ' if day else ''}{d}, "
        return f"From {f} until {d}, "
    if fr:
        return {"in": f"{'Le' if day else 'En'} {d}, ", "since": f"Depuis {'le ' if day else ''}{d}, ",
                "as_of": f"En {d}, ", "until": f"{'Jusqu’au' if day else 'Jusqu’en'} {d}, "}[how].replace("’", "'")
    return {"in": f"{'On' if day else 'In'} {d}, ", "since": f"From {d} onward, ", "as_of": f"As of {d}, ",
            "until": f"Until {d}, "}[how]


def say(fact: dict, text: str, lang: str, arts: dict | None = None,
        bare_subject: bool = False) -> tuple[str, str, str] | None:
    """(the sentence, its prompt up to the value, the value) for ``fact`` in frame ``text``. ``arts``: the counted
    article table (``articles_0144``); with it, labels take their articles, and None means the frame needs one the
    table does not cover (``frames_articles_0144``). ``bare_subject``: an uncovered subject takes no article."""
    fr = lang == "fr"
    s = fact["subject_fr"] if fr and fact.get("subject_fr") else fact["subject_en"]   # no French label: the English
    o = fact["value_fr"] if fr else fact["value_en"]
    if fr and fact["pid"] in DATE_PIDS:
        o = fr_date(o)
    w = fact.get("when")
    past = bool(w) and w["how"] in PAST
    t = re.sub(r"\{v:([^|}]*)\|([^}]*)\}", lambda m: m.group(2) if past else m.group(1), text)
    if not DAY.match(o):                           # a year or a month, not a day: "in 1922", "en 1922"
        t = t.replace(" on {o}", " in {o}").replace(" est le {o}", " est {o}").replace(" le {o}", " en {o}") \
             .replace(" du {o}", " de {o}") \
             .replace(" au {o}", " en {o}") if fact["pid"] in DATE_PIDS else t
    starts_s = t.startswith("{s}")
    if arts is not None:
        import sys
        if str(PATH.parent) not in sys.path:      # once: the dev build says a fact a million times
            sys.path.insert(0, str(PATH.parent))
        from frames_articles_0144 import apply
        got = apply(t, s, o, bool(fact.get("value_id")) and fact["pid"] not in DATE_PIDS, lang, arts, bare_subject)
        if got is None:
            return None
        t, o = got
    t = t.replace("{de_s}", _de(s)).replace("{a}", "an" if o[:1].lower() in "aeiou" else "a")
    lead = _when(w, lang)
    if lead and not starts_s:
        t = t[0].lower() + t[1:]
    t = lead + t
    prompt = t.split("{o}")[0].replace("{s}", s)
    if o.endswith(".") and t.endswith("{o}."):            # "X Corp.": one full stop
        t = t[:-1]
    sentence = t.replace("{s}", s).replace("{o}", o)
    sentence, prompt = sentence[:1].upper() + sentence[1:], prompt[:1].upper() + prompt[1:]
    return sentence, prompt.rstrip(), o


DATE_PIDS = {569, 570, 571, 576, 577, 580, 582, 585}

__all__ = ["DATE_PIDS", "HELD", "N", "fr_date", "frame", "frames", "held", "say", "train"]
