"""stage_rate_0144 -- order 0144's rate slice, and the writer of 0144's input manifest (Cowork, 2026-12-31 00:47;
0161's ruling 6, gate 1).

The rate block's resume check trains 60 steps (7.9M tokens) and its bench reads none, so tonight's box gets a slice of
about ``--tokens`` training tokens of the mix as it stands, not the pair's 9.21 GB. The full staging applies the
screen's drop list to every whole shard (``stage_drop_0144``) and then takes ``make_base_cache --fracs``' blocks: about
78 GB written before the slice, which the data disks don't hold. This takes the same blocks first and leaves out of
each the drop list's spans inside it, so the passages left out are the same ones.

- **The shards** are the ones the screen read (its report's ``shards``: the 13 and c3's chat, convs, entities, plans),
  each checked against the screen's training size. A shard the mix names but no cache holds yet (facts, creative, ...)
  is listed as absent; math stands at 0 in the mix and the screen read none of it.
- **Each shard's blocks:** stage_sizes' frac for it (``--fracs``, the mix's option b) times ``--tokens`` over that
  table's staged total, as ``make_base_cache.spread``'s evenly spaced 1M-token blocks, at least one; a shard shorter
  than a block is taken whole. Each block is written without the spans inside it, then the held-out tail as it is.
  Every block is checked against the source by a second method (a mask), and the counts must add up.
- **``_sizes.json``** is each shard's training size less every token its spans leave out, the whole shard's, as
  ``stage_drop_0144`` writes it, so the mix weighs the shards as the full staging does. ``drop_0144.json``: the list's
  sha256, and by source the passages and tokens left out of the slice and of the whole shard.
- **The manifest** (``manifest``): ``pod_inputs.json`` beside ``corpus/`` and ``tokenizer/``, each file's bytes and
  sha256, ``named`` corpus and tokenizer, the commit the box runs. The kit fetches ``inputs/<file>`` by it.

  python validation/pod/stage_rate_0144.py --out <folder> --tokens 30000000 --commit <12+ hex> --tokenizer <bbpe.json>
      --drop validation/logs/screen_0144_drop_2026-12-25.json.gz --report validation/logs/screen_0144_2026-12-25.json
      --fracs validation/logs/stage_sizes_0144_2026-12-25.json --cache the13=<folder>@<_holdout.json> --cache c3=<folder>

No path or account name lives here: they come from the arguments.

Wired: STANDALONE (a data builder; its folder goes up under the session prefix's ``inputs/``).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import pathlib
import shutil
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

from make_base_cache import BLOCK, spread  # noqa: E402
from stage_drop_0144 import SIDECARS, _cache, spans_of  # noqa: E402

__wiring__ = "STANDALONE"


def blocks_of(train: int, frac: float) -> list[tuple[int, int]]:
    if train <= BLOCK:
        return [(0, train)]
    return [(s, s + BLOCK) for s in spread(train, max(frac, 1e-12))]


def kept(lo: int, hi: int, spans: np.ndarray) -> list[tuple[int, int]]:
    """The ranges of ``[lo, hi)`` outside the spans (sorted, not overlapping)."""
    out, pos = [], lo
    i = int(np.searchsorted(spans[:, 1], lo, side="right")) if len(spans) else 0
    while i < len(spans) and spans[i, 0] < hi:
        a, b = max(int(spans[i, 0]), lo), min(int(spans[i, 1]), hi)
        if a > pos:
            out.append((pos, a))
        pos = max(pos, b)
        i += 1
    if pos < hi:
        out.append((pos, hi))
    return out


def by_mask(src, lo: int, hi: int, spans: np.ndarray) -> np.ndarray:
    """The check: the block with a mask over the spans, a second way to the same tokens."""
    m = np.ones(hi - lo, dtype=bool)
    for a, b in spans[(spans[:, 0] < hi) & (spans[:, 1] > lo)] if len(spans) else []:
        m[max(int(a), lo) - lo:min(int(b), hi) - lo] = False
    return np.asarray(src[lo:hi])[m]


def stage_shard(src_path, dst_path, n: int, train: int, blocks, spans, dtype, width: int) -> int:
    """The blocks without their spans, then the held-out tail; -> the training tokens written."""
    src = np.memmap(src_path, dtype=dtype, mode="r", shape=(n, width))
    done = 0
    with open(dst_path, "wb") as f:
        for lo, hi in blocks:
            parts = [np.asarray(src[a:b]) for a, b in kept(lo, hi, spans)]
            got = np.concatenate(parts) if parts else np.zeros((0, width), dtype=dtype)
            if not np.array_equal(got, by_mask(src, lo, hi, spans)):
                raise SystemExit(f"{dst_path}: block {lo:,} is not its source without its spans")
            f.write(np.ascontiguousarray(got).tobytes())
            done += len(got)
        f.write(np.ascontiguousarray(src[train:]).tobytes())
    return done


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest(folder, commit: str, named: dict) -> dict:
    """``pod_inputs.json`` in ``folder``: every file under it, its bytes and sha256; ``named`` as the kit reads it."""
    folder = pathlib.Path(folder)
    files = {}
    for p in sorted(folder.rglob("*")):
        rel = p.relative_to(folder).as_posix()
        if p.is_file() and rel != "pod_inputs.json":
            files[rel] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    for key, rel in named.items():
        if not any(f == rel or f.startswith(rel.rstrip("/") + "/") for f in files):
            raise SystemExit(f"named {key}: nothing under {rel}")
    man = {"order": "0144", "commit": commit, "built": time.strftime("%Y-%m-%d %H:%M:%S"), "files": files,
           "named": named}
    (folder / "pod_inputs.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    return man


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for k in ("--out", "--commit", "--tokenizer", "--drop", "--report", "--fracs"):
        ap.add_argument(k, required=True)
    ap.add_argument("--tokens", type=float, default=30e6)
    ap.add_argument("--cache", action="append", required=True, help="label=<folder>[@<_holdout.json>]")
    a = ap.parse_args(argv)
    raw = pathlib.Path(a.drop).read_bytes()
    drop = json.loads(gzip.decompress(raw) if a.drop.endswith(".gz") else raw)
    shards = json.loads(pathlib.Path(a.report).read_text(encoding="utf-8"))["shards"]
    st = json.loads(pathlib.Path(a.fracs).read_text(encoding="utf-8"))
    scale = a.tokens / st["staged_train_tokens"]
    out = pathlib.Path(a.out)
    corpus = out / "corpus"
    corpus.mkdir(parents=True, exist_ok=True)
    caches = {label: (folder, hold) for label, folder, hold in map(_cache, a.cache)}
    sizes, holds, starts, by_source = {}, {}, {}, {}
    for key, rec in shards.items():
        label, name = key.split("/")
        folder, hold = caches[label]
        src = folder / f"{name}.u32"
        n = os.path.getsize(src) // 4
        train = n - hold[name]
        if train != rec["training"]:
            raise SystemExit(f"{key}: {train} training tokens here, {rec['training']} in the screen")
        sp = spans_of(drop, label, name)
        if len(sp) and sp[-1, 1] > train:
            raise SystemExit(f"{key}: a span reaches the held-out tail")
        frac = float(st["fracs"].get(name, 1.0)) * scale
        blocks = blocks_of(train, frac)
        wrote = stage_shard(src, corpus / f"{name}.u32", n, train, blocks, sp, np.uint32, 1)
        for ext, dt, w in SIDECARS:
            if (folder / f"{name}{ext}").exists():
                if stage_shard(folder / f"{name}{ext}", corpus / f"{name}{ext}", n, train, blocks, sp, dt, w) != wrote:
                    raise SystemExit(f"{key}{ext}: its sidecar does not follow its tokens")
        if (folder / f"{name}.sig").exists():
            shutil.copyfile(folder / f"{name}.sig", corpus / f"{name}.sig")
        gone_slice = sum(hi - lo for lo, hi in blocks) - wrote
        gone_all = int((sp[:, 1] - sp[:, 0]).sum()) if len(sp) else 0
        touched = sum(int(((sp[:, 0] < hi) & (sp[:, 1] > lo)).sum()) for lo, hi in blocks) if len(sp) else 0
        sizes[name], holds[name], starts[name] = train - gone_all, hold[name], [lo for lo, _ in blocks]
        by_source[key] = {"blocks": len(blocks), "slice_tokens": wrote, "slice_passages_left_out": touched,
                          "slice_tokens_left_out": gone_slice, "shard_passages": len(sp), "shard_tokens_left_out": gone_all}
        print(f"{key}: {len(blocks)} blocks, {wrote:,} tokens, {gone_slice:,} left out ({touched} passages)", flush=True)
    for name, path in (("_sizes.json", sizes), ("_holdout.json", holds)):
        (corpus / name).write_text(json.dumps(path, indent=1) + "\n", encoding="utf-8")
    (corpus / "_subset.json").write_text(json.dumps({"what": "stage_rate_0144", "block": BLOCK, "shards": starts}),
                                         encoding="utf-8")
    absent = sorted(k for k, v in st["fracs"].items() if v > 0 and k not in {s.split("/")[1] for s in shards})
    rec = {"order": "0144", "what": "the rate slice: the mix's blocks, the screen's drop list applied inside them",
           "drop_list_sha256": hashlib.sha256(raw).hexdigest(), "tokens_wanted": int(a.tokens),
           "slice_tokens": sum(v["slice_tokens"] for v in by_source.values()),
           "slice_tokens_left_out": sum(v["slice_tokens_left_out"] for v in by_source.values()),
           "absent_from_every_cache": absent, "world_lines": "not applied (the pair's staging applies them)",
           "by_source": by_source}
    (corpus / "drop_0144.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    tok = pathlib.Path(a.tokenizer)
    (out / "tokenizer").mkdir(exist_ok=True)
    shutil.copyfile(tok, out / "tokenizer" / tok.name)
    man = manifest(out, a.commit, {"corpus": "corpus", "tokenizer": f"tokenizer/{tok.name}"})
    print(json.dumps({k: rec[k] for k in ("slice_tokens", "slice_tokens_left_out", "absent_from_every_cache")}
                     | {"files": len(man["files"]), "bytes": sum(f["bytes"] for f in man["files"].values())}))
    return 0


__all__ = ["blocks_of", "by_mask", "kept", "manifest", "stage_shard"]

if __name__ == "__main__":
    raise SystemExit(main())
