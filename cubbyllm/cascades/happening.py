"""cubbyllm/cascades/happening.py -- one happening, and the rule that merges GDELT's rows into happenings (order 0134,
step 1).

GDELT codes one happening many times (one row per article, per 15-minute file). Rows that agree on the kind, the day,
the place (0.1 degree, its country and region) and the actors are one happening: the earliest report's id, place and
source count, and the union of hosts. Rows that differ in anything a pattern reads stay apart, so a row reported later
can never change whether an earlier happening matches (no look-ahead through the merge). ``collapse`` is the rule in
Python (a store's rows as a list); ``EventStore.happenings`` is the same rule in SQL, for a store of GDELT's size.

``Happening`` is what ``link.matches``, ``record`` and ``codes`` read; ``frame.Frame`` keeps happenings as columns
and builds one of these on demand (``frame.h[i]``).

Wired: STANDALONE (``frame``).
"""
from __future__ import annotations

import re
import zlib
from dataclasses import dataclass

__wiring__ = "STANDALONE"

STR_UID = 1 << 40               # the uid of an id that is not GDELT's: above every GDELT event id


@dataclass
class Happening:
    idx: int
    id: str
    levels: tuple
    day: int
    reported: int
    lat: float
    lon: float
    country: str
    region: str
    n_sources: int
    actor_tokens: frozenset
    actor_codes: frozenset
    hosts: frozenset


def actor_sets(text: str) -> tuple[frozenset, frozenset]:
    """``group|country|code;...`` -> (every token a pattern's ``by:`` can name, the actors' codes)."""
    toks, codes = set(), set()
    for a in (text or "").split(";"):
        if not a:
            continue
        group, country, code = (a.split("|") + ["", "", ""])[:3]
        toks.update(x for x in (group, country, code) if x)
        if code:
            codes.add(code)
    return frozenset(toks), frozenset(codes)


def hosts_text(text: str) -> str:
    """Hosts joined by ``|`` or ``,`` (SQL's ``group_concat``) as one sorted ``|``-joined text."""
    return "|".join(sorted({h for h in re.split(r"[,|]", text or "") if h}))


def uid_of(rid: str) -> int:
    """A happening's id as an integer: GDELT's event id, else a hash of the id above ``STR_UID``."""
    if rid.startswith("gdelt:") and rid[6:].isdigit():
        return int(rid[6:])
    return STR_UID + zlib.crc32(rid.encode("utf-8"))


def collapse(rows) -> list[tuple]:
    """``EventStore.rows`` merged into happenings, as ``EventStore.happenings`` returns them: the same 14 columns
    (hosts as one ``|``-joined text), in day order, then id."""
    groups: dict[tuple, list] = {}
    for (rid, scheme, code, base, root, day, reported, lat, lon, country, region, n_src, actors, hosts) in rows:
        key = (scheme, code, day, round(lat, 1), round(lon, 1), country or "", region or "", actors or "")
        hs = {h for h in (hosts or "").split("|") if h}
        g = groups.get(key)
        if g is None:
            groups[key] = [rid, scheme, code, base, root, day, reported, lat, lon, country or "", region or "",
                           n_src or 0, actors or "", hs]
            continue
        if reported < g[6]:
            g[0], g[6], g[7], g[8], g[11] = rid, reported, lat, lon, n_src or 0
        g[13] |= hs
    out = [tuple(g[:13]) + ("|".join(sorted(g[13])),) for g in groups.values()]
    return sorted(out, key=lambda t: (t[5], t[0]))
