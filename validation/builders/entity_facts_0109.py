"""Order 0109 (Nick: more Wikidata coverage): the entity line's facts -- its item-valued statements, each named by the
target's label in the line's language, after the era and years (so the era probe's prefix, up to `reality:`, is
unchanged):

    ... · reality:Modern · 1879–1955 · occupation: physicist, philosopher; citizenship: Germany, Switzerland

The properties are `wdstore sitelinked`'s FACTS, in this order; at most three values a property, the store's order;
a value with no label in the line's language (nor a `mul` one) is not said; `instance of: human` is not said.
Labels come in two passes over the store's lines: `wanted` (the Q-ids the facts name), then `labels` (theirs).

Wired: STANDALONE (validation; imported by entity_lines_0109).
"""
from __future__ import annotations

import json

__wiring__ = "STANDALONE"

PROPS = {  # pid: (English, French)
    31: ("instance of", "nature"), 106: ("occupation", "occupation"), 27: ("citizenship", "nationalité"),
    19: ("born in", "lieu de naissance"), 20: ("died in", "lieu de mort"), 17: ("country", "pays"),
    131: ("located in", "situé dans"), 50: ("author", "auteur"), 57: ("director", "réalisateur"),
    136: ("genre", "genre"), 495: ("country of origin", "pays d'origine"), 39: ("position held", "fonction"),
    69: ("educated at", "études à"), 108: ("employer", "employeur"), 463: ("member of", "membre de"),
    102: ("party", "parti"), 1412: ("languages", "langues"), 166: ("award", "distinction"), 361: ("part of", "partie de"),
    30: ("continent", "continent"), 36: ("capital", "capitale"), 37: ("official language", "langue officielle"),
    38: ("currency", "monnaie"), 112: ("founded by", "fondé par"), 159: ("headquarters", "siège"),
    175: ("performer", "interprète"), 86: ("composer", "compositeur"), 170: ("creator", "créateur"),
    176: ("manufacturer", "fabricant"), 22: ("father", "père"), 25: ("mother", "mère"), 26: ("spouse", "conjoint"),
    140: ("religion", "religion"), 101: ("field", "domaine"), 800: ("notable work", "œuvre notable"),
}
ORDER = [106, 27, 19, 20, 39, 69, 108, 463, 102, 101, 800, 166, 22, 25, 26, 140, 1412, 50, 57, 175, 86, 170, 176, 136,
         495, 112, 159, 17, 131, 30, 36, 37, 38, 361, 31]
HUMAN = "Q5"
PER_PROP = 3


def wanted(path: str) -> set[str]:
    out = set()
    for raw in open(path, encoding="utf-8"):
        for pid, q in json.loads(raw).get("facts") or []:
            if pid in PROPS and not (pid == 31 and q == HUMAN):
                out.add(q)
    return out


def labels(path: str, want: set[str]) -> dict[str, tuple]:
    """Q-id -> (EN label or None, FR label or None, mul label or None), for the wanted ids only."""
    out = {}
    for raw in open(path, encoding="utf-8"):
        e = json.loads(raw)
        if e["id"] not in want:
            continue
        names = e.get("names") or []
        out[e["id"]] = tuple(next((t for l, k, t in names if l == x and k == 0), None) for x in ("en", "fr", "mul"))
    return out


def say_facts(facts: list, lab: dict, lang: str) -> str:
    i = 0 if lang == "en" else 1
    by: dict[int, list] = {}
    for pid, q in facts:
        if pid not in PROPS or (pid == 31 and q == HUMAN):
            continue
        t = lab.get(q)
        name = t and (t[i] or t[2])
        if name and name not in by.setdefault(pid, []) and len(by[pid]) < PER_PROP:
            by[pid].append(name.replace("\n", " "))
    return "; ".join(f"{PROPS[p][i]}: {', '.join(by[p])}" for p in ORDER if by.get(p))
