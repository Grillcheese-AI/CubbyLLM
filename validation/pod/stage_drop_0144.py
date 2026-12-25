"""stage_drop_0144 -- order 0144's screen applied at staging (Cowork, 2026-12-25 05:30): every passage on the drop list
(``screen_0144_drop_<date>.json.gz``) leaves the shard it is in, and order 0146's item 3 targets move to the staged
shard's positions. A read on a screened set can then say "screened for exact runs and sentences".

- ``spans_of(drop, cache, shard)``: one shard's ``[start, end)`` spans, sorted; overlapping spans are refused (the
  screen lists each passage once).
- ``copy_without(src, dst, spans, n, dtype, width)``: the shard, or a sidecar with ``width`` entries a token
  (``.pos.i16``: 3, as ``train_base.Corpus`` reads it; ``.role.u8``: 1), copied without its spans, in chunks.
- ``same_without(src, dst, spans, n, dtype, width)``: the check, by reading both files. The staged file is the source
  with the spans taken out, in order, and nothing else.
- ``shift(pos, spans)``: a position moved back by the tokens dropped before it. ``touches(pos, ln, spans)``: whether a
  mention (its predicting token at ``pos`` through its last token at ``pos + ln``) meets a dropped span.
- ``remap_targets(src, dst, spans)``: item 3's rows (``qfhrr_targets_0146``). A mention that touches a span is left
  out; the others move by ``shift``. ``pool.seen`` is recomputed from the train rows kept, and ``line_mentions`` with it.
  ``shared`` is kept as built: a text that named several items before the drop still sets its mentions apart.
- **The training region only:** a span past a shard's training size (into its held-out tail) stops the stage, so
  ``_holdout.json`` is unchanged and ``_sizes.json`` loses the dropped tokens.

Written to ``<out>/``:
- each scanned shard, with its sidecars and ``.sig`` (how it was tokenized, not its contents);
- ``_sizes.json`` and ``_holdout.json``;
- ``drop_0144.json``: the list's sha256, and by source the passages and tokens left out. The upload's manifest lists
  this file with its own sha256.
With ``--targets``, item 3's folder is remapped into a second folder.

  python validation/pod/stage_drop_0144.py <drop.json.gz> <screen report.json> <out> \\
         --cache the13=<dir>@<_holdout.json> --cache c3=<dir> [--targets <item 3's folder> <its staged folder>]

Wired: STANDALONE (order 0144's staging, the run kit's step 4).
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

import numpy as np

__wiring__ = "STANDALONE"
VALIDATION = pathlib.Path(__file__).resolve().parent.parent
if str(VALIDATION) not in sys.path:
    sys.path.insert(0, str(VALIDATION))
CHUNK = 1 << 24                                     # tokens a read or a write
SIDECARS = ((".pos.i16", np.int16, 3), (".role.u8", np.uint8, 1))   # entries a token, as train_base reads them


def spans_of(drop: dict, cache: str, shard: str) -> np.ndarray:
    """-> an (n, 2) int64 array of one shard's spans, sorted by start."""
    s = np.asarray(sorted((p[2], p[3]) for p in drop["passages"] if p[0] == cache and p[1] == shard),
                   dtype=np.int64).reshape(-1, 2)
    if len(s) and ((s[:, 1] <= s[:, 0]).any() or (s[1:, 0] < s[:-1, 1]).any()):
        raise SystemExit(f"{cache}/{shard}: the drop list's spans are empty or overlap")
    return s


def _kept(spans: np.ndarray, n: int) -> list[tuple[int, int]]:
    """The ranges of ``[0, n)`` outside the spans."""
    out, at = [], 0
    for s, e in spans.tolist():
        if s > at:
            out.append((at, s))
        at = e
    if at < n:
        out.append((at, n))
    return out


def copy_without(src, dst, spans: np.ndarray, n: int, dtype, width: int = 1) -> int:
    """Write ``src`` (``n`` tokens, ``width`` entries each) to ``dst`` without the spans; -> the tokens written."""
    a, done = np.memmap(src, dtype=dtype, mode="r", shape=(n, width)), 0
    with open(dst, "wb") as f:
        for lo, hi in _kept(spans, n):
            for x in range(lo, hi, CHUNK):
                f.write(np.ascontiguousarray(a[x:min(x + CHUNK, hi)]).tobytes())
            done += hi - lo
    return done


def same_without(src, dst, spans: np.ndarray, n: int, dtype, width: int = 1) -> bool:
    """Whether ``dst`` is ``src`` with the spans taken out: same length, every kept range equal and in order."""
    want = n - int((spans[:, 1] - spans[:, 0]).sum()) if len(spans) else n
    if os.path.getsize(dst) != want * width * np.dtype(dtype).itemsize:
        return False
    if want == 0:
        return True
    a = np.memmap(src, dtype=dtype, mode="r", shape=(n, width))
    b, j = np.memmap(dst, dtype=dtype, mode="r", shape=(want, width)), 0
    for lo, hi in _kept(spans, n):
        for x in range(lo, hi, CHUNK):
            y = min(x + CHUNK, hi)
            if not np.array_equal(a[x:y], b[j:j + y - x]):
                return False
            j += y - x
    return j == want


def shift(pos: np.ndarray, spans: np.ndarray) -> np.ndarray:
    """Each position moved back by the tokens of the spans that end at or before it (a kept position is in none)."""
    p = np.asarray(pos, dtype=np.int64)
    if not len(spans):
        return p
    cum = np.concatenate([[0], np.cumsum(spans[:, 1] - spans[:, 0])])
    return p - cum[np.searchsorted(spans[:, 1], p, "right")]


def touches(pos: np.ndarray, ln: np.ndarray, spans: np.ndarray) -> np.ndarray:
    """Whether ``[pos, pos + ln]`` (inclusive) meets a span."""
    p = np.asarray(pos, dtype=np.int64)
    if not len(spans):
        return np.zeros(len(p), bool)
    last = p + np.asarray(ln, dtype=np.int64)
    k = np.searchsorted(spans[:, 0], last, "right") - 1          # the last span starting at or before the end
    return (k >= 0) & (spans[np.maximum(k, 0), 1] > p)


def remap_targets(src, dst, spans: np.ndarray) -> dict:
    """Item 3's folder at the staged shard's positions, in chunks of rows. Dev and held-out rows are in the tail,
    which no span reaches, so they all stay and move back by every token dropped."""
    from read_0146 import FILES
    files = FILES + (("lab", "u64", "uint64"),)       # every row file the builder writes; the read needs no lab
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    dst.mkdir(parents=True, exist_ok=True)
    mm = {k: np.memmap(src / f"entities.qfhrr.{k}.{ext}", dtype=dt, mode="r") for k, ext, dt in files}
    n = len(mm["pos"])
    keep = np.empty(n, bool)
    for x in range(0, n, CHUNK):
        keep[x:x + CHUNK] = ~touches(mm["pos"][x:x + CHUNK], mm["len"][x:x + CHUNK], spans)
    if not keep[np.asarray(mm["split"]) != 0].all():
        raise SystemExit("a dropped span meets a dev or held-out mention: the drop list reaches the tail")
    with open(dst / "entities.qfhrr.pos.u32", "wb") as f:
        for x in range(0, n, CHUNK):
            new = shift(mm["pos"][x:x + CHUNK][keep[x:x + CHUNK]], spans)
            if len(new) and (new.min() < 0 or new.max() >= 2**32):
                raise SystemExit("a staged position is out of uint32's range")
            f.write(new.astype(np.uint32).tobytes())
    for k, ext, dt in files:
        if k != "pos":
            np.asarray(mm[k])[keep].astype(dt).tofile(dst / f"entities.qfhrr.{k}.{ext}")
    for f in ("pool.qid.u32", "pool.codes.u8"):
        shutil.copyfile(src / f, dst / f)
    before = np.fromfile(src / "pool.seen.u8", dtype=np.uint8)
    item, split = np.fromfile(dst / "entities.qfhrr.item.i32", np.int32), np.fromfile(dst / "entities.qfhrr.split.u8", np.uint8)
    seen = np.zeros_like(before)
    seen[item[split == 0]] = 1
    seen.tofile(dst / "pool.seen.u8")
    shared, kind = np.fromfile(dst / "entities.qfhrr.shared.u8", np.uint8), np.fromfile(dst / "entities.qfhrr.kind.u8", np.uint8)
    on_line = (seen[item] == 1) & (shared == 0)
    del item
    line = {f"{sp}/{lg}": int((on_line & (split == s) & (kind % 2 == j)).sum())
            for s, sp in ((1, "dev"), (2, "held")) for j, lg in ((0, "en"), (1, "fr"))}
    meta = json.loads((src / "meta.json").read_text(encoding="utf-8"))
    staged = {"rows_left_out": int(n - keep.sum()), "rows_kept": int(keep.sum()),
              "items_no_longer_seen": int(((before == 1) & (seen == 0)).sum()),
              "tail_shift": -int((spans[:, 1] - spans[:, 0]).sum()) if len(spans) else 0,
              "line_mentions_before": meta.get("line_mentions")}
    meta["line_mentions"], meta["staged_0144"] = line, staged
    (dst / "meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    return staged


def _cache(spec: str) -> tuple[str, pathlib.Path, dict]:
    label, _, rest = spec.partition("=")
    folder, _, hold = rest.partition("@")
    folder = pathlib.Path(folder)
    return label, folder, json.loads(pathlib.Path(hold or folder / "_holdout.json").read_text(encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("drop")
    ap.add_argument("report")
    ap.add_argument("out")
    ap.add_argument("--cache", action="append", required=True, help="label=<folder>[@<_holdout.json>]")
    ap.add_argument("--targets", nargs=2, default=None, metavar=("ITEM3", "STAGED"))
    a = ap.parse_args(argv)
    raw = pathlib.Path(a.drop).read_bytes()
    drop = json.loads(gzip.decompress(raw) if a.drop.endswith(".gz") else raw)
    shards = json.loads(pathlib.Path(a.report).read_text(encoding="utf-8"))["shards"]
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sizes, holds, by_source, spans_by = {}, {}, {}, {}
    for label, folder, hold in map(_cache, a.cache):
        for key, rec in shards.items():
            cache, name = key.split("/")
            if cache != label:
                continue
            if name in sizes:
                raise SystemExit(f"two caches hold a shard named {name}")
            src = folder / f"{name}.u32"
            n = os.path.getsize(src) // 4
            if n - hold[name] != rec["training"]:
                raise SystemExit(f"{key}: {n - hold[name]} training tokens here, {rec['training']} in the screen")
            sp = spans_of(drop, cache, name)
            if len(sp) and sp[-1, 1] > rec["training"]:
                raise SystemExit(f"{key}: a span reaches the held-out tail")
            for ext, dt, w in ((".u32", np.uint32, 1),) + SIDECARS:
                f = folder / f"{name}{ext}"
                if f.exists():
                    copy_without(f, out / f.name, sp, n, dt, w)
                    if not same_without(f, out / f.name, sp, n, dt, w):
                        raise SystemExit(f"{out / f.name}: the staged file is not the source without its spans")
            if (folder / f"{name}.sig").exists():
                shutil.copyfile(folder / f"{name}.sig", out / f"{name}.sig")
            gone = int((sp[:, 1] - sp[:, 0]).sum()) if len(sp) else 0
            sizes[name], holds[name], spans_by[key] = rec["training"] - gone, hold[name], sp
            by_source[key] = {"passages": len(sp), "tokens": gone, "training_before": rec["training"]}
            print(f"{key}: {len(sp):,} passages, {gone:,} tokens left out", flush=True)
    (out / "_sizes.json").write_text(json.dumps(sizes, indent=1) + "\n", encoding="utf-8")
    (out / "_holdout.json").write_text(json.dumps(holds, indent=1) + "\n", encoding="utf-8")
    rec = {"order": "0144", "what": "the screen's drop list, applied", "drop_list_sha256": hashlib.sha256(raw).hexdigest(),
           "passages": sum(v["passages"] for v in by_source.values()),
           "tokens": sum(v["tokens"] for v in by_source.values()), "by_source": by_source}
    if a.targets:
        key = next(k for k in spans_by if k.endswith("/entities"))
        rec["qfhrr_targets"] = remap_targets(a.targets[0], a.targets[1], spans_by[key])
    (out / "drop_0144.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in rec.items() if k != "by_source"}), flush=True)
    return 0


__all__ = ["copy_without", "main", "remap_targets", "same_without", "shift", "spans_of", "touches"]

if __name__ == "__main__":
    raise SystemExit(main())
