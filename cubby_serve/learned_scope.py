"""cubby_serve/learned_scope.py -- what Cubby learns from a person, each store in its own scope (order 0172, under
``CB_API_ROLES=1``). Cowork, 2026-12-27 20:28: "each gets the narrowest scope: the owner's own. That is the user when
signed in, and the session when anonymous, never across people, a company included."

`SCOPE` holds one setting per store, so a change of mind is a change of value, not a rebuild:

- ``"owner"`` (each store's default): the person's own: the user signed in, else the session.
- ``"company"``: a company's members share it; anyone outside a company keeps their own.
- ``"shared"``: one store for everyone, as before order 0172.

The stores:

- ``facts``: the facts a person teaches (the memory cortex). Their own is a fork of the world they teach into, made at
  their first teaching: what the world held then, and what they teach. Their later turns read it.
- ``episodes``: the ask loop's hippocampus (``CB_ASK_MEMORY=1``; a turn writes it under ``CB_ASK_MEMORY_WRITE=1``).
  Their own is a fork of the one mounted at boot, made at their first turn.
- ``ask_striatum``: the ask loop's striatum, forked the same way.
- ``outcomes``: the mood's striatum (``CB_MOOD_OUTCOMES=1``). Their own starts empty.
- what the ask loop **fetches** (under ``facts``' scope, 0172 reopened): their own is an overlay of the loop's world
  (`cubby_serve/owner_world.py`), empty at their first turn. Their turns read both and write to theirs, so a fact
  whose subject is how they spelled a name never reaches the shared world.
- what the sources **search** (under ``facts``' scope, order 0175, ``CB_CACHE_KEYED=1``): a search's answer is kept in
  the owner's own memory (``cache_keyed.Keyed.memory``), never on disk; the world's records stay in the shared cache.
  Sessions refuse to boot on the old cache, whose files keep every search's text (`refuse_plain_cache`).
- what a **web fetch** tallies (under ``facts``' scope, 0175, Cowork 05:26): the tally, provenance and held set as
  the owner's own over the shared ones (``web_cache.OwnTable``, ``OwnSet``); the shared tally changes only outside
  sessions, and an owner's is never saved.
- the **name links** a turn makes (under ``facts``' scope, 0175 item 2): one spelled the asker's way is their own, in
  memory, over the shared table (``wikidata_ledger.OwnLinks``), never saved or seen by another owner; one whose
  subject is the item's own label goes to the shared table.

What an owner's stores learn stays in this server's memory, for the last `MAX_OWNERS` owners. While ``episodes`` is
not shared, the night (`sleep.py`) and the naps' practice learn only from records made outside an API session
(`shared_record`), so no person's question is consolidated into the memory everyone reads.

`scoped(brain, sid, session, held)` puts the owner's stores on the brain for the session's turn and takes them off
after; the caller holds the turn lock. With no session, nothing changes.

Wired: WIRED (`cubby_serve/rule_api.py`'s turns; `cubby_serve/naps_mount.py`'s night and practice).
"""
from __future__ import annotations

import copy
import os
from collections import OrderedDict
from contextlib import contextmanager

__wiring__ = "WIRED"

SCOPE = {"facts": "owner", "episodes": "owner", "ask_striatum": "owner", "outcomes": "owner"}
SCOPES = ("owner", "company", "shared")
MAX_OWNERS = 10_000                                     # owners whose stores are kept, as many as the sessions kept
_LOOP = (("episodes", "hippocampus"), ("ask_striatum", "striatum"))
_MISSING = object()


def key(store: str, sid: str | None, s) -> tuple | None:
    """Whose `store` a session's turn reads and writes, or None when the store is shared."""
    scope = SCOPE[store]
    if scope not in SCOPES:
        raise ValueError(f"learned_scope.SCOPE[{store!r}] = {scope!r}: one of {SCOPES}")
    if scope == "shared":
        return None
    if scope == "company" and s.tenant:
        return ("company", s.tenant)
    return ("user", s.owner) if s.owner else ("session", sid)


UNSCOPED = ("CB_UNIT_SURVIVAL", "CB_SNN_HOMEOSTASIS")


def refuse_unscoped() -> None:
    """At boot: under ``CB_API_ROLES=1``, refuse a learned store that has no scope yet. The inlet's balance (the unit
    survival and the brake, `cubbyllm.snn.homeostasis`) holds no words, but every session's inputs and certified
    turns move it, and it moves the next person's routing (Cowork, 2026-12-27 21:04: learned, the owner's own). A fork
    for each owner is about 140 KB at the inlet's 8,192 neurons, about 1.4 GB at `MAX_OWNERS`, and the brake's trace
    grows with every piece. So until Nick rules on sharing what is learned, the two flags do not serve with sessions."""
    from cubby_serve import rule_api
    on = [f for f in UNSCOPED if os.environ.get(f, "0") == "1"]
    if rule_api.on() and on:
        raise SystemExit(f"{' and '.join(on)} with CB_API_ROLES=1 is refused: the inlet's balance would be shaped by "
                         "every session's turns and move the next person's replies, and it has no owner's scope yet "
                         "(order 0172; sharing what is learned is Nick's question)")


def refuse_choices(loop) -> None:
    """At boot, after the ask loop is built: under ``CB_API_ROLES=1``, the Wikidata source's choice ledger
    (`WikiResolve.choices`, ``_choices.json`` beside the cache) neither learns nor binds. It is learned with no scope:
    three askers' clarify picks bind a name for every asker, a client can send three ``asker`` strings, and the
    ledger keeps them in plain text (Cowork, 2026-12-27 23:16, as the inlet: until Nick rules on sharing what is
    learned). Its file is not read, written or moved; without sessions, serving keeps it as before."""
    from cubby_serve import rule_api
    if not rule_api.on() or loop is None:
        return
    src = getattr(loop, "source", None)
    for s in (src, *(getattr(src, "sources", None) or ())):
        if getattr(s, "use_choices", False):
            s.use_choices, s.choices = False, {}


def refuse_plain_cache() -> None:
    """At boot: under ``CB_API_ROLES=1``, refuse the old cache layout, which files every search under its text's plain
    hash and keeps the text in the body (order 0175, item 1: no asker's words on disk); ``CB_CACHE_KEYED=1`` serves."""
    from cubby_serve import rule_api
    from cubbyllm.sources import cache_keyed
    if rule_api.on() and not cache_keyed.on():
        raise SystemExit("CB_API_ROLES=1 without CB_CACHE_KEYED=1 is refused: the sources' caches would keep every "
                         "session's search words on disk (order 0175)")


def keyed_sources(loop) -> list:
    """The ask loop's sources that keep a keyed cache (0175): its source, the sources it holds, their Wikidata."""
    src = getattr(loop, "source", None)
    out, seen = [], set()
    for s in (src, *(getattr(src, "sources", None) or ())):
        for x in (s, getattr(s, "wikidata", None)):
            if getattr(x, "keyed", None) is not None and id(x.keyed) not in seen:
                seen.add(id(x.keyed))
                out.append(x.keyed)
    return out


def link_sources(loop) -> list:
    """The ask loop's sources that hold a name table (0175 item 2): its source, the sources it holds, their Wikidata."""
    src = getattr(loop, "source", None)
    out = []
    for s in (src, *(getattr(src, "sources", None) or ())):
        for x in (s, getattr(s, "wikidata", None)):
            if hasattr(x, "_save_links") and all(x is not y for y in out):
                out.append(x)
    return out


def web_sources(loop) -> list:
    """The ask loop's sources that keep a web tally (0175): its source and the sources it holds."""
    src = getattr(loop, "source", None)
    return [s for s in (src, *(getattr(src, "sources", None) or ())) if isinstance(getattr(s, "tally", None), dict)]


def shared_record(rec: dict) -> bool:
    """Whether the night and the naps may learn from an ask record: one made outside an API session, or any while
    the episodes are shared."""
    return not rec.get("session") or SCOPE["episodes"] == "shared"


def fork(obj, *keep):
    """A deep copy of `obj` that shares the read-only parts in `keep` (an encoder, its row vectors)."""
    return copy.deepcopy(obj, {id(x): x for x in keep if x is not None})


def fork_world(world):
    """A world of the owner's own, holding every fact `world` holds; the encoder and the rows stay shared."""
    return fork(world, getattr(world, "enc", None), getattr(world, "_M", None), getattr(world, "oracle", None),
                *getattr(world, "_rows", ()))


def _get(held: OrderedDict, store: str, k: tuple):
    """`held`: owner -> {store: what that owner's turns learned}, the most recent owner last."""
    got = held.get(k)
    if got is None:
        return None
    held.move_to_end(k)
    return got.get(store)


def _put(held: OrderedDict, store: str, k: tuple, v) -> None:
    held.setdefault(k, {})[store] = v
    held.move_to_end(k)
    while len(held) > MAX_OWNERS:
        held.popitem(last=False)


@contextmanager
def scoped(brain, sid: str | None, s, held: OrderedDict):
    if brain is None or s is None:
        yield
        return
    saved, loop = {}, getattr(brain, "ask_loop", None)
    fk = key("facts", sid, s)
    if fk is not None and isinstance(getattr(brain, "worlds", None), dict):
        base, own = brain.worlds, _get(held, "facts", fk) or {}
        saved["worlds"] = base
        brain.worlds = {**base, **own}

        def own_world(name: str):
            """The world this owner teaches `name` into: their fork of it, made now if it is the first time."""
            if name not in own and hasattr(base.get(name), "add"):
                own[name] = brain.worlds[name] = fork_world(base[name])
                _put(held, "facts", fk, own)
            return brain.worlds[name]
        brain._own_world = own_world
    if fk is not None and getattr(loop, "world", None) is not None:   # 0172: what the turn fetches, the owner's own
        from cubby_serve.owner_world import overlay
        got = _get(held, "fetched", fk)
        if got is None or got.base is not loop.world:
            got = overlay(loop.world)
            _put(held, "fetched", fk, got)
        saved["world"] = loop.world
        loop.world = got
    kds = keyed_sources(loop) if fk is not None else []
    if kds:                                              # 0175: what the turn searches, the owner's own, in memory
        mine = _get(held, "searched", fk)
        if mine is None:
            mine = {}
            _put(held, "searched", fk, mine)
        saved["searched"] = [(kd, kd.memory) for kd in kds]
        for kd in kds:
            kd.memory = mine.setdefault(str(kd.new), {})
    srcs = link_sources(loop) if fk is not None else []
    if srcs:                                             # 0175 item 2: the links the turn makes, the owner's own
        from cubbyllm.sources.wikidata_ledger import OwnLinks
        mine = _get(held, "linked", fk)
        if mine is None:
            mine = {}
            _put(held, "linked", fk, mine)
        saved["linked"] = [(x, x.links) for x in srcs]
        for x in srcs:                                   # over the shared table, not the run's own (0175 item 2)
            x.links = OwnLinks(x.links.shared if isinstance(x.links, OwnLinks) else x.links, mine.setdefault(id(x), {}))
    webs = web_sources(loop) if fk is not None else []
    if webs:                                             # 0175: what a web fetch tallies, the owner's own
        from cubbyllm.sources.web_cache import OwnSet, OwnTable
        mine = _get(held, "tallied", fk)
        if mine is None:
            mine = {}
            _put(held, "tallied", fk, mine)
        saved["tallied"] = [(w, w.tally, w.provenance, w.held) for w in webs]
        for w in webs:
            m = mine.setdefault(id(w), {"tally": {}, "provenance": {}, "held": (set(), set())})
            w.tally, w.provenance = OwnTable(w.tally, m["tally"]), OwnTable(w.provenance, m["provenance"])
            w.held = OwnSet(w.held, m["held"])
    for store, attr in _LOOP:
        k = key(store, sid, s)
        if k is not None and getattr(loop, attr, None) is not None:
            got = _get(held, store, k)
            if got is None:
                got = fork(getattr(loop, attr), getattr(getattr(loop, attr), "word_bits", None))
                _put(held, store, k, got)
            saved[attr] = getattr(loop, attr)
            setattr(loop, attr, got)
    k = key("outcomes", sid, s)
    if k is not None:
        from cubbyllm.reasoning.striatum import Striatum
        saved["outcome_striatum"] = brain.__dict__.get("outcome_striatum", _MISSING)
        got = _get(held, "outcomes", k)
        if got is None:
            got = Striatum()
            _put(held, "outcomes", k, got)
        brain.__dict__["outcome_striatum"] = got
    try:
        yield
    finally:
        if "worlds" in saved:
            brain.worlds = saved["worlds"]
            del brain._own_world
        if "world" in saved:
            loop.world = saved["world"]
        for kd, was in saved.get("searched", ()):
            kd.memory = was
        for x, links in saved.get("linked", ()):
            x.links = links
        for w, tally, prov, hold in saved.get("tallied", ()):
            w.tally, w.provenance, w.held = tally, prov, hold
        for _store, attr in _LOOP:
            if attr in saved:
                setattr(loop, attr, saved[attr])
        if "outcome_striatum" in saved:
            if saved["outcome_striatum"] is _MISSING:
                del brain.__dict__["outcome_striatum"]
            else:
                brain.__dict__["outcome_striatum"] = saved["outcome_striatum"]


__all__ = ["MAX_OWNERS", "SCOPE", "SCOPES", "UNSCOPED", "fork", "fork_world", "key", "keyed_sources", "link_sources", "refuse_choices", "refuse_plain_cache",
           "refuse_unscoped", "scoped", "shared_record", "web_sources"]
