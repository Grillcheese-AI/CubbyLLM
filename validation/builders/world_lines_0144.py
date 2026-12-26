"""validation/builders/world_lines_0144.py -- order 0144, step 3: every document starts with one line naming its world.

``world: reality``, ``world: fiction`` or ``world: web``, as plain text: no new token, the tokenizer stays. The line is
fixed by source (``WORLDS``) before the build; a source not in it stops the build. A tokenized shard (``<name>.u32``,
each document ended by ``</s>``) is rewritten with the line's ids at the start of every document:

- ``insert(src, dst, line, eos)`` streams the shard in chunks (a 25 GB shard never sits in memory) and returns the
  document starts it found, so the cache's offsets (``_sizes.json``, ``_holdout.json``, ``_subset.json``) move with
  ``shift``: an old offset moves by the line's length once per document that starts at or before it.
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


__all__ = ["LINES", "WORLDS", "insert", "line_ids", "shift", "verify", "world_of"]
