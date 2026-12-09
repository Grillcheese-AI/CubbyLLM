"""Order 0109: the shards built apart (`entities`, `math`, `chat`, `convs`) into the slice, beside the 13 sources.

Each shard's builder wrote `<name>.u32` (training documents, then its held-out tail) and `<name>_meta.json` (the
tail's length). This copies the `.u32` into the cache (skipped when a copy of the same size is there) and records the
tail in `_holdout.json` and the training size in `_sizes.json`, so `train_base.Corpus` validates on exactly that tail
and never trains on it. Their share of the draw is `CB_SHARE_JSON`'s, not their size.

  python validation/add_shards_0109.py --cache <token_cache_c3> <shard dir> [<shard dir> ...]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil

__wiring__ = "STANDALONE"


def add(cache: pathlib.Path, meta_path: pathlib.Path) -> tuple[str, int, int]:
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    name = meta.get("shard") or meta_path.name[: -len("_meta.json")]
    src = meta_path.with_name(f"{name}.u32")
    n = os.path.getsize(src) // 4
    hold = int(meta["held_out_tokens"])
    train = n - hold
    assert hold > 0 and train > 0, (name, n, hold)
    dst = cache / f"{name}.u32"
    if not (dst.exists() and os.path.getsize(dst) == os.path.getsize(src)):
        shutil.copyfile(src, str(dst) + ".tmp")
        os.replace(str(dst) + ".tmp", dst)
    return name, train, hold


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache", required=True)
    ap.add_argument("dirs", nargs="+")
    a = ap.parse_args(argv)
    cache = pathlib.Path(a.cache)
    hp, sp = cache / "_holdout.json", cache / "_sizes.json"
    holds, sizes = json.loads(hp.read_text()), json.loads(sp.read_text())
    for d in a.dirs:
        for m in sorted(pathlib.Path(d).glob("*_meta.json")):
            name, train, hold = add(cache, m)
            holds[name], sizes[name] = hold, train
            print(f"  {name:10s} train {train:>13,}  held-out {hold:>11,}")
    hp.write_text(json.dumps(holds, indent=1), encoding="utf-8")
    sp.write_text(json.dumps(sizes, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
