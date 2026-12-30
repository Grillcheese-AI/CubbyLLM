"""Order 0172 (reopened, Cowork 2026-12-28 00:22): `StoreRelations` and `TripleIndex` are placed shared only if neither
keeps text from a session's question. A question reaches them through the fetch: its entity and its relation words
go to the source (`WikidataSource.facts`), and learn.py's fetch step stores what comes back (`known.declare`,
`known.add`, `index.declare_relation`, `store.add`). Driven here through the real source with a stubbed API."""
from __future__ import annotations

from cubbyllm.reasoning.index import TripleIndex
from cubbyllm.reasoning.plan_verify import StoreRelations
from cubbyllm.sources.wikidata import WikidataSource

ASKED_ENTITY, ASKED_REL = "obama", "hubby"           # how a person phrased it: a short name, a word of their own


def _fetched(monkeypatch):
    s = WikidataSource(cache_dir=None, sleep_s=0, offline=False, fetch=lambda url: b"{}")
    monkeypatch.setattr(s, "resolve", lambda *a, **k: ("Q76", "Barack Obama"))
    snak = {"datatype": "wikibase-item", "datavalue": {"type": "wikibase-entityid", "value": {"id": "Q13133"}}}
    monkeypatch.setattr(s, "_claims", lambda qid: {"P26": [{"mainsnak": snak, "rank": "normal"}]})
    monkeypatch.setattr(s, "_labels_for", lambda ids: {"P26": "spouse", "Q13133": "Michelle Obama"})
    return s.facts(ASKED_ENTITY, relations=[ASKED_REL])


def _learn(items):
    """learn.py's fetch step, as it stores a source's Triples (lines 645-700)."""
    known, index = StoreRelations([]), TripleIndex()
    for t in items:
        fact = f"{t.obj} is the {t.rel} of {t.subj}"
        index.declare_relation(t.rel)
        known.declare(t.rel)
        index.add(fact)
        known.add(fact)
    return known, index


def test_store_relations_keeps_the_sources_relation_never_the_askers_words(monkeypatch):
    known, _index = _learn(_fetched(monkeypatch))
    held = set(known._rels) | set(known._n) | set(getattr(known, "_declared", set()))
    assert held == {"spouse"}                           # Wikidata's property label
    assert not any(w in r for r in held for w in (ASKED_ENTITY, ASKED_REL))
