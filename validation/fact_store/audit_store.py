"""validation/fact_store/audit_store.py -- 0055's audit read from the hot Wikidata store, not the live API (order 0101
step 7: 0055 amended its step 0 to read "from the dump" and reported it not run).

``StoreWd`` has the two calls `audit.classify` makes of `audit_wd.Wd`, answered by `wdstore serve` (the store the
ask loop reads, `CUBBY_WD_STORE`; its own pipe, read-only; no network):
  search_exact(name, lang)  the items whose label or alias, in that language or ``mul``, is the name: the store's name
                            index, exact or accent-folded hits, every one (never a top few; ``truncated`` is False)
  entities(qids, props)     each item as ``wbgetentities`` shapes it: ``claims`` {Pnnn: [{mainsnak, qualifiers,
                            rank}]}, ``labels`` and ``aliases`` (English, French, ``mul``). Every statement the store
                            holds is given, at every rank; qualifiers hot and cold. An item the store does not hold is
                            absent (``missing`` counts them), as a deleted item is on the API
The store's values become the API's datavalues: an item -> ``wikibase-entityid``; a dateTime literal with its value
node's precision -> ``time`` ("+" added before a year with no sign); a decimal -> ``quantity``; a string or an IRI ->
``string``; a language-tagged text -> ``monolingualtext``; anything else (coordinates) is not a value the audit reads.
``pointing_at(qid, limit)``: the subjects with a statement whose value is the item ({pid, subj, rank}), and the total.
``facts_only`` (the ceiling's setting): only the statements the store world can say are given -- a property whose
datatype is in `wd_store_values.SAYABLE` (an item, a time, a quantity, a string, a text) -- less Commons' category and
gallery (P373, P935: strings that name a page, not a fact; found by the probe: "Mario Kart" matched a gold). An
external id, a URL or a file is then never a hit.

Wired: STANDALONE (`validation/system_eval/ceiling_0101.py`).
"""
from __future__ import annotations

import types

__wiring__ = "STANDALONE"

RANKS = {0: "deprecated", 1: "normal", 2: "preferred"}
NOT_FACTS = {373, 935}                                   # Commons category, Commons gallery
LANGS = ("en", "fr", "mul")
CACHE = 50_000


def _time(lit: str, node: dict | None) -> dict | None:
    if not node:
        return None
    try:
        prec = int(node.get("wikibase:timePrecision", ""))
    except ValueError:
        return None
    lit = str(node.get("wikibase:timeValue") or lit)
    return {"time": lit if lit[:1] in "+-" else "+" + lit, "precision": prec}


def datavalue(v, node: dict | None) -> dict | None:
    """A store value (and its value node) as the API's datavalue, or None."""
    if not isinstance(v, dict):
        return None
    if "entity" in v:
        return {"type": "wikibase-entityid", "value": {"id": v["entity"]}}
    if "str" in v:
        return {"type": "string", "value": v["str"]}
    if "iri" in v:
        return {"type": "string", "value": v["iri"]}
    if "mono" in v:
        return {"type": "monolingualtext", "value": {"text": v["mono"][0], "language": v["mono"][1]}}
    if "typed" in v:
        lit, kind = v["typed"][0], v["typed"][1]
        if kind == "xsd:dateTime":
            t = _time(lit, node)
            return {"type": "time", "value": t} if t else None
        if kind in ("xsd:decimal", "xsd:integer", "xsd:double"):
            unit = str((node or {}).get("wikibase:quantityUnit") or "wd:Q199")       # Q199: the unit "1"
            return {"type": "quantity", "value": {"amount": str(lit), "unit": "1" if unit == "wd:Q199" else
                                                  "http://www.wikidata.org/entity/" + unit.split(":")[-1]}}
    return None


def _snaks(pairs, node_pairs, nodes: dict) -> dict:
    node_of = {}
    for p, n in node_pairs or []:
        node_of.setdefault(p, []).append(n)
    out = {}
    for p, v in pairs or []:
        ns = node_of.get(p) or []                        # a pid's value nodes, in the order of its values
        node = (nodes or {}).get(ns.pop(0)) if ns and isinstance(v, dict) and "typed" in v else None
        dv = datavalue(v, node)
        if dv:
            out.setdefault(f"P{p}", []).append({"snaktype": "value", "datavalue": dv})
    return out


def entity(e: dict, keep=None) -> dict:
    """One ``get`` answer (with its nodes) in the API's shape; ``keep``: the pids given (None: all)."""
    nodes = e.get("nodes") or {}
    claims = {}
    for s in e.get("statements") or []:
        if keep is not None and s.get("pid") not in keep:
            continue
        dv = datavalue(s.get("value"), nodes.get(s.get("value_node") or ""))
        snak = {"snaktype": "value", "datavalue": dv} if dv else {"snaktype": "somevalue"}
        quals = _snaks(list(s.get("hot_qualifiers") or []) + list(s.get("cold_qualifiers") or []),
                       list(s.get("hot_qualifier_nodes") or []) + list(s.get("cold_qualifier_nodes") or []), nodes)
        claims.setdefault(f"P{s['pid']}", []).append({"mainsnak": snak, "qualifiers": quals,
                                                      "rank": RANKS.get(s.get("rank"), "normal"), "guid": s.get("guid")})
    labels, aliases = {}, {}
    for lang, kind, text in e.get("names") or []:
        if lang not in LANGS:
            continue
        if kind == 0:
            labels.setdefault(lang, {"language": lang, "value": text})
        elif kind == 1:
            aliases.setdefault(lang, []).append({"language": lang, "value": text})
    return {"id": e.get("id"), "claims": claims, "labels": labels, "aliases": aliases}


class StoreWd:
    """The audit's `Wd`, read from the store (module doc)."""

    def __init__(self, ask=None, facts_only: bool = False) -> None:
        if ask is None:
            from cubby_serve.board.store_client import StoreClient
            from cubbyllm.local_paths import value
            ask = StoreClient(value("CUBBY_WDSTORE_EXE"), value("CUBBY_WD_STORE")).ask
            from cubby_serve.wd_world import cold_check  # 0136: a run on a store without its cold tier stops
            if (cold := cold_check(value("CUBBY_WD_STORE"), ask)):
                raise SystemExit(cold)
        self.ask = ask
        self.src = types.SimpleNamespace(calls=0)        # the audit prints its count of calls
        self.missing: set[str] = set()
        self._ents: dict[str, dict | None] = {}
        self.keep = self._sayable() if facts_only else None

    def _sayable(self) -> set[int]:
        from cubbyllm.worlds.wd_store_values import SAYABLE
        keep = set()
        for lo in range(1, 14_001, 1000):                # as `WdStoreWorld` reads every property's datatype
            got = self._call({"op": "brief", "ids": [f"P{i}" for i in range(lo, lo + 1000)], "lang": "en"})
            keep |= {int(p[1:]) for p, b in got.items() if p.startswith("P") and (b or {}).get("datatype") in SAYABLE}
        if not keep:
            raise RuntimeError("the store gave no properties")
        return keep - NOT_FACTS

    def _call(self, req: dict):
        self.src.calls += 1
        return self.ask(req) or {}

    def search_exact(self, name: str, lang: str) -> tuple[list[str], bool]:
        from cubbyllm.reasoning.planner import normalize
        out = []
        for h in self._call({"op": "name", "text": normalize(name)}).get("hits", []):
            if h.get("lang") in (lang, "mul") and h.get("kind") in (0, 1) and h.get("how") in ("exact", "folded") \
                    and h["id"] not in out:
                out.append(h["id"])
        return out, False

    def _get(self, q: str) -> dict | None:
        if q not in self._ents:
            if len(self._ents) >= CACHE:
                self._ents.pop(next(iter(self._ents)))
            e = self._call({"op": "get", "id": q, "nodes": True})
            self._ents[q] = entity(e, self.keep) if e.get("found") else None
            if not e.get("found"):
                self.missing.add(q)
        return self._ents[q]

    def entities(self, qids, props: str = "claims", langs: str = "en|fr|mul") -> dict:
        return {q: e for q in dict.fromkeys(qids) if q for e in [self._get(q)] if e is not None}

    def pointing_at(self, qid: str, limit: int = 1000) -> tuple[list[dict], int]:
        got = self._call({"op": "pointing_at", "value": qid, "limit": limit})
        return ([{"pid": f"P{p}", "subj": s, "rank": RANKS.get(r, "normal")} for p, s, r, _best in got.get("hits", [])],
                int(got.get("total") or 0))


__all__ = ["NOT_FACTS", "RANKS", "StoreWd", "datavalue", "entity"]
