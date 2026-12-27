"""cubbyllm/worlds/wiki_dates.py -- order 0164 (``CB_WIKI_DATES``): a time relation holds a date, or its triple is not
loaded. 0163's census found places, people and placeholders under the wiki world's date relations ("EdnaTexas" as a
date of birth); asked for that date, the walk could read out a town.

- **The time relations:** each relation whose noun (``wikikg_relations.relation_entry``) the property table places on
  one property (``place_relation.one``, as a placement would) of datatype ``time``: BORN_ON, DIED_ON, FOUNDED_ON and the
  others 0164's count lists. No property table on disk: no relation is a time relation, and nothing is dropped.
- **The value:** the triple's object for the form "os" ("o is the noun of s"), its subject for the form "so", as the walk
  reads the fact.
- **The parser:** 0163's ``worlds_agree_rules.as_date`` (Cowork, 0164 item 0b): an ISO date at its own precision, of a
  1-4 digit year ("1591", "1936-07", "732-10-10", "-0045"), or a date as said ("18 December 1860", "330 BC"). No value
  is corrected or read in a new way: a circa year, an encoded day ("Date18130119") or a range is not loaded, like a
  place. No list of values or subjects is written here.
- **What is not loaded** is kept with its reason: in the world's ``rejected``, counted in its ``hygiene``
  (``dropped_not_a_date``), and written as JSON lines to the file ``CB_WIKI_DATES`` names (any value but ``1``).
- **Off** (unset or ``0``): nothing is read and nothing dropped; the world is as before, with no new attribute.
- **Loose forms** (order 0167, `split_loose`, behind its own flag): a value this parser rejects is read once more by
  `wiki_loose_dates.read` ("c. 1220", "Date18130119"); what that reads is kept, with its mark, and is not rejected.

Wired: WIRED (``wikikg.wiki_world``).
"""
from __future__ import annotations

import json
import os
import pathlib

__wiring__ = "WIRED"

_PROPS: dict | None = None                       # the property table's properties, read once (a test sets its own)


def on() -> bool:
    return os.environ.get("CB_WIKI_DATES", "") not in ("", "0")


def log_path() -> str | None:
    v = os.environ.get("CB_WIKI_DATES", "")
    return v if v not in ("", "0", "1") else None


def table_file() -> pathlib.Path:
    from ..sources.wikidata_aliases import PROPERTY_TABLE
    return PROPERTY_TABLE


def props() -> dict:
    global _PROPS
    if _PROPS is None:
        f = table_file()
        _PROPS = json.loads(f.read_text(encoding="utf-8"))["properties"] if f.exists() else {}
    return _PROPS


def time_relations(relations, p: dict | None = None) -> dict:
    """{relation: pid} for the relations placed on one property of datatype ``time``."""
    from ..reasoning.place_relation import load, one
    from .wikikg_relations import relation_entry
    p = props() if p is None else p
    if not p:
        return {}
    table = load({"properties": p})
    out = {}
    for r in relations:
        pid = one(relation_entry(r)[0], table)
        if pid is not None and p.get(pid, {}).get("datatype") == "time":
            out[r] = pid
    return out


def split(triples, p: dict | None = None) -> tuple[list, list]:
    """(the triples kept, the rejected: one dict each with the triple, the property, the value and the reason)."""
    kept, rejected, _ = _split(triples, p, None)
    return kept, rejected


def split_loose(triples, p: dict | None = None) -> tuple[list, list, list]:
    """Order 0167 (`wiki_loose_dates`): as `split`, but a value that does not parse is read once more by the loose
    forms. A value so read is kept, with the read date as its triple's value. (kept, rejected, reads)."""
    from .wiki_loose_dates import read
    return _split(triples, p, read)


def _split(triples, p, read) -> tuple[list, list, list]:
    from ..reasoning.worlds_agree_rules import as_date
    from .wikikg_relations import relation_entry
    timed = time_relations({r for _, r, _ in triples}, p)
    if not timed:
        return list(triples), [], []
    kept, rejected, reads = [], [], []
    for s, r, o in triples:
        if r in timed:
            so = relation_entry(r)[2] == "so"
            value = s if so else o
            if as_date(value) is None:
                got = read(value) if read is not None else None
                if got:                                  # 0167: read at the precision it holds, its mark kept
                    t = (got["value"], r, o) if so else (s, r, got["value"])
                    kept.append(t)
                    reads.append({"subject": s, "relation": r, "pid": timed[r], "written": value, **got, "triple": t})
                    continue
                rejected.append({"subject": s, "relation": r, "object": o, "pid": timed[r], "value": value,
                                 "reason": f"{r} is a time relation ({timed[r]}) and its value does not parse as a date"})
                continue
        kept.append((s, r, o))
    return kept, rejected, reads


def write(rejected: list, path: str | None = None) -> None:
    path = log_path() if path is None else path
    if path:
        pathlib.Path(path).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rejected), encoding="utf-8")


def cache_parts() -> tuple[list, str]:
    """What the world cache's key takes from this rule when it is on: the property table and the flag."""
    f = table_file()
    return ([str(f)] if f.exists() else []), "dates=on"
