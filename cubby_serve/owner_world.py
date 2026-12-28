"""cubby_serve/owner_world.py -- order 0172 (reopened; Cowork, 2026-12-28 00:37): with sessions, what a session's
turn fetches is the owner's own. A fetched fact's subject is the asker's spelling when the name resolved through an
alias (`cubbyllm/sources/wikidata.py`, order 0047: the walk's seed), so a fact learned in one session must not reach
the shared world, or another session's.

`overlay(world)` is the ask loop's world for one owner: the owner's facts in front of the shared world's.
- **Reads see both**, the shared world's first, in the order one world would hold them: the facts (``in``,
  `texts`, `lookup`, the search), the index (`hop`, `about`, `paths`, `by_object`, `relations`: `TripleIndex`'s own
  methods over merged views, so the paraphrase tier counts a relation's facts across both), the provenance and the
  times.
- **Writes go to the owner's:** a fact, its index entry, a declared relation, its provenance and its times.
- **A `Stores` world** (hdc and the others behind the wiki world) keeps the same worlds behind it, with the overlay
  first.
- **Unchanged:** the shared world. It changes only outside sessions.

`learned_scope.scoped` holds one overlay for each owner (`MAX_OWNERS`, the most recent kept), and only with sessions.

Wired: WIRED (`cubby_serve.learned_scope.scoped`, under ``CB_API_ROLES=1``).
"""
from __future__ import annotations

from collections import ChainMap
from collections.abc import Mapping

from cubbyllm.reasoning.index import TripleIndex
from cubbyllm.reasoning.planner import normalize, parse_fact
from cubbyllm.worlds.base import FactStore

__wiring__ = "WIRED"


class _Lists:
    """key -> the shared world's entries, then the owner's (as `dict.get`, which is how `TripleIndex` reads them)."""

    def __init__(self, shared, own) -> None:
        self.shared, self.own = shared, own

    def get(self, key, default=()):
        a, b = self.shared.get(key), self.own.get(key)
        if not b:
            return a if a else (list(default) if default else [])
        if not a:
            return b
        seen = {f for f, _t in a}
        return a + [e for e in b if e[0] not in seen]

    def __contains__(self, key) -> bool:
        return key in self.shared or key in self.own


class _Counts(Mapping):
    """relation -> its facts in both (a missing relation counts 0, as `TripleIndex._rel_n` does)."""

    def __init__(self, shared, own) -> None:
        self.shared, self.own = shared, own

    def __getitem__(self, r) -> int:
        return self.shared.get(r, 0) + self.own.get(r, 0)

    def __iter__(self):
        yield from self.shared
        yield from (r for r in self.own if r not in self.shared)

    def __len__(self) -> int:
        return len(set(self.shared) | set(self.own))


class _Union:
    """A set read through both and added to the owner's."""

    def __init__(self, shared, own) -> None:
        self.shared, self.own = shared, own

    def __contains__(self, x) -> bool:
        return x in self.shared or x in self.own

    def __iter__(self):
        yield from self.shared
        yield from (x for x in self.own if x not in self.shared)

    def __len__(self) -> int:
        return len(self.shared) + sum(1 for x in self.own if x not in self.shared)

    def add(self, x) -> None:
        if x not in self.shared:
            self.own.add(x)


class _Seq:
    """The shared world's texts, then the owner's."""

    def __init__(self, shared, own) -> None:
        self.shared, self.own = shared, own

    def __len__(self) -> int:
        return len(self.shared) + len(self.own)

    def __iter__(self):
        yield from self.shared
        yield from self.own

    def __getitem__(self, i):
        if isinstance(i, slice):
            return list(self)[i]
        n = len(self.shared)
        if i < 0:
            i += len(self)
        return self.shared[i] if i < n else self.own[i - n]

    def __contains__(self, x) -> bool:
        return x in self.shared or x in self.own


class OverlayIndex(TripleIndex):
    """A `TripleIndex` read through the shared world's and written to the owner's."""

    def __init__(self, own: TripleIndex, shared: TripleIndex) -> None:      # noqa: super().__init__ is not called
        self.own, self.shared = own, shared
        for name in ("_by_tail", "_by_subj", "_by_obj"):
            setattr(self, name, _Lists(getattr(shared, name), getattr(own, name)))
        self._rel_n = _Counts(shared._rel_n, own._rel_n)
        self._reused, self._seen = _Union(shared._reused, own._reused), _Union(shared._seen, own._seen)

    n_facts = property(lambda self: self.shared.n_facts + self.own.n_facts)
    n_parsed = property(lambda self: self.shared.n_parsed + self.own.n_parsed)

    def declare_relation(self, rel: str) -> None:
        self._reused.add(normalize(rel))

    def add(self, fact: str):
        """`TripleIndex.add`, split with both worlds' relations, into the owner's."""
        key, own = " ".join(fact.split()), self.own
        if not key or key in self._seen:
            return None
        own._seen.add(key)
        own.n_facts += 1
        t = parse_fact(key, known=self._reused)
        if t is None:
            return None
        own.n_parsed += 1
        entry = (key, t)
        own._by_tail[normalize(f"{t.rel} of {t.subj}")].append(entry)
        own._by_subj[normalize(t.subj)].append(entry)
        own._by_obj[normalize(t.obj)].append(entry)
        r = normalize(t.rel)
        own._rel_n[r] += 1
        if self._rel_n[r] >= 2:
            self._reused.add(r)
        return t


class OverlayFacts:
    """A `FactStore` of the owner's in front of the shared one."""

    _key = staticmethod(FactStore._key)

    def __init__(self, shared: FactStore) -> None:
        own = FactStore(enc=getattr(shared, "enc", None), name=getattr(shared, "name", "facts"))
        own.index = OverlayIndex(own.index, shared.index)                 # the owner's adds split as one world would
        self.base, self.own, self.index = shared, own, own.index
        self.name, self.enc = own.name, own.enc
        self.texts = _Seq(shared.texts, own.texts)
        self.times = ChainMap(own.times, shared.times)
        self.provenance = ChainMap(own.provenance, shared.provenance)

    def __getattr__(self, name):                     # the shared world's other parts (its limits, `contested`, ...)
        return getattr(self.base, name)

    def __len__(self) -> int:
        return len(self.base) + len(self.own)

    def __contains__(self, text: str) -> bool:
        return text in self.own or text in self.base

    def add(self, text: str) -> bool:
        return False if text in self.base else self.own.add(text)

    def lookup(self, plan, hop: int, entity):
        return self.index.hop(plan, hop, entity)

    def __call__(self, query: str, k: int) -> list[tuple[float, str]]:
        best: dict[str, float] = {}
        for s, t in self.base(query, k) + self.own(query, k):
            best[t] = max(s, best.get(t, s))
        return sorted(((s, t) for t, s in best.items()), key=lambda st: (-st[0], st[1]))[:k]


def overlay(world):
    """The owner's world over `world`: a `FactStore`, or a `Stores` whose first world is one."""
    from cubbyllm.worlds.hdc_store import Stores
    if isinstance(world, Stores):
        got = Stores(OverlayFacts(world.primary), *world.others)
        got.base = world
        return got
    return OverlayFacts(world)


__all__ = ["OverlayFacts", "OverlayIndex", "overlay"]
