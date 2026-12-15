"""cubbyllm/cascades/seed_rules.py -- Nick's seed rules (order 0134, step 1): ``data/cascades/nick.rules`` read as links.

The format (proposed by Code C, agreed by Cowork 2026-12-12; the rules are Nick's to write): one block a rule, a blank
line between blocks, ``#`` starts a comment.

    rule:    protest-crackdown
    when:    protest                       in: any country
    then:    coerce, assault               by: government   in: same country
    within:  7 days, 500 km
    for:     harm, protesters
    why:     governments often answer protests with arrests or force

- ``rule``: the rule's name; its link's id is ``seed:<name>`` (names are unique).
- ``when`` (A) / ``then`` (B): one or more kinds, comma-separated (``kinds.kind_of``: a CAMEO name, an alias,
  ``cameo 145``), then optionally ``by:`` and ``in:``.
  - ``by:`` an actor group (government, military, police, ...: ``kinds.GROUPS``), a country by name (its CAMEO code,
    from the country actors the store has read whole: ``EventStore.actor_countries``), a CAMEO actor code in capitals
    (``RUS``, ``RUSMIL``), or, on ``then`` only, ``same actors`` (B shares an actor's code with A).
  - ``in:`` a country or a first-level region by name (resolved in the store's places: GDELT's country code, or the
    region's code), or ``any country``; on ``then`` only, ``same country``, ``same region``, ``same city`` or ``same
    place``. A city is not a pattern's place: ``same city`` and ``same place`` are a distance, B within 10 km of A
    (GDELT puts a city's events at one point), and ``within``'s km wins when it is smaller.
- ``within``: ``<n> days`` (B happens 1 to n days after A), then ``<n> km`` or ``anywhere``.
- ``for``: ``harm`` or ``good``, then for whom (free text). ``why``: optional, free text.

No probability in the file: Cubby measures it (``record``). Anything not read exactly (a misspelt kind, an unknown
place or actor, a missing or repeated line, a key the format has not) raises ``RuleError`` naming the rule and the
line: never a guess.

Wired: STANDALONE (``validation/exp_cascades_0134.py``).
"""
from __future__ import annotations

import re

from .kinds import GROUPS, group_of, kind_of
from .link import Link, Pattern, Relation
from .places import fold

__wiring__ = "STANDALONE"

KEYS = ("rule", "when", "then", "within", "for", "why")
REQUIRED = ("rule", "when", "then", "within", "for")
SAME_CITY_KM = 10.0
_SUB = re.compile(r"\b(by|in)\s*:", re.I)
_WITHIN = re.compile(r"(\d+)\s*days?\s*,\s*(?:(\d+(?:\.\d+)?)\s*km|(anywhere))", re.I)
_CODE = re.compile(r"[A-Z]{3}[A-Z0-9]*")


class RuleError(ValueError):
    pass


def _blocks(text: str):
    """(first line number, [(line number, key, value)]) a block."""
    block, first = [], 0
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            if block:
                yield first, block
            block = []
            continue
        if not block:
            first = i
        key, sep, value = line.partition(":")
        if not sep:
            raise RuleError(f"line {i}: '<key>: <value>' expected, got {line!r}")
        block.append((i, fold(key), value.strip()))
    if block:
        yield first, block


def _clause(value: str) -> tuple[list[str], dict[str, str]]:
    """``coerce, assault  by: government  in: same country`` -> (kinds, {by, in})."""
    parts = _SUB.split(value)
    kinds = [k.strip() for k in parts[0].split(",") if k.strip()]
    subs: dict[str, str] = {}
    for key, val in zip(parts[1::2], parts[2::2]):
        key = key.lower()
        if key in subs:
            raise ValueError(f"'{key}:' twice")
        subs[key] = val.strip()
    if not kinds:
        raise ValueError("no kind")
    return kinds, subs


def _actor(text: str, actor_countries: dict) -> str:
    if fold(text) in GROUPS:
        return group_of(text)
    if fold(text) in actor_countries:
        return actor_countries[fold(text)]
    if _CODE.fullmatch(text):
        return text
    raise ValueError(f"unknown actor {text!r} (a group such as government, a country the store has read, or a CAMEO "
                     "code in capitals such as RUS)")


def _place(text: str, gazetteer) -> str:
    if fold(text) in ("any country", "anywhere"):
        return ""
    code = gazetteer.country(text)
    if code:
        return code
    p = gazetteer.resolve(text)
    if p is not None and p.precision == "region" and p.region:
        return p.region
    if p is not None and p.precision == "country" and p.country:
        return p.country
    if p is not None:
        raise ValueError(f"{text!r} is a {p.precision}: a pattern's place is a country or a region ('same city' is a "
                         "distance)")
    raise ValueError(f"unknown place {text!r} (no country or region of that name in the store, or several)")


def _pattern(value: str, gazetteer, actor_countries: dict, is_b: bool):
    kinds, subs = _clause(value)
    kinds = tuple(dict.fromkeys(kind_of(k) for k in kinds))
    same_actors, same_place, near = False, "", None
    by, where = subs.get("by", ""), subs.get("in", "")
    actor = place = ""
    if fold(by) == "same actors":
        if not is_b:
            raise ValueError("'same actors' is for 'then' (B shares A's actors)")
        same_actors = True
    elif by:
        actor = _actor(by, actor_countries)
    w = fold(where)
    if w.startswith("same "):
        if not is_b:
            raise ValueError(f"'{where}' is for 'then' (B in the same place as A)")
        if w in ("same country", "same region"):
            same_place = w.split()[1]
        elif w in ("same city", "same place"):
            near = SAME_CITY_KM
        else:
            raise ValueError(f"unknown {where!r} (same country, same region, same city or same place)")
    elif where:
        place = _place(where, gazetteer)
    return Pattern(kinds, actor, place), same_actors, same_place, near


def _rule(first: int, lines, gazetteer, actor_countries: dict) -> Link:
    got: dict[str, tuple[int, str]] = {}
    name = next((v for _, k, v in lines if k == "rule"), "") or f"at line {first}"
    for i, k, v in lines:
        if k not in KEYS:
            raise RuleError(f"rule {name} (line {i}): unknown key {k!r} ({', '.join(KEYS)}; no probability: Cubby "
                            "measures it)")
        if k in got:
            raise RuleError(f"rule {name} (line {i}): {k!r} twice")
        got[k] = (i, v)
    for k in REQUIRED:
        if not got.get(k, (0, ""))[1]:
            raise RuleError(f"rule {name}: no {k!r} line")
    try:
        line = got["when"][0]
        a, *_ = _pattern(got["when"][1], gazetteer, actor_countries, is_b=False)
        line = got["then"][0]
        b, same_actors, same_place, near = _pattern(got["then"][1], gazetteer, actor_countries, is_b=True)
        line = got["within"][0]
        m = _WITHIN.fullmatch(got["within"][1])
        if not m:
            raise ValueError("'<n> days, <n> km' or '<n> days, anywhere' expected")
        lag, km = int(m.group(1)), (float(m.group(2)) if m.group(2) else None)
        if near is not None:
            km = near if km is None else min(km, near)
        line = got["for"][0]
        direction, _, whom = (x.strip() for x in got["for"][1].partition(","))
        direction = fold(direction)
        line = got["rule"][0]
        if not re.fullmatch(r"[\w.-]+", got["rule"][1]):
            raise ValueError("a rule's name is one word (letters, digits, '-', '_', '.')")
        return Link(id=f"seed:{got['rule'][1]}", origin="seed:nick", a=a, b=b,
                    rel=Relation(same_actors=same_actors, same_place=same_place), lag=lag, km=km,
                    direction=direction, whom=whom, why=got.get("why", (0, ""))[1])
    except ValueError as e:                                      # kind_of, group_of, Link's own checks included
        raise RuleError(f"rule {name} (line {line}): {e}") from None


def read(text: str, gazetteer, actor_countries: dict | None = None) -> list:
    """The rules in ``text`` as links (``origin="seed:nick"``), in the file's order; ``RuleError`` on anything
    not read exactly."""
    out, seen = [], set()
    for first, lines in _blocks(text):
        link = _rule(first, lines, gazetteer, {fold(k): v for k, v in (actor_countries or {}).items()})
        if link.id in seen:
            raise RuleError(f"rule {link.id[5:]} (line {first}): a second rule of that name")
        seen.add(link.id)
        out.append(link)
    return out
