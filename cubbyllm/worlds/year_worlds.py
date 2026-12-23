"""cubbyllm/worlds/year_worlds.py -- order 0134, step 1i's worlds: one world per place and year, read from one table of
fact records (Nick, 2026-12-23: "each world represents a year, an era, a place with its own data").

``CB_YEAR_WORLDS=1`` (off by default; off, nothing opens the table and no turn changes). The table is sqlite at
``$CUBBY_WORLDS/history_1i/facts.sqlite``, written by ``validation/builders/year_facts_1i.py``.

- **A fact record:** place (in its source's own unit), span (start and end year), precision, layer, kind, season,
  value, unit, source (the dataset and its own reference text), licence, rights class, the file it was read from
  and that file's sha256, when it was recorded, and ``retired`` (a correction adds a record and retires the old one;
  nothing is overwritten). A fact with a span is stored once, with its span.
- **Rights classes:** ``served`` (open data, cited) and ``internal`` (Mitchell, EM-DAT, the books, Brecke). An
  internal fact never leaves ``world()`` unless the caller asks for the audit view; only results come from them.
- **A world** ``"<place>@<year>"`` is a view of the table: the place's own facts whose span covers the year, then
  its parents' (a region it lies in), its hemisphere's and the world's, each marked with the place it is about.
- **Mounting:** ``mount(possibility, names)`` hands each world's fact lines to MoWM's own
  ``MoWMPossibility.add_world(name, facts)`` (duck-typed: this module never imports MoWM); ``cross_world`` stays off,
  as for time worlds. Nothing new is built in ``mowm/``.

Wired: STANDALONE (its tests and the host's mount; no turn calls it yet).
"""
from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass, fields

__wiring__ = "STANDALONE"

FLAG = "CB_YEAR_WORLDS"
TABLE = "$CUBBY_WORLDS/history_1i/facts.sqlite"
RIGHTS = ("served", "internal")
SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
  id INTEGER PRIMARY KEY, place TEXT NOT NULL, start INTEGER NOT NULL, "end" INTEGER NOT NULL,
  precision TEXT NOT NULL, layer TEXT NOT NULL, kind TEXT NOT NULL, season TEXT NOT NULL, value REAL NOT NULL,
  unit TEXT NOT NULL, source TEXT NOT NULL, licence TEXT NOT NULL, rights TEXT NOT NULL CHECK (rights IN
  ('served', 'internal')), file TEXT NOT NULL, sha256 TEXT NOT NULL, recorded TEXT NOT NULL, retired TEXT);
CREATE INDEX IF NOT EXISTS facts_place ON facts (place, start, "end");
CREATE TABLE IF NOT EXISTS places (place TEXT PRIMARY KEY, parent TEXT, hemisphere TEXT, aliases TEXT NOT NULL);
"""


def on() -> bool:
    return os.environ.get(FLAG, "0") == "1"


@dataclass(frozen=True)
class Fact:
    place: str
    start: int
    end: int
    precision: str      # year | decade | century
    layer: str          # climate | weather | harvest | volcanism | drought | prices | war
    kind: str           # a code the reply lines know (year_worlds_say.KINDS)
    season: str         # annual | JJA | event
    value: float
    unit: str
    source: str
    licence: str
    rights: str         # served | internal
    file: str
    sha256: str
    recorded: str
    retired: str | None = None


COLS = [f.name for f in fields(Fact)]


def create(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    return con


def insert(con: sqlite3.Connection, facts: list[Fact]) -> None:
    for f in facts:
        if f.rights not in RIGHTS:
            raise ValueError(f"rights class {f.rights!r}: only {RIGHTS}")
    q = ", ".join('"end"' if c == "end" else c for c in COLS)
    con.executemany(f"INSERT INTO facts ({q}) VALUES ({', '.join('?' * len(COLS))})",
                    [tuple(getattr(f, c) for c in COLS) for f in facts])


def add_place(con, place: str, parent: str | None, hemisphere: str | None, aliases=()) -> None:
    con.execute("INSERT OR REPLACE INTO places VALUES (?, ?, ?, ?)", (place, parent, hemisphere, "|".join(aliases)))


class YearWorlds:
    """The table, read-only. ``path`` defaults to ``$CUBBY_WORLDS/history_1i/facts.sqlite``."""

    def __init__(self, path: str | None = None):
        if path is None:
            from ..local_paths import expand
            path = expand(TABLE)
        self.con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.places = {r[0]: (r[1], r[2], [a for a in r[3].split("|") if a])
                       for r in self.con.execute("SELECT place, parent, hemisphere, aliases FROM places")}

    def chain(self, place: str) -> list[str]:
        """The place, its parents outward, its hemisphere, then the world."""
        out, p = [], place
        while p and p not in out:
            out.append(p)
            p = self.places.get(p, (None, None, []))[0]
        hemi = next((self.places[x][1] for x in out if x in self.places and self.places[x][1]), None)
        for extra in ([hemi] if hemi else []) + ["World"]:
            if extra not in out:
                out.append(extra)
        return out

    def world(self, place: str, year: int, audit: bool = False) -> list[Fact]:
        """The world ``place@year``: served facts only, unless ``audit`` (the owner's or an auditor's view)."""
        chain = self.chain(place)
        q = (f"SELECT {', '.join(chr(34) + c + chr(34) for c in COLS)} FROM facts WHERE retired IS NULL AND "
             f"start <= ? AND \"end\" >= ? AND place IN ({', '.join('?' * len(chain))})"
             + ("" if audit else " AND rights = 'served'"))
        rows = [Fact(*r) for r in self.con.execute(q, (year, year, *chain))]
        return sorted(rows, key=lambda f: (chain.index(f.place), f.layer, f.kind, f.source))

    def name(self, place: str, lang: str) -> str:
        """The place as a reply says it: in French its first alias when it has one ("Europe centrale")."""
        aliases = self.places.get(place, (None, None, []))[2]
        return aliases[0] if lang == "fr" and aliases else place

    def find_place(self, text: str) -> str | None:
        """The longest place name or alias the text holds, as a whole phrase (case ignored)."""
        import re
        t = " " + re.sub(r"\s+", " ", text.lower().replace("’", "'")) + " "
        best = None
        for place, (_, _, aliases) in self.places.items():
            for name in [place, *aliases]:
                if re.search(r"(?<![\w-])" + re.escape(name.lower()) + r"(?![\w-])", t):
                    if best is None or len(name) > len(best[1]):
                        best = (place, name)
        return best[0] if best else None


def line(f: Fact) -> str:
    """One fact as MoWM's fact text, in the reply's plain words (MoWM's word encoder matches a question's words,
    not a code such as ``temperature_anomaly``), with its exact value and unit after."""
    from .year_worlds_say import say
    span = str(f.start) if f.start == f.end else f"{f.start}-{f.end}"
    words = say(f, "en") or f.kind.replace("_", " ")
    return f"In {span}, in {f.place}, {words} ({f.value:g} {f.unit})"


def mount(possibility, worlds: YearWorlds, names: list[str]) -> dict[str, int]:
    """Each ``"<place>@<year>"`` world's served facts into ``possibility.add_world``; returns facts mounted a world."""
    out = {}
    for name in names:
        place, year = name.rsplit("@", 1)
        facts = [line(f) for f in worlds.world(place, int(year))]
        if facts:
            possibility.add_world(name, facts)
            out[name] = len(facts)
    return out
