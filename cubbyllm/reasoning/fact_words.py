"""A walked fact's line in words a person reads (order 0079, Cowork 2026-12-04, "instance of of"). The loop writes a
fact as "<obj> is the <rel> of <subj>", the shape the store's keys and `planner.parse_fact` read; for a relation whose
label already ends in "of" that reads twice and backwards ("city is the instance of of Paris",
"Germany is the capital of of Berlin"). `say` rewrites such a line for the talk seat's Facts lines only:

    instance of   Paris is an instance of city
    subclass of   tram is a subclass of vehicle
    part of       Alsace is part of France
    <X> of        Berlin is the capital of Germany

Any other line comes back as it was. The store, its keys and the trace keep the loop's shape.

Read: serving's `ask_opinion.facts` under ``CB_FACT_WORDING=1`` (off by default; off, the lines are as before), and
0079's step tool and merge (on there unless ``CB_FACT_WORDING=0``).

Wired: WIRED (`ask_opinion`; `validation/sft/chat_step_0079.py`, `chat_rows_0079.py`, `chat_nick_0079.py`).
"""
from __future__ import annotations

import os

from .planner import parse_fact

__wiring__ = "WIRED"

_SAY = {"instance of": "{s} is an instance of {o}", "subclass of": "{s} is a subclass of {o}",
        "part of": "{s} is part of {o}"}


def on(default: str = "0") -> bool:
    return os.environ.get("CB_FACT_WORDING", default) == "1"


def say(line) -> str:
    """One Facts line -> the same fact in plain words when its relation ends in "of"; anything else unchanged."""
    if not isinstance(line, str):
        return line
    t = parse_fact(line)
    if t is None or not (t.rel in _SAY or t.rel.endswith(" of")):
        return line
    return _SAY.get(t.rel, "{s} is the " + t.rel + " {o}").format(s=t.subj, o=t.obj)


def say_all(lines, default: str = "0") -> list:
    """Every line through `say` when ``CB_FACT_WORDING`` (default `default`) is on; else the lines as they were."""
    lines = list(lines or [])
    return [say(x) for x in lines] if on(default) else lines
