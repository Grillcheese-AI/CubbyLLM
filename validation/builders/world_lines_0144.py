"""validation/builders/world_lines_0144.py -- order 0144, step 3: every document starts with one line naming its world.

``world: reality``, ``world: fiction`` or ``world: web``, as plain text: no new token, the tokenizer stays. The line is
fixed by source (``WORLDS``) before the build; a source not in it stops the build. A tokenized shard (``<name>.u32``,
each document ended by ``</s>``) is rewritten with the line's ids at the start of every document:

- ``insert(src, dst, line, eos)`` streams the shard in chunks (a 25 GB shard never sits in memory) and returns the
  document starts it found, so the cache's offsets (``_sizes.json``, ``_holdout.json``, ``_subset.json``) move with
  ``shift``: an old offset moves by the line's length once per document that starts at or before it.
- ``insert_by_doc`` / ``move`` / ``verify_by_doc``: the same with a world a document, for a shard whose documents
  are not all one world (0109's entity lines: a fictional entity's document is fiction, its ``reality:<Era>`` cut;
  Cowork, 2026-12-26 01:49).
- ``verify(path, world, eos)`` is the check the order pins: every document starts with its world's line, the line
  occurs exactly once per document, and no other world's line occurs at all. The build runs it on each shard it
  writes and stops on a failure.

**The mapping is approved** (Cowork, 2026-12-25 22:25, as it applies 0144's own rule), with ``kbtxt`` sent to web: it
holds fiction (about 24% of its bytes, 840 of its 2,157 files, by a signal calibrated on ``books``' split at 0.90
precision and 0.89 recall; ``validation/builders/kbtxt_fiction_0144.py``, log
``validation/logs/kbtxt_fiction_0144_2026-12-25.json``). A split by that signal would call about a tenth of its fiction
real, so the shard goes whole to web, the world of sources that mix both. ``commonsense`` (0142's shard) applies only
once Nick has ruled on 0142's files; until then no shard of 0142's is built or staged.

Wired: STANDALONE (the 0144 shard build; nothing in ``cubbyllm/`` imports it).
"""
from __future__ import annotations

import numpy as np

__wiring__ = "STANDALONE"

LINES = {w: f"world: {w}\n" for w in ("reality", "fiction", "web")}
WORLDS = {  # approved (Cowork, 2026-12-25 22:25); the order fixes: Wikipedia, entity lines, facts, news, papers ->
    #         reality; novels, plays, poems -> fiction; unified's general web -> web. kbtxt -> web: it mixes both
    "wiki_full": "reality", "wikipedia": "reality", "wikibooks": "reality", "kbtxt": "web",
    "verified_facts": "reality", "arxiv": "reality", "nemotron_legal": "reality",
    "facts": "reality", "dev_facts": "reality", "entity_lines": "reality", "commonsense": "reality",
    "unified": "web", "fineweb_edu": "web", "nemotron_qa": "web", "pretrain_ext": "web",
    "nemotron_code": "web", "chat": "web", "convs": "web", "math": "web", "plans": "web",
    "books_fiction": "fiction", "books_other": "reality", "creative": "fiction"}
# Fictional entities in the reality shards built from Wikidata (approved, Cowork, 2026-12-26 01:49): an item is
# fictional when a P31 class is "fictional entity" (Q14897293) or under it (the store's closure, 10,121 classes).
# The dev facts and the facts shard leave them out (``--drop``). 0109's entity lines keep them: their documents are
# fiction, with each ``reality:<Era>`` cut (``insert_by_doc``; `entity_worlds_0144`).
CHUNK = 1 << 26                                          # 64M tokens (256 MB) a read


def world_of(source: str) -> str:
    if source not in WORLDS:
        raise KeyError(f"no world fixed for source {source!r}: fix it in WORLDS before the build")
    return WORLDS[source]


def line_ids(tk, world: str) -> np.ndarray:
    """The line's token ids, as the base's tokenizer encodes it on its own (``add_special_tokens=False``)."""
    return np.asarray(tk.encode(LINES[world], add_special_tokens=False).ids, dtype=np.uint32)


def insert(src, dst, line: np.ndarray, eos: int, chunk: int = CHUNK) -> np.ndarray:
    """Write ``src`` (a ``.u32`` path) to ``dst`` with ``line`` at every document's start; the old offsets where a
    document starts (0, and each position after an ``eos``)."""
    a = np.memmap(src, dtype=np.uint32, mode="r")
    starts = [np.zeros(1, dtype=np.int64)] if len(a) else []
    line = np.asarray(line, dtype=np.uint32)
    with open(dst, "wb") as f:
        for lo in range(0, len(a), chunk):
            part = np.asarray(a[lo:lo + chunk])
            ends = np.flatnonzero(part == eos) + 1          # a document starts right after its predecessor's </s>
            ends = ends[ends + lo < len(a)]
            cut = np.concatenate([[0], ends, [len(part)]])
            for i in range(len(cut) - 1):
                if i > 0 or lo == 0:
                    line.tofile(f)
                part[cut[i]:cut[i + 1]].tofile(f)
            starts.append(ends.astype(np.int64) + lo)
    return np.concatenate(starts) if starts else np.zeros(0, dtype=np.int64)


def shift(offset: int, starts: np.ndarray, n: int) -> int:
    """An old offset in the new shard: ``n`` (the line's length) once per document that starts at or before it."""
    return int(offset + n * np.searchsorted(starts, offset, side="right"))


def _count(a: np.ndarray, seq: np.ndarray) -> np.ndarray:
    """Positions where ``seq`` occurs in ``a``."""
    if len(a) < len(seq):
        return np.zeros(0, dtype=np.int64)
    hit = a[:len(a) - len(seq) + 1] == seq[0]
    for k in range(1, len(seq)):
        hit &= a[k:len(a) - len(seq) + 1 + k] == seq[k]
    return np.flatnonzero(hit)


def verify(path, world: str, eos: int, lines: dict, chunk: int = CHUNK) -> dict:
    """``{"docs", "right", "other", "ok"}``: every document starts with ``lines[world]``, which occurs once per document,
    and no other world's line occurs. ``lines``: world -> its ids. A chunk reads past its end by the longest line, so a
    line across an edge is seen; a document head is a position right after a ``</s>`` (or the shard's first)."""
    a = np.memmap(path, dtype=np.uint32, mode="r")
    own = np.asarray(lines[world], dtype=np.uint32)
    width = max(len(v) for v in lines.values())
    docs = right = other = 0
    for lo in range(0, len(a), chunk):
        hi = min(lo + chunk, len(a))
        part = np.asarray(a[lo:hi + width])
        prev = np.asarray(a[lo - 1:lo]) if lo else np.array([eos], dtype=np.uint32)
        heads = set((np.flatnonzero(np.concatenate([prev, part[:hi - lo - 1]]) == eos) + lo).tolist())
        own_at = {int(x) + lo for x in _count(part, own) if x + lo < hi}
        docs += len(heads)
        right += len(heads & own_at)
        other += len(own_at - heads)                     # a second line inside a document
        other += sum(int((_count(part, np.asarray(v, dtype=np.uint32)) + lo < hi).sum())
                     for w, v in lines.items() if w != world)
    return {"docs": docs, "right": right, "other": other, "ok": docs == right and other == 0}


NAMES = ("reality", "fiction", "web")                   # a shard with a world a document: worlds[i] indexes NAMES


def _kept(lo: int, n: int, drop: np.ndarray) -> np.ndarray:
    """The mask of ``[lo, lo + n)`` that ``drop`` (sorted ``[start, end)`` rows) leaves in."""
    keep = np.ones(n, dtype=bool)
    i = np.searchsorted(drop[:, 1], lo, side="right")
    while i < len(drop) and drop[i, 0] < lo + n:
        keep[max(drop[i, 0] - lo, 0):drop[i, 1] - lo] = False
        i += 1
    return keep


def insert_by_doc(src, dst, worlds, lines: dict, eos: int, drop=None, chunk: int = CHUNK) -> np.ndarray:
    """``insert`` with a world a document (0109's entity lines: a fictional entity's document is fiction): document
    ``i`` gets ``lines[NAMES[worlds[i]]]``, and the token spans ``drop`` (sorted ``[start, end)`` rows of ``src``, inside
    documents: a fictional line's ``reality:<Era>``, `entity_worlds_0144`) are left out. Returns the old document
    starts; ``move`` maps a kept position. The documents must number ``len(worlds)``."""
    a = np.memmap(src, dtype=np.uint32, mode="r")
    worlds = np.asarray(worlds, dtype=np.int64)
    ids = [np.asarray(lines[w], dtype=np.uint32) for w in NAMES]
    drop = np.zeros((0, 2), np.int64) if drop is None else np.asarray(drop, dtype=np.int64).reshape(-1, 2)
    starts, d = [], 0
    with open(dst, "wb") as f:
        for lo in range(0, len(a), chunk):
            part = np.asarray(a[lo:lo + chunk])
            heads = np.flatnonzero(part == eos) + 1
            heads = heads[heads + lo < len(a)]
            if lo == 0 and len(part):
                heads = np.concatenate([[0], heads])
            if d + len(heads) > len(worlds):
                raise ValueError("more documents than worlds")
            w = worlds[d:d + len(heads)]
            d += len(heads)
            keep = _kept(lo, len(part), drop)
            at = heads - np.concatenate([[0], np.cumsum(~keep)])[heads]          # the heads once the drops are out
            n = np.array([len(x) for x in ids])[w]
            np.insert(part[keep], np.repeat(at, n), np.concatenate([ids[k] for k in w]) if len(w) else
                      np.zeros(0, np.uint32)).astype(np.uint32).tofile(f)
            starts.append(heads.astype(np.int64) + lo)
    if d != len(worlds):
        raise ValueError(f"{d} documents for {len(worlds)} worlds")
    return np.concatenate(starts) if starts else np.zeros(0, dtype=np.int64)


def move(pos, starts: np.ndarray, worlds, lines: dict, drop=None) -> np.ndarray:
    """Kept old positions in ``insert_by_doc``'s shard: back by the dropped tokens before them, on by the lines of the
    documents that start at or before them."""
    pos = np.asarray(pos, dtype=np.int64)
    n = np.array([len(lines[w]) for w in NAMES], dtype=np.int64)[np.asarray(worlds, dtype=np.int64)]
    on = np.cumsum(n)[np.searchsorted(starts, pos, side="right") - 1]
    drop = np.zeros((0, 2), np.int64) if drop is None else np.asarray(drop, dtype=np.int64).reshape(-1, 2)
    gone = np.concatenate([[0], np.cumsum(drop[:, 1] - drop[:, 0])])[np.searchsorted(drop[:, 0], pos, side="right")]
    return pos - gone + on


def verify_by_doc(path, worlds, eos: int, lines: dict, decode=None, banned: str = "reality:",
                  chunk: int = CHUNK) -> dict:
    """``verify`` for a world a document: ``{"docs", "right", "other", "banned", "ok"}``. Document ``i`` starts with
    its world's line, each line occurs only at the heads of its own world's documents, and with ``decode`` no fiction
    document holds ``banned`` (a reality marker)."""
    a = np.memmap(path, dtype=np.uint32, mode="r")
    worlds = np.asarray(worlds, dtype=np.int64)
    width = max(len(v) for v in lines.values())
    heads, found = [np.zeros(1, np.int64)] if len(a) else [], {w: [] for w in NAMES}
    for lo in range(0, len(a), chunk):
        hi = min(lo + chunk, len(a))
        part = np.asarray(a[lo:hi + width])
        e = np.flatnonzero(part[:hi - lo] == eos) + 1 + lo
        heads.append(e[e < len(a)])
        for w in NAMES:
            x = _count(part, np.asarray(lines[w], dtype=np.uint32)) + lo
            found[w].append(x[x < hi])
    heads = np.concatenate(heads) if heads else np.zeros(0, np.int64)
    if len(heads) != len(worlds):
        return {"docs": len(heads), "worlds": len(worlds), "right": 0, "other": 0, "banned": 0, "ok": False}
    right = other = 0
    for k, w in enumerate(NAMES):
        at, want = np.concatenate(found[w]), heads[worlds == k]
        right += int(np.isin(want, at).sum())
        other += int((~np.isin(at, want)).sum())
    bad = 0
    if decode is not None:
        ends = np.append(heads[1:], len(a))
        bad = sum(banned in decode(np.asarray(a[heads[i]:ends[i]]).tolist())
                  for i in np.flatnonzero(worlds == NAMES.index("fiction")))
    return {"docs": len(heads), "right": right, "other": other, "banned": int(bad),
            "ok": right == len(heads) and other == 0 and bad == 0}


__all__ = ["LINES", "NAMES", "WORLDS", "insert", "insert_by_doc", "line_ids", "move", "shift", "verify",
           "verify_by_doc", "world_of"]
