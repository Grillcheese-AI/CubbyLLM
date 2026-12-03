"""exp_0092_rows -- order 0092's read, its questions and its count (split from ``exp_0092_serving.py``): the fresh
"who / what / where is X?" drawn from the wiki world's names the brain's cache never searched, and a fetch that counts
its calls and the ones that raised.

Wired: STANDALONE (``exp_0092_serving.py``).
"""
from __future__ import annotations

import collections
import json
import pathlib
import random
import re

__wiring__ = "STANDALONE"

WHO = {"BORN_ON", "BORN_IN", "DIED_ON", "DIED_IN", "OCCUPATION", "SPOUSE_OF", "EDUCATED_AT", "POSITION_HELD",
       "FIELD_OF_WORK", "WORKS_FOR", "CHILD_OF", "PARENT_OF"}
WHERE = {"LOCATED_IN", "LOCATION_OF"}
SMALL = {"of", "the", "and", "in", "on", "at", "for", "de", "la", "du", "von", "van"}


def searched(cache: pathlib.Path) -> set[str]:
    """Every text the brain's Wikidata cache holds a search for (folded)."""
    out = set()
    for f in cache.glob("*.json") if cache.exists() else []:
        try:
            s = (json.loads(f.read_text(encoding="utf-8")).get("searchinfo") or {}).get("search")
        except (ValueError, OSError, AttributeError):
            continue
        if s:
            out.add(" ".join(s.lower().split()))
    return out


def fresh_rows(n: int, seed: int, seen: set[str]) -> list[dict]:
    """n questions about wiki-world names never searched (at most four words, no digits, three relations or more): who
    for a person, where for a place, what otherwise."""
    from cubbyllm.worlds import wikikg as wk
    rels: dict[str, set] = collections.defaultdict(set)
    for s, r, _o in wk.load_triples():
        rels[s].add(r)
    names = sorted(rels)
    random.Random(seed).shuffle(names)
    out = []
    for s in names:
        w = wk.decamel(s).split()
        name = " ".join([w[0]] + [x.lower() if x.lower() in SMALL else x for x in w[1:]]) if w else ""
        if (len(name) < 4 or len(w) > 4 or len(rels[s]) < 3 or re.search(r"\d", name)
                or not re.match(r"^[A-Z][\w .'-]+$", name) or name.lower() in seen):
            continue                                     # a named thing the world knows well, not a phrase
        kind = "Who" if rels[s] & WHO else "Where" if rels[s] & WHERE else "What"
        out.append({"q": f"{kind} is {name}?", "gold": None, "wording": kind.lower(), "name": name})
        if len(out) == n:
            break
    return out


class Counted:
    """A fetch that counts its calls and the ones that raised (a 429 raises), from any thread."""

    def __init__(self, fetch):
        import threading
        self.fetch, self.calls, self.raised, self.lock = fetch, 0, [], threading.Lock()

    def __call__(self, url):
        with self.lock:
            self.calls += 1
        try:
            return self.fetch(url)
        except Exception as e:
            with self.lock:
                self.raised.append(str(getattr(e, "code", type(e).__name__)))
            raise
