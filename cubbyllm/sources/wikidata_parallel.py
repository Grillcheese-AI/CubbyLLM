"""wikidata_parallel -- the Wikidata source when serving (order 0092, step 2; ``CB_WD_PARALLEL=1``, off by default).

Step 1's read: Wikidata was 59% of an ask's time, half the network and half the 0.2 s pause after each call, the
calls one after another. On:
- no pause after a call (benches and bulk runs leave the flag off and keep it);
- the independent calls of one lookup in flight together, at most ``IN_FLIGHT`` (4): a label lookup's 50-id chunks;
- the claims of several candidate items in one ``wbgetentities`` call (up to 50 ids), each item's part then cached
  under the key its own call has, so every later read of one item finds it as before.
The results are merged in the order the sequential source takes them: the same labels, the same claims, the same
facts. Off, ``get_all`` and ``claims_of`` are the sequential loops they replace, call for call.

Threads: only ``_get`` runs in a worker (the cache keeps its whole-file rename; the call count takes a lock); the
labels, the links and the choices are written by the calling thread (the links and choices files take a lock in
``wikidata_resolve``).

Wired: WIRED (``WikidataSource._get`` / ``_labels_for``, ``WikiResolve.resolve``, ``WikiNamesakes.decide``).
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import threading
import urllib.parse

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED

IN_FLIGHT = 4                                            # Wikidata's etiquette, and the order's limit
BATCH = 50                                               # wbgetentities' most ids a call
CALLS = threading.Lock()                                 # the source's call count, from its workers
_pool: cf.ThreadPoolExecutor | None = None
_pool_lock = threading.Lock()


def on() -> bool:
    return os.environ.get("CB_WD_PARALLEL") == "1"


def pause(sleep_s: float) -> float:
    """The pause after a call: the source's own off, none on."""
    return 0.0 if on() else sleep_s


def _workers() -> cf.ThreadPoolExecutor:
    global _pool
    with _pool_lock:
        if _pool is None:
            _pool = cf.ThreadPoolExecutor(IN_FLIGHT, thread_name_prefix="wikidata")
        return _pool


def get_all(src, params: list[dict]) -> list:
    """Each call's answer, in the order given: one after another off, at most IN_FLIGHT at once on."""
    if not on() or len(params) < 2:
        return [src._get(p) for p in params]
    return list(_workers().map(src._get, params))


def _key_path(src, params: dict):
    p = dict(params, format="json")                      # the key WikidataSource._get files a call under
    key = hashlib.sha256(urllib.parse.urlencode(sorted(p.items())).encode()).hexdigest()[:24]
    return src.cache / f"{key}.json" if src.cache else None


def _one(qid: str) -> dict:
    return {"action": "wbgetentities", "ids": qid, "props": "claims", "languages": "en"}


def claims_of(src, qids: list[str]) -> dict:
    """{qid: its claims} for each item, in the order given. On, with a cache: the items not yet cached are read in
    one call (50 a call), and each item's part is filed under its own call's key; an item the batch does not return
    as itself (a redirect, a missing item) is read alone, as before."""
    qids = list(dict.fromkeys(qids))
    if on() and src.cache and not src.offline and src.fetch is not None:
        keyed = getattr(src, "keyed", None)              # 0175 (CB_CACHE_KEYED): the new folder, the old one read-only
        need = [q for q in qids if not (keyed.has(dict(_one(q), format="json")) if keyed is not None
                                        else _key_path(src, _one(q)).exists())]
        for i in range(0, len(need), BATCH) if len(need) > 1 else ():
            chunk = need[i:i + BATCH]
            data = src._get({"action": "wbgetentities", "ids": "|".join(chunk), "props": "claims", "languages": "en"})
            ents = (data or {}).get("entities") or {}
            for q in chunk:
                ent = ents.get(q)
                if not ent or ent.get("id") != q or "missing" in ent:
                    continue
                if keyed is not None:
                    keyed.write(dict(_one(q), format="json"), {"entities": {q: ent}, "success": 1})
                    continue
                path = _key_path(src, _one(q))
                tmp = path.with_suffix(".part")
                tmp.write_text(json.dumps({"entities": {q: ent}, "success": 1}), encoding="utf-8")
                tmp.replace(path)
    return {q: src._claims(q) for q in qids}
