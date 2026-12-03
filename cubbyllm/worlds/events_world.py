"""events_world -- the history events, merged and dated (order 0094), as a read-only world behind the wiki world.

`EventsWorld(path)`: the records of ``validation/builders/build_history_events.py``'s merged file (one record an
event, its copies merged, its dates decided against Wikidata, the copies' majority or their range) as facts a walk
reads, under the event's title and each of its other names:

  "<year> is the start time of <event>"        and "point in time" too when the event has no end of its own
  "<year> is the end time of <event>"          (an end before or at its start is not one)
  "<region> is the location of <event>"        every region the copies give
  "<actor> is the participant of <event>"      every actor the copies give

and, where the title names an act on a thing (`ACTS`: "Founding of Rome", "Invention of the Printing Press", "Death
of Caesar", "Fall of Constantinople"), the act's date on the thing itself, as Wikidata states it: "753 BC is the
inception of Rome" -- a question names the thing ("When was Rome founded?"), seldom the event's title.

A year before the era reads "753 BC", after it "1066". Only dates, places and the people who took part: the records'
``impact`` and ``categories`` are not facts and never reach one. The tier is verified (Nick, 2026-12-03): spoken
flat, except that a flagged event's date is worded as the record says (`wording`): ``approx`` -> "around",
``tradition`` -> "according to tradition" (``AskMemory._checked``).

Read-only, like the hdc world: `Stores` asks it after the wiki world (``index.hop`` world by world); `held_by` names
it as a fact's world, `provenance_name` is what the audit view shows.

Wired: WIRED (``cubby_serve.cli --world events``; ``CUBBY_EVENTS_WORLD`` names the merged file, default
``$CUBBY_DATASETS/domains/verified_facts/historical_facts.merged.jsonl``).
"""
from __future__ import annotations

import json
import os
import re

from cubbyllm.reasoning.index import TripleIndex
from cubbyllm.reasoning.planner import normalize

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED

ACTS = [  # (a title's pattern, the relation that dates the act on the thing it names; ported from the builder's)
    (r"^(?:the )?(?:founding|foundation|establishment|creation) of (?:the )?(?P<o>.+)$", "inception"),
    (r"^(?P<o>.+?) (?:is |was )?(?:founded|established|created)$", "inception"),
    (r"^(?:the )?(?:invention|discovery) of (?:the )?(?P<o>.+)$", "time of discovery or invention"),
    (r"^(?P<o>.+?) (?:is |was )?(?:invented|discovered)$", "time of discovery or invention"),
    (r"^(?:the )?publication of (?:the )?(?P<o>.+)$", "publication date"),
    (r"^(?:the )?(?:signing|adoption|enactment|promulgation) of (?:the )?(?P<o>.+)$", "point in time"),
    (r"^(?:the )?(?:death|assassination|execution) of (?P<o>.+)$", "date of death"),
    (r"^(?:the )?birth of (?P<o>.+)$", "date of birth"),
    (r"^(?:the )?(?:fall|collapse|dissolution|destruction) of (?:the )?(?P<o>.+)$", "dissolved, abolished or demolished date"),
    (r"^(?:the )?end of (?:the )?(?P<o>.+)$", "end time"),
]
DATES = ("start time", "point in time", "end time") + tuple(dict.fromkeys(r for _p, r in ACTS))
RELATIONS = DATES + ("location", "participant")
WORDS = {"tradition": "According to tradition, {}.", "approx": "Around {}."}     # the reply, the answer in it


def act(title: str) -> tuple[str, str] | None:
    """(the thing, the relation) when the title names an act on a thing; None otherwise."""
    for pat, rel in ACTS:
        m = re.match(pat, title.strip(), re.I)
        if m and m.group("o").strip():
            return m.group("o").strip(), rel
    return None


def default_path() -> str:
    from cubbyllm.local_paths import expand
    return os.environ.get("CUBBY_EVENTS_WORLD") or expand(
        "$CUBBY_DATASETS/domains/verified_facts/historical_facts.merged.jsonl")


def year_text(y: int) -> str:
    """A signed year as said: -753 -> "753 BC", 1066 -> "1066" (no year 0: the builder made it 1)."""
    return f"{-y} BC" if y < 0 else str(y)


def facts_of(rec: dict) -> list[str]:
    """One record's facts, under each of its names."""
    out = []
    names = [rec["title"]] + [a for a in rec.get("aliases") or [] if a]
    start, end = rec.get("start"), rec.get("end")
    point = end is None or start is None or end <= start
    for n in dict.fromkeys(names):
        if start is not None:
            out.append(f"{year_text(start)} is the start time of {n}")
            if point:
                out.append(f"{year_text(start)} is the point in time of {n}")
        if end is not None and not point:
            out.append(f"{year_text(end)} is the end time of {n}")
        out += [f"{r} is the location of {n}" for r in rec.get("region") or []]
        out += [f"{a} is the participant of {n}" for a in rec.get("actors") or []]
        on = act(n) if start is not None else None
        if on:
            out.append(f"{year_text(start)} is the {on[1]} of {on[0]}")
    return out


class EventsWorld:
    """The merged events, read-only (`Stores` keeps it behind the wiki world)."""

    name = "events"
    provenance_name = "history events (copies merged, dates checked against Wikidata)"

    def __init__(self, path: str | None = None, records: list[dict] | None = None) -> None:
        if records is None:
            with open(path or default_path(), encoding="utf-8") as f:
                records = [json.loads(line) for line in f if line.strip()]
        self._flag: dict[tuple, str] = {}                # (normalize(subj), normalize(rel)) -> "tradition" | "approx"
        self.index = TripleIndex()
        for rel in RELATIONS:                            # every title holds " of ": the split must know them first
            self.index.declare_relation(rel)
        for r in records:
            flag = "tradition" if r.get("tradition") else "approx" if r.get("approx") else None
            for f in facts_of(r):
                t = self.index.add(f)
                if flag and t is not None and normalize(t.rel) in DATES:
                    self._flag[(normalize(t.subj), normalize(t.rel))] = flag
        self.events = len(records)

    @property
    def _by_subj(self):
        return self.index._by_subj

    @property
    def _by_obj(self):
        return self.index._by_obj

    def hop(self, plan, hop: int, entity):
        return self.index.hop(plan, hop, entity)

    def relations(self) -> dict[str, int]:
        return self.index.relations()

    def __len__(self) -> int:
        return len(self.index)

    def __contains__(self, fact: str) -> bool:
        return fact in self.index

    def wording(self, triple) -> str | None:
        """How a date of this event is said ("According to tradition, {}.", "Around {}."), or None (flat)."""
        if triple is None:
            return None
        return WORDS.get(self._flag.get((normalize(triple.subj), normalize(triple.rel))))
