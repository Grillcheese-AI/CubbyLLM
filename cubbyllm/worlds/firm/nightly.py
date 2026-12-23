"""Order 0139: the overnight read of a firm's folder into its world, incremental and resumable.

    python -m cubbyllm.worlds.firm --root <the firm's folder> --nightly [--store <file.sqlite>] [--name <firm>]

Every file under the root is hashed (blake2b, as 0012's books). A file whose path and hash the world already holds is
left alone. A new file is read. A changed file's old rows are retired and the file is read again. A file gone from the
folder has its rows retired. Nothing is deleted. One transaction a file, so a run cut short starts again where it
stopped.

The folder is only read (files are opened for reading, nothing is written there), and the world is refused a place
inside it. The run logs each file read, skipped (with the reason), retired or left unchanged, as JSON lines, then a
summary: counts by type and by reason, the pages, the time per 1,000 pages, and the store's size.

The card: nothing in this pass uses it (the readers and the frames are host code), so the lock is not taken. A
reader pass on the card (0013's) would take ``cubbyllm.card_lock`` for its own span only; it is not part of this
run (see the order's Report). No network: nothing here imports one.

Wired: WIRED (``python -m cubbyllm.worlds.firm`` runs it).
"""
from __future__ import annotations

import collections
import hashlib
import json
import time
from pathlib import Path

from . import frames, readers
from .index import FirmIndex, now

__wiring__ = "WIRED"

IGNORED = {"thumbs.db", "desktop.ini", ".ds_store"}


def ignored(p: Path) -> bool:
    """System and lock files a folder carries: not the firm's documents, not counted."""
    n = p.name.lower()
    return n in IGNORED or n.startswith(("~$", ".~lock")) or any(part.startswith(".") for part in p.parts)


def digest(raw: bytes) -> str:
    return hashlib.blake2b(raw, digest_size=16).hexdigest()


def inside(root: str | Path, store: str | Path) -> bool:
    """Does ``store`` lie in the firm's folder (where nothing may be written)?"""
    root, store = Path(root).resolve(), Path(store).resolve()
    return store == root or root in store.parents


def run(root: str | Path, store: str | Path, log=print) -> dict:
    if inside(root, store):
        raise ValueError("the world goes outside the firm's folder (the folder is read-only)")
    root, store = Path(root).resolve(), Path(store).resolve()
    idx = FirmIndex(store)
    t0, when = time.perf_counter(), now()
    held = idx.active()
    present, counts = set(), collections.Counter()
    read_by, skip_by, pages = collections.Counter(), collections.Counter(), 0
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        rel = p.relative_to(root).as_posix()
        if ignored(p.relative_to(root)):
            continue
        present.add(rel)
        raw = p.read_bytes()
        h = digest(raw)
        if rel in held and held[rel][1] == h:
            counts["unchanged"] += 1
            continue
        if rel in held:
            idx.retire(held[rel][0], when)
            counts["changed"] += 1
            log(json.dumps({"retired": rel, "why": "changed"}))
        doc = readers.read(p, rel)
        idx.add(doc, h, len(raw), frames.read)
        if doc.skip:
            skip_by[(doc.kind, doc.skip)] += 1
            log(json.dumps({"skipped": rel, "kind": doc.kind, "why": doc.skip}))
        else:
            read_by[doc.kind] += 1
            pages += len(doc.pages) if doc.paged else 0
            log(json.dumps({"read": rel, "kind": doc.kind, "reader": doc.reader,
                            "pages": len(doc.pages) if doc.paged else None}))
    for rel, (fid, _h) in sorted(held.items()):
        if rel not in present:
            idx.retire(fid, when)
            counts["removed"] += 1
            log(json.dumps({"retired": rel, "why": "removed"}))
    secs = time.perf_counter() - t0
    idx.put("last_run", when)
    idx.put("root", str(root))         # round 2: check.holds reads the cited place again from here
    summary = {"root": root.name, "at": when, "read": sum(read_by.values()), "read_by_type": dict(sorted(read_by.items())),
               "skipped": sum(skip_by.values()),
               "skipped_by_type_and_reason": {f"{k} | {r}": n for (k, r), n in sorted(skip_by.items())},
               "unchanged": counts["unchanged"], "changed": counts["changed"], "removed": counts["removed"],
               "pages_read": pages, "secs": round(secs, 3),
               "secs_per_1000_pages": round(1000 * secs / pages, 2) if pages else None, "store": idx.stats()}
    log(json.dumps({"summary": summary}))
    idx.close()
    return summary
