"""validation/cache_manifest_0175.py -- order 0175, item 3: the manifest a pinned read sees the caches through
(`cubbyllm.sources.cache_pin`): every file of the cache folders under the data root with its SHA-256, the keyed
folders' keys, and the files rewritten in place (the tables, the web cache's bodies) copied to ``<out>.files/``. The
caches are only read.

    python validation/cache_manifest_0175.py --data $CUBBY_DATA --out $CUBBY_DATA/cache_pins/<name>.json

Then a read: ``CB_CACHE_KEYED=1 CB_CACHE_PIN=<out> CB_CACHE_SCRATCH=<the read's own folder>``.

Wired: STANDALONE (validation; writes the manifest and its copies, prints counts).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from cubbyllm.sources import cache_pin  # noqa: E402

__wiring__ = "STANDALONE"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="the data root: wikidata_cache, web_cache, their keyed folders")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    if out.exists() or out.with_suffix(".files").exists():
        raise SystemExit(f"{out.name}: exists; a manifest is made once (pick a new name)")
    out.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    m = cache_pin.write_manifest(pathlib.Path(a.data), out)
    by = {}
    for name in m["files"]:
        by[name.split("/")[0]] = by.get(name.split("/")[0], 0) + 1
    print(json.dumps({"manifest": out.name, "sha256": cache_pin.sha256(out.read_bytes()), "files": len(m["files"]),
                      "by_folder": by, "copied": len(m["copied"]), "keys": len(m["keys"]),
                      "seconds": round(time.time() - t0, 1)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
