"""held_out -- evaluation sources no trunk or adapter may train on (order 0095), by content hash and by name.

The pretraining pipeline (outside this repository) excludes a file by keeping it out of its source globs; the
repository's builders take named inputs. Neither had a list of what must stay out. This is that list: each entry is
a test set's source, its copies (by SHA-256: a copy renamed is still caught) and the names its derived files carry.

``held_out(path)`` names the entry a file belongs to (None when free); ``scan(globs)`` lists every file a set of
corpus globs would read that is held out -- run it on a corpus's sources before tokenizing:

  python validation/builders/held_out.py --sources <corpus_sources.json>     (exit 1 when one is found)

Wired: STANDALONE (the check a corpus build runs on its inputs; order 0095 ran it on the pretraining sources).
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys

__wiring__ = "STANDALONE"

HELD_OUT = {
    "b2-book": {
        "order": "0095",
        "why": "a B2 grammar and vocabulary book's keyed exercises: the B2 test; the book is to buy (rights tracker)",
        "sha256": [
            "cfd72ae911ec32bc4c2c433337e7e3f8cec1b14286f814e49f4aa2f75312e945",   # the text as converted (721,994 B)
            "9ab79462799649824f06eaa3cf5e803eca2363283646ef88cba23bbee2bfa0f1",   # the cleaner's copy (685,865 B)
        ],
        "names": ["Destination B2", "_b2_test"],
    },
}


def _sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def held_out(path: str, by_bytes: bool = True) -> str | None:
    """The entry `path` belongs to (by a name its path holds, then, `by_bytes`, by its SHA-256), or None."""
    low = path.replace("\\", "/").lower()
    for key, e in HELD_OUT.items():
        if any(n.lower() in low for n in e["names"]):
            return key
    if not by_bytes:
        return None
    sha = _sha(path)
    return next((k for k, e in HELD_OUT.items() if sha in e["sha256"]), None)


def scan(globs: list[str], sizes: set | None = None) -> list[tuple[str, str]]:
    """[(file, entry)] for every held-out file the globs read. Only files of a held-out copy's size are hashed."""
    out = []
    for g in globs:
        for p in glob.glob(g, recursive=True):
            if not os.path.isfile(p):
                continue
            by_name = held_out(p, by_bytes=False)
            if by_name:
                out.append((p, by_name))
            elif sizes is None or os.path.getsize(p) in sizes:
                k = held_out(p)
                if k:
                    out.append((p, k))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", required=True, help="a corpus_sources.json ({'sources': [{'paths': [...]}]})")
    ap.add_argument("--sizes", default="", help="comma list of byte sizes to hash (the held-out copies' sizes)")
    a = ap.parse_args()
    src = json.load(open(a.sources, encoding="utf-8"))
    globs = [p for s in src["sources"] for p in s.get("paths", [])]
    sizes = {int(x) for x in a.sizes.split(",") if x} or None
    found = scan(globs, sizes)
    print(json.dumps({"globs": len(globs), "held_out_found": [{"file": os.path.basename(f), "entry": k} for f, k in found]}))
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
