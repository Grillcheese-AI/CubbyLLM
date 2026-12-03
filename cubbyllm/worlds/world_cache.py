"""world_cache -- a built world kept on disk and read back while its sources are unchanged (order 0092, addendum step
9; ``CB_WORLD_CACHE=1``, or a folder; off by default).

Step 9's read: the wiki world's build is 13.6 s of the boot (hygiene 1.5 s, the facts 1.8 s, the store and its
triple index 10 s); the built store reads back from a pickle in 1.4 s. The key is every source file's path, size and
modification time and the content of the code that builds it (the world's own modules), so a new export or a changed
rule builds afresh; the file is written whole (a temporary file renamed into place) beside the data (``1``) or in the
folder the flag names (a run that must not write beside shared data), never committed. A file that does not read back is moved aside and the world built as before. Off: nothing read or written.

Wired: WIRED (``cubbyllm.worlds.wikikg.wiki_world``).
"""
from __future__ import annotations

import hashlib
import os
import pathlib
import pickle

from ..core.protocols import Wiring

__wiring__ = Wiring.WIRED


def on() -> bool:
    return os.environ.get("CB_WORLD_CACHE", "") not in ("", "0")


def folder(beside: str) -> str:
    """Where the kept file goes: ``beside`` (the data's folder) for ``1``, else the folder the flag names."""
    v = os.environ.get("CB_WORLD_CACHE", "")
    if v == "1":
        return beside
    os.makedirs(v, exist_ok=True)
    return v


def key(sources: list[str], code: list[str], extra: str = "") -> str:
    """The sources' (path, size, mtime) and the builder code's bytes, hashed."""
    h = hashlib.sha256(extra.encode())
    for s in sources:
        st = os.stat(s)
        h.update(f"{os.path.abspath(s)}|{st.st_size}|{st.st_mtime_ns}".encode())
    for c in code:
        h.update(pathlib.Path(c).read_bytes())
    return h.hexdigest()[:20]


def cached(folder: str, name: str, sources: list[str], code: list[str], build, extra: str = "", log=None):
    """`build()`'s result, read from ``<folder>/_world_<name>_<key>.pkl`` when it is there, else built and kept."""
    path = pathlib.Path(folder) / f"_world_{name}_{key(sources, code, extra)}.pkl"
    if path.exists():
        try:
            with open(path, "rb") as f:
                got = pickle.load(f)
            if log:
                log(f"  world cache: {name} read back from {path.name}")
            return got
        except Exception:                                # noqa: BLE001 -- a torn or stale file: aside, then built
            path.replace(path.with_suffix(".bad"))
    got = build()
    tmp = path.with_suffix(".part")
    try:
        with open(tmp, "wb") as f:
            pickle.dump(got, f, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(path)
        if log:
            log(f"  world cache: {name} kept as {path.name}")
    except OSError:                                      # a full or read-only disk: served, not kept
        pass
    return got
