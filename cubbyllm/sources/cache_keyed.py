"""cubbyllm/sources/cache_keyed.py -- order 0175, item 1 (``CB_CACHE_KEYED=1``; off by default, and off nothing here
runs and every cache is written as before): no asker's words on disk.

A source's cache gets a new folder beside the old one (``<cache>_keyed``), and the old folder is only read:
- **file names** are a keyed hash of the request (HMAC-SHA256 with a secret made once, kept beside the new folder in
  ``<cache>_keyed.key``), so a name can't be found by hashing a guessed phrase;
- **a search's body** is written without ``searchinfo``, the API's echo of the searched text. The hits stay: they are
  the world's labels;
- **the old folder** answers a request the new one has not got, by its old name. A torn or error file there is a miss
  and stays where it is; nothing there is written, renamed or deleted;
- **tables keyed by text** (the name table, the clarify ledger) take ``Keyed.h(text)`` as their key; their old files
  are read once, their keys hashed in memory, and only the new folder's file is written;
- **in memory, by owner** (``memory``): under sessions (0172's SCOPE, ``cubby_serve.learned_scope``) a search's body
  goes to the dict the server puts here for the turn's owner, and never to disk. A search still reads what is on
  disk already: reading writes nothing, so it carries nothing from one owner to another.

Wired: WIRED (``wikidata.WikidataSource``, ``wikidata_parallel``, ``wikidata_ledger``, ``web_cache.WebCache``).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import pathlib
import time
import urllib.parse

__wiring__ = "WIRED"

FLAG = "CB_CACHE_KEYED"
SUFFIX = "_keyed"
SEARCHES = ("wbsearchentities",)                 # the requests whose body echoes the asker's words


def on() -> bool:
    return os.environ.get(FLAG, "0") == "1"


def secret(new: pathlib.Path) -> bytes:
    """The key beside the new folder, made once (exclusive create: two processes starting at once share one)."""
    p = new.with_name(new.name + ".key")
    for _ in range(50):
        try:
            with open(p, "x", encoding="utf-8") as f:
                f.write(os.urandom(32).hex())
        except FileExistsError:
            pass
        text = p.read_text(encoding="utf-8").strip()
        if len(text) == 64:
            return bytes.fromhex(text)
        time.sleep(0.02)                                 # another process is writing it
    raise RuntimeError(f"{p.name}: no key")


def old_name(params: dict) -> str:
    """The name the old cache files a request under (``WikidataSource._get`` before 0175)."""
    return hashlib.sha256(urllib.parse.urlencode(sorted(params.items())).encode()).hexdigest()[:24] + ".json"


def scrub(params: dict, data):
    """The body as the new folder keeps it: a search without its echo of the searched text."""
    if params.get("action") in SEARCHES and isinstance(data, dict) and "searchinfo" in data:
        data = {k: v for k, v in data.items() if k != "searchinfo"}
    return data


class Keyed:
    """The new folder beside ``old``, its key, and the old folder read-only."""

    def __init__(self, old: pathlib.Path) -> None:
        self.old = pathlib.Path(old)
        self.new = self.old.with_name(self.old.name + SUFFIX)
        self.new.mkdir(parents=True, exist_ok=True)
        self.key = secret(self.new)
        self.memory: dict | None = None                  # sessions: the turn's owner's own searches (0172's SCOPE)

    def h(self, text: str, n: int = 32) -> str:
        return hmac.new(self.key, text.encode("utf-8"), hashlib.sha256).hexdigest()[:n]

    def path(self, params: dict) -> pathlib.Path:
        return self.new / f"{self.h(urllib.parse.urlencode(sorted(params.items())))}.json"

    def file(self, name: str) -> pathlib.Path:
        return self.new / name

    def _in_memory(self, params: dict) -> bool:
        return self.memory is not None and params.get("action") in SEARCHES

    def has(self, params: dict) -> bool:
        if self._in_memory(params) and self.path(params).name in self.memory:
            return True
        return self.path(params).exists() or (self.old / old_name(params)).exists()

    def where(self, params: dict) -> pathlib.Path | None:
        """The file that holds the request now, new folder first; None if neither does."""
        for p in (self.path(params), self.old / old_name(params)):
            if p.exists():
                return p
        return None

    def read(self, params: dict, bad) -> dict | None:
        """The cached body, or None (a miss). ``bad(body)``: an error body an older run cached, a miss here too.
        A torn or bad file in the new folder is moved aside there; one in the old folder is left as it is."""
        if self._in_memory(params) and self.path(params).name in self.memory:
            return self.memory[self.path(params).name]
        new = self.path(params)
        for p in (new, self.old / old_name(params)):
            if not p.exists():
                continue
            try:
                got = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                got = None
            if got is not None and not bad(got):
                return got
            if p == new:
                p.replace(p.with_suffix(".torn" if got is None else ".error"))
            return None                                   # the new file was bad, or the old one: a miss
        return None

    def write(self, params: dict, data) -> None:
        data = scrub(params, data)
        if self._in_memory(params):
            self.memory[self.path(params).name] = data
            return
        p = self.path(params)
        tmp = p.with_suffix(".part")
        tmp.write_text(json.dumps(data), encoding="utf-8")
        tmp.replace(p)

    def table(self, name: str, key) -> dict:
        """A text-keyed table: the new folder's file (keys hashed already), over the old file's (keys hashed here).
        ``key(text)``: the hashed key of an old entry's text."""
        out: dict = {}
        for p, hashed in ((self.old / name, False), (self.new / name, True)):
            if p.exists():
                try:
                    got = json.loads(p.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                for k, v in got.items():
                    out[k if hashed else key(k)] = v
        return out
