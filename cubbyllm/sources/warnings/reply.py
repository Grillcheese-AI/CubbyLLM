"""cubbyllm/sources/warnings/reply.py -- a question about a place's warnings, answered from the store or refused
(order 0025, step A: the 20 questions).

- The place: one of the watched places, by its name or an alias, accents and case ignored; none named is a refusal,
  never a "no".
- The read: every source polled is whole (``_state.json``'s ``last_poll``, written only after a read with no error)
  and fresh: 2 hours, 26 for a source read once a day. A stale or partial read is a refusal: "none" is said only
  from a fresh read, with its time.
- The lines: the statements in effect (``watch``), then quakes near it in the last 24 hours, each in ``say``'s fixed
  sentences, dated, attributed to its issuer, with its channel; then each issuer's licence line.
- The language: French when the question reads French, else English.

Wired: STANDALONE -- the tests and step A's 20 questions call it; the ask loop takes it only behind 0025's flag,
whose turning on is Nick's, and 0188's watch later.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import unicodedata

from . import say
from .poll import SOURCES
from .store import Store
from .watch import watch

__wiring__ = "STANDALONE"

FRESH_H, FRESH_DAILY_H, QUAKE_H = 2, 26, 24
FRENCH = re.compile(r"\b(y a-t-il|est-ce|avertissements?|alertes?|conseils?|quels?|quelles?|pour|dans|aux?|des|"
                    r"une?|séisme|tremblement)\b")


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()


def find_place(question: str, places: list[dict]) -> dict | None:
    """The watched place the question names (the longest name that matches, as a whole word)."""
    q, best = _fold(question), (0, None)
    for p in places:
        for name in [p["name"], *p.get("aliases", [])]:
            n = _fold(name)
            if len(n) > best[0] and re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", q):
                best = (len(n), p)
    return best[1]


def lang_of(question: str, place: dict | None) -> str:
    q = _fold(question)
    for name in [place["name"], *place.get("aliases", [])] if place else []:
        q = q.replace(_fold(name), " ")
    return "fr" if FRENCH.search(q) else "en"


def as_of(root, now: str) -> str | None:
    """The oldest whole read among the sources polled, if every one is fresh; else None."""
    p = pathlib.Path(root) / "_state.json"
    last = (json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}).get("last_poll", {})
    t = dt.datetime.fromisoformat(now)
    times = []
    for name, src in SOURCES.items():
        if src["status"] != "active":
            continue
        got = last.get(name)
        limit = dt.timedelta(hours=FRESH_DAILY_H if src.get("daily") else FRESH_H)
        if not got or t - dt.datetime.fromisoformat(got) > limit:
            return None
        times.append(got)
    return min(times) if times else None


def _refuse(lang: str, place: dict | None) -> dict:
    return {"refused": True, "lang": lang, "place": place and place["name"], "lines": [], "attribution": []}


def answer(question: str, places: list[dict], store: Store, root, now: str) -> dict:
    place = find_place(question, places)
    lang = lang_of(question, place)
    read = as_of(root, now)
    if place is None or read is None:
        return _refuse(lang, place)
    since = (dt.datetime.fromisoformat(now) - dt.timedelta(hours=QUAKE_H)).isoformat(timespec="seconds")
    got = watch(store, [place], since=since, now=now)[place["name"]]
    lines = [say.in_effect_line(s, lang) for s in got["in_effect"]]
    quakes = [c for c in got["changes"] if c["statement"]["kind"] == "earthquake" and c["change"] == "issued"]
    lines += [say.change_line(c, lang, place) for c in quakes]
    issuers = [s["issuer"] for s in got["in_effect"]] + [c["statement"]["issuer"] for c in quakes]
    if not lines:
        lines = [(f"Au {say.when(read)} UTC, aucune des sources officielles que je lis n'a d'avertissement ni d'avis "
                  f"en vigueur pour {place['name']}.") if lang == "fr" else
                 (f"As of {say.when(read)} UTC, none of the official sources I read has a warning or advisory in "
                  f"effect for {place['name']}.")]
    return {"refused": False, "lang": lang, "place": place["name"], "as_of": read, "lines": lines,
            "attribution": say.attribution(issuers, lang)}
