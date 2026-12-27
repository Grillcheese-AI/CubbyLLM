"""id_read -- a placed question is walked by its ids (order 0157, under ``CB_PLACE_SUBJECT=1`` and ``CB_PLACE_RELATION=1``
both; either off: nothing here runs and the walk is today's).

0156's read certified one wrong answer from a world whose rows carry no ids: the host had placed "Hugh Despenser the
Younger" on Q711383 and the relation on P20, and the walk still went by the wording, found wikikg's triple
``HughDespenserTheYounger DIED_IN HerefordEngland`` first and stopped there (the store's value is Q204720,
Hereford). Here, once the subject is placed on one item and the relation on one property (``place_relation``'s case
"placed", which runs only where the seat wrote a plan), the walk reads that item's statements for that property and
nothing else. The order's rulings:

1. **The live source, by id, first** (today's order, made a read by id). The item's claims are read once
   (``read_live``); the walk then runs on an empty first world with that source alone, pinned to the item by
   ``place_relation``'s hook: no mounted world (wikikg, the memory, the books) can answer it or end it, and no
   fallback is asked. The value said is the source's own label.
2. **Read, and no statement of the property: refused** (``no_statement``), and the store is not asked.
3. **The live source can't be read** (a failed call, an error body, no connection: ``WikidataSource.miss``): the
   store's statements of the property, by id, with its own labels (``STORE.statements``). None there: refused. The
   record says which source answered and, for the store, why the live source wasn't read (``rec["id_read"]``). The
   store's statements carry no dates beside them, so the tier hedges a time-sensitive one.
4. **The seed is the placed name as placed** (``seed_norm``): a placed name keeps its leading article or initial
   ("the gambia", "a austin tate"), so the item it is placed on is the name's, not the stripped string's.
5. **A stopped placement is refused** (``stopped``; under ``CB_PLACE_SUBJECT`` alone): where 0156's rule 7 stopped
   the name, the seat's own seed is not walked (``placement_stopped``).

Wired: WIRED (``AskLoop._ask``: ``seed_norm`` where the seat's plan is read, ``stopped`` after it, ``walker`` around
the walk; ``walker`` sets ``several_values``'s verdict for the walk it runs, order 0155's item 2d).
"""
from __future__ import annotations

import re

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED


def on() -> bool:
    from . import place_relation, place_subject
    return place_subject.on() and place_relation.on()


def fold(s: str) -> str:
    """``planner.normalize`` without the leading article dropped: lower case, punctuation to spaces."""
    return " ".join(re.sub(r"[^\w\s]", " ", s.lower()).split())


def _this_turn(question: str) -> dict:
    """The subject placement's record when it was made on this question (else nothing: an earlier turn's)."""
    from . import place_subject
    last = place_subject.LAST
    return last if last.get("question") is not None and fold(last["question"]) == fold(question) else {}


def seed_norm(question: str, normalize):
    """The seed's normalizer for the seat's plan: a seed that is one of this turn's placed names, as placed (rule 4).
    Off: ``normalize`` itself."""
    if not on():
        return normalize
    placed = {fold(p) for p in _this_turn(question).get("placed") or []}
    return lambda s: fold(s) if fold(s) in placed else normalize(s)


def stopped(question: str) -> bool:
    """Rule 5: the subject placement stopped on this question (a name word left beside the placed span)."""
    from . import place_subject
    return place_subject.on() and bool(_this_turn(question).get("stopped"))


def placed(rec: dict) -> bool:
    return on() and (rec.get("placed_relation") or {}).get("case") == "placed"


def read_live(source, qid: str, pid: str) -> tuple[list | None, str | None]:
    """(the item's statements of the property, None) when the live source was read; (None, why) when it couldn't be."""
    if not hasattr(source, "_claims"):
        return None, "no live source"
    claims = source._claims(qid)
    why = getattr(source, "miss", None)
    if not claims and why:
        return None, why
    return [st for st in (claims or {}).get(pid, []) if st.get("rank") != "deprecated"
            and ((st.get("mainsnak") or {}).get("datavalue"))], None


def store_triples(qid: str, pid: str, rel: str, subj: str) -> list:
    """The store's statements of the property, as the facts the walk reads (its own labels; a date as the live source
    says one)."""
    from ..sources.wikidata_times import time_obj
    from . import place_relation
    from .planner import Triple
    st = place_relation.STORE
    got = st.statements(qid, pid) if st is not None and hasattr(st, "statements") else []
    out = []
    for v in got:
        obj = v.get("label") if "id" in v else time_obj(v["time"], v.get("precision", 11), rdf=True) if "time" in v \
            else None                                    # rdf: the store's BC numbering, read under order 0169's flag
        if obj and " is the " not in obj:
            out.append(Triple(obj=obj, rel=rel, subj=subj))
    return out


class _Only:
    """The walk's one source: the live one's own attributes (its property table, its names), but its facts only
    ``rows`` -- the store's statements of the placed item (or none: the turn that has no statement), for the placed
    name alone. Nothing else is fetched."""

    def __init__(self, live, key: str, rows: list, name: str) -> None:
        self._live, self._key, self._rows, self.name = live, key, rows, name
        self.last, self.times, self.provenance, self.held, self.attributed, self.latent = {}, {}, {}, (), (), False

    def __getattr__(self, name):
        return getattr(self._live, name)

    def facts(self, entity, relations=None, via=None):
        from .planner import Triple, normalize
        if normalize(entity) != self._key:
            return []
        return [Triple(obj=t.obj, rel=t.rel, subj=entity) for t in self._rows]


def walker(loop, learn, rec: dict):
    """The walk for a placed question (``learn`` wrapped): the id read, then the walk on an empty first world with
    the one source that read the item. Records ``rec["id_read"]``: the source, why the live one wasn't read, how many
    statements the property has there."""
    from cubbyllm.worlds.base import FactStore
    from . import several_values
    from .planner import normalize
    pr = rec["placed_relation"]
    qid, pid, rel, key = pr["qid"], pr["pid"], pr["label"], normalize(rec.get("seed") or "")

    def run():
        sts, why = read_live(loop.source, qid, pid)
        if sts is not None:
            got = {"qid": qid, "pid": pid, "source": "live", "statements": len(sts)}
            src = loop.source if sts else _Only(loop.source, key, [], "wikidata")
        else:
            rows = store_triples(qid, pid, rel, key)
            got = {"qid": qid, "pid": pid, "source": "store", "why": why, "statements": len(rows)}
            src = _Only(loop.source, key, rows, "wikidata store")
        store = FactStore(name="id_read")
        token = several_values.prepare(loop.source, qid, pid, sts)    # 0155 2d: several standing values said
        try:
            lr = learn(src=src, store=store)
        finally:
            several_values.done(token)
        if not got["statements"]:
            lr.result.answer, lr.result.verified, lr.result.reason = None, False, "no_statement"
        if store.times and getattr(loop.world, "times", None) is not None:
            loop.world.times.update(store.times)          # the source's dates, where the loop's checks read them
        index = getattr(loop.world, "index", None)        # the relations the source stated, declared where the record
        for r in getattr(getattr(store, "index", None), "_reused", None) or ():   # splits the facts ('date of birth')
            if hasattr(index, "declare_relation"):
                index.declare_relation(r)
        rec["id_read"] = got
        return lr
    return run
