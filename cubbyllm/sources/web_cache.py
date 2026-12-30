"""cubbyllm/sources/web_cache.py -- the web source's cache and politeness: searches and pages cached a day, the
sites' tally, robots.txt honoured before a page is read. Split out of web.py (order 0031) as a mixin of WebSource,
verbatim. Under order 0175's keyed layout (``CB_CACHE_KEYED=1``, ``cache_keyed``): files in the new folder under a
keyed hash, a body without its key's text, the archive without the query's text, the old folder only read; under
sessions a search stays in the owner's memory.

Wired: WIRED (WebSource).
"""
from __future__ import annotations

import hashlib
import copy
import json
import pathlib
import time
import urllib.robotparser
from .web_pages import parse_page
from .web_search import Hit, UA

__wiring__ = "WIRED"


class WebCache:
    """WebSource's cache, tally and robots (a mixin; order 0031)."""

    # -- cache ---------------------------------------------------------------------------------------
    def _path(self, kind: str, key: str) -> pathlib.Path | None:
        if not self.cache:
            return None
        keyed = getattr(self, "keyed", None)
        if keyed is not None:                                     # 0175: the new folder, the name a keyed hash
            return keyed.file(f"{kind}_{keyed.h(key, 24)}.json")
        return self.cache / f"{kind}_{hashlib.sha256(key.encode('utf-8')).hexdigest()[:24]}.json"

    def _cached(self, kind: str, key: str, make):
        keyed = getattr(self, "keyed", None)
        if keyed is not None:
            return self._cached_keyed(keyed, kind, key, make)
        path = self._path(kind, key)
        if path and path.is_file():
            try:
                rec = json.loads(path.read_text(encoding="utf-8"))
                if self.offline or time.time() - rec.get("t", 0) < self.ttl_s:
                    return rec["v"]
            except (OSError, ValueError, KeyError):
                pass
        if self.offline:
            return None
        v = make()
        if path and v is not None:
            path.write_text(json.dumps({"t": time.time(), "key": key[:300], "v": v}, ensure_ascii=False), encoding="utf-8")
        return v

    def _cached_keyed(self, keyed, kind: str, key: str, make):
        """0175: the owner's memory for a search under sessions, then the new folder, then the old one (only read). A
        search under sessions is written to the owner's memory; anything else to the new folder, without its key."""
        mem = keyed.memory if kind.startswith("search") else None
        name = f"{kind}_{keyed.h(key, 24)}.json"
        frozen = self.offline or keyed.pin is not None            # 0175 item 3: a pinned read's time is frozen
        rec = mem.get(name) if mem is not None else None
        if rec is not None and (frozen or time.time() - rec["t"] < self.ttl_s):   # the same TTL as on disk
            return rec["v"]
        for p in keyed.reads(name, f"{kind}_{hashlib.sha256(key.encode('utf-8')).hexdigest()[:24]}.json"):
            if p.is_file():
                try:
                    rec = json.loads(p.read_text(encoding="utf-8"))
                    if frozen or time.time() - rec.get("t", 0) < self.ttl_s:
                        return rec["v"]
                except (OSError, ValueError, KeyError):
                    pass
        if self.offline:
            return None
        v = make()
        if v is not None and keyed.pin is not None:               # item 3: a pinned read's live fetch, listed
            keyed.pin.fetched(f"{kind}|{key}", v)
        if v is not None and mem is not None:
            mem[name] = {"t": time.time(), "v": v}
        elif v is not None:
            keyed.file(name).write_text(json.dumps({"t": time.time(), "v": v}, ensure_ascii=False), encoding="utf-8")
        return v

    def _tally_path(self):
        keyed = getattr(self, "keyed", None)
        return keyed.file("tally.json") if keyed is not None else self.cache / "tally.json" if self.cache else None

    def _load_tally(self) -> dict:
        keyed = getattr(self, "keyed", None)
        p = self._tally_path()
        if keyed is not None:                                     # 0175: the new tally, else the old one, read once
            p = keyed.read_file("tally.json", "tally.json")
        if p and p.is_file():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return {}
        return {}

    def _save_tally(self) -> None:
        if isinstance(self.tally, OwnTable):                      # 0175 (sessions): an owner's tally is never saved
            return
        if self.cache:
            self._tally_path().write_text(json.dumps(self.tally, ensure_ascii=False), encoding="utf-8")

    def _archive(self, q: str, hits: list[Hit]) -> None:
        """Every live search, kept -- only when the backend's licence permits storing its results."""
        keyed = getattr(self, "keyed", None)
        if keyed is not None and keyed.memory is not None:
            return                                                # 0175, sessions: a search stays in memory
        if self.cache and getattr(self.backend, "license", None):
            where = keyed.file("searches.jsonl") if keyed is not None else self.cache / "searches.jsonl"
            asked = {"q_key": keyed.h(q)} if keyed is not None else {"q": q}   # 0175: never the query's text
            with open(where, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"t": round(time.time(), 1), "backend": self.backend.name, "license": self.backend.license,
                                     **asked, "hits": [h.__dict__ for h in hits]}, ensure_ascii=False) + "\n")

    # -- transport -----------------------------------------------------------------------------------
    def _search(self, q: str) -> list[Hit]:
        def make():
            self.calls["search"] += 1
            hits = self.backend.search(q, self.results)
            if hits is not None:
                self._archive(q, hits)
            return None if hits is None else [h.__dict__ for h in hits]
        got = self._cached(f"search_{self.backend.name}", f"{q}|{self.results}", make)
        return [Hit(**h) for h in (got or [])]

    def _allowed(self, url: str) -> bool:
        if not self.robots:
            return True
        sp = urllib.parse.urlsplit(url)
        host = f"{sp.scheme}://{sp.netloc}"
        if host not in self._robots:
            got = self.http(f"{host}/robots.txt", timeout_s=8, limit=300_000)
            rp = None
            if got is not None:
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(got[1].decode("utf-8", "replace").splitlines())
            self._robots[host] = rp
        rp = self._robots[host]
        return rp is None or rp.can_fetch(UA, url)

    def _page(self, url: str) -> dict | None:
        def make():
            if not self._allowed(url):
                return {"robots": "disallowed"}
            self.calls["page"] += 1
            got = self.http(url)
            if got is None or "html" not in (got[0] or "").lower():
                return None
            return parse_page(got[1], got[0])
        return self._cached("page", url, make)


class OwnTable:
    """Order 0175 (sessions, Cowork 05:26: the overlay rule): a web source's tally or provenance as one owner's turn
    sees it: their own entries over the shared ones. A write goes to their own; an entry the turn changes is copied
    into it first, so the shared table changes only outside sessions. ``learned_scope.scoped`` puts it on for the turn."""

    def __init__(self, shared: dict, own: dict) -> None:
        self.shared, self.own = shared, own

    def __contains__(self, k) -> bool:
        return k in self.own or k in self.shared

    def get(self, k, default=None):
        return self.own[k] if k in self.own else self.shared.get(k, default)

    def __getitem__(self, k):
        return self.own[k] if k in self.own else self.shared[k]

    def __setitem__(self, k, v) -> None:
        self.own[k] = v

    def setdefault(self, k, default=None):
        if k not in self.own:
            self.own[k] = copy.deepcopy(self.shared[k]) if k in self.shared else default
        return self.own[k]

    def items(self):
        yield from self.own.items()
        yield from ((k, v) for k, v in self.shared.items() if k not in self.own)

    def __iter__(self):
        return (k for k, _v in self.items())

    def __len__(self) -> int:
        return len(self.own) + sum(1 for k in self.shared if k not in self.own)


class OwnSet:
    """The held set as one owner's turn sees it (0175, sessions): the shared set, with what their turns added and
    released (``mine = (added, released)``); the shared set changes only outside sessions."""

    def __init__(self, shared: set, mine: tuple) -> None:
        self.shared, (self.added, self.released) = shared, mine

    def __contains__(self, k) -> bool:
        return k in self.added or (k in self.shared and k not in self.released)

    def add(self, k) -> None:
        self.added.add(k)
        self.released.discard(k)

    def discard(self, k) -> None:
        self.added.discard(k)
        self.released.add(k)

    def __iter__(self):
        yield from self.added
        yield from (k for k in self.shared if k not in self.added and k not in self.released)
