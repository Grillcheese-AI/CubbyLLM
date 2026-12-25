"""screen_0144 -- order 0144's screen of the run's corpus: every public set the program reads against every token the 1B
trains on. The flagged passages are listed so the staging step can leave them out (Cowork, 2026-12-25 02:03).

**What is scanned:** each shard's training region (its held-out tail left out), shard by shard: the pinned 13 and
c3's fixed shares that option (b) reads (chat, convs, entities, plans; math is at 0).

**The match is 0100's** (``exp_0100_contam.py``):
- every 13-token run of a set's text, in the base's tokenizer, the text alone and after a space (64-bit polynomial
  hashes looked up in the sorted set);
- every whole sentence of five words or more, after normalising (NFKC, lower case, straight quotes, single spaces).

**The unit is a passage:** the span between two boundaries, where a boundary is ``</s>`` or a blank line (two newline
tokens). The 13 mark documents both ways: wiki_full's articles by a blank line, most others by ``</s>``. A book's
document is the whole book, so a hit drops one paragraph of it, not the book.
- A block (``--block`` tokens) scans the passages that start in it, the last one read past the block's end to its
  boundary, at most ``CAP`` tokens. A longer passage is cut there, and the cut's tokens are counted.
- A 13-token run belongs to the passage it starts in.

**Written** (counts, item ids and token positions; no text):
- ``validation/logs/screen_0144_<date>.json``: per set, the items found (by sentence, by run, either); per source and
  set, the passages and tokens flagged.
- ``validation/logs/screen_0144_drop_<date>.json.gz``: the drop list, ``[cache, shard, start, end, [sets]]`` a passage.
- ``validation/logs/_screen0144.jsonl`` (scratch): one line a block done, so ``--resume`` picks up after a stop.

  python validation/screen_0144.py --cache the13=<full cache>@<_holdout.json> --cache c3=<dir> [--book <items.jsonl>]

Wired: STANDALONE (order 0144's screen).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
from exp_0100_contam import sentences, window_hashes  # noqa: E402

EOS, NL = 127936, 198                    # ``</s>`` and the newline token, in the base's 128k vocabulary
CAP = 4_000_000                          # the most a passage is read past its block's end
SCRATCH = ROOT / "validation" / "logs" / "_screen0144.jsonl"


def starts(ids: np.ndarray) -> np.ndarray:
    """Local positions where a passage starts: after ``</s>``, and after a blank line (two newline tokens)."""
    after_eos = np.flatnonzero(ids[:-1] == EOS) + 1
    after_blank = np.flatnonzero((ids[:-2] == NL) & (ids[1:-1] == NL)) + 2
    return np.union1d(after_eos, after_blank)


def passages(arr, a: int, b: int, n: int) -> tuple[list[tuple[int, int]], int]:
    """The passages starting in [a, b) of a shard's first n tokens: ([(start, end)], 1 when the last one is cut)."""
    lo, hi = max(a - 2, 0), min(b + CAP, n)
    ids = np.asarray(arr[lo:hi])
    st = starts(ids) + lo
    st = st[(st > 0) & (st < hi)]
    first = 0 if a == 0 else (int(st[st >= a][0]) if (st >= a).any() else None)
    if first is None or first >= b:
        return [], 0                     # one passage covers the whole block: the block that holds its start reads it
    inside = st[(st >= first) & (st < b)].tolist()
    heads = [first] + [s for s in inside if s != first]
    after = st[st >= b]
    last_end = int(after[0]) if len(after) else hi
    ends = heads[1:] + [last_end]
    return list(zip(heads, ends)), int(not len(after) and hi < n)


_W: dict = {}


def _init(tok_path: str | None, sents: frozenset, keys: np.ndarray, decode=None) -> None:
    import os
    os.environ["RAYON_NUM_THREADS"] = "1"
    if decode is None:
        from tokenizers import Tokenizer
        tk = Tokenizer.from_file(tok_path)
        decode = lambda batch: tk.decode_batch(batch, skip_special_tokens=False)  # noqa: E731
    _W.update(decode=decode, sents=sents, keys=keys)


def scan_block(job: tuple) -> tuple[tuple, list, int, int]:
    """One block: (cache, path, a, b, n) -> (job key, [(start, end, [hashes], [sentences])] with a hit, scanned, cut)."""
    cache, path, a, b, n = job
    arr = np.memmap(path, dtype=np.uint32, mode="r")
    ps, cut = passages(arr, a, b, n)
    if not ps:
        return (cache, path, a), [], 0, 0
    s0, e1 = ps[0][0], ps[-1][1]
    ids = np.asarray(arr[s0:e1])
    keys = _W["keys"]
    h = window_hashes(ids)
    j = np.minimum(np.searchsorted(keys, h), len(keys) - 1)
    at = np.flatnonzero(keys[j] == h) + s0
    texts = _W["decode"]([ids[s - s0:e - s0].tolist() for s, e in ps])
    hits = []
    for i, ((s, e), text) in enumerate(zip(ps, texts)):
        mine = at[np.searchsorted(at, s):np.searchsorted(at, e)]    # ``at`` is sorted: a block of many short
                                                                    # passages and many matches stays linear
        found = sorted(set(sentences(text)) & _W["sents"])
        if len(mine) or found:
            hits.append((s, e, sorted({int(v) for v in h[mine - s0]}), found))
    return (cache, path, a), hits, e1 - s0, cut


def items_of(hashes: list, H: np.ndarray, I: np.ndarray) -> set:
    """The items whose windows hash to one of ``hashes``, compared in ``H``'s own dtype (uint64). A Python int under
    2**63 would cast ``H`` to float64 at every call: slow, and it merges neighbouring hashes (a window and the same
    window with its last token one id over hash a few apart)."""
    hv = np.asarray(hashes, dtype=H.dtype)
    lo, hi = np.searchsorted(H, hv), np.searchsorted(H, hv, "right")
    return set(np.unique(np.concatenate([I[x:y] for x, y in zip(lo, hi)] or [I[:0]])).tolist())


def targets(sets: dict, encode_batch, min_words: int):
    """-> (items [(set, id)], {sentence: [item]}, every set window's hash sorted, the item of each)."""
    items, sent, hs, its = [], {}, [], []
    for name, rows in sets.items():
        for iid, texts in rows:
            k = len(items)
            items.append((name, iid))
            for t in texts:
                for s in sentences(t):
                    if len(s.split()) >= min_words and k not in sent.setdefault(s, []):
                        sent[s].append(k)
            for ids in encode_batch([v for t in texts for v in (t, " " + t)]):
                w = window_hashes(np.asarray(ids, np.int64))
                hs.append(w)
                its.append(np.full(len(w), k, np.int32))
    H, I = np.concatenate(hs), np.concatenate(its)
    o = np.argsort(H, kind="stable")
    return items, sent, H[o], I[o]


def jobs(caches: dict, block: int) -> list[tuple]:
    out = []
    for label, (folder, hold) in caches.items():
        for f in sorted(folder.glob("*.u32")):
            if f.stem not in hold:
                raise SystemExit(f"{label}/{f.stem}: no held-out tail is given; the screen reads training regions only")
            n = f.stat().st_size // 4 - int(hold[f.stem])
            out += [(label, str(f), a, min(a + block, n), n) for a in range(0, max(n, 0), block)]
    return out


def _cache(spec: str) -> tuple[str, tuple[pathlib.Path, dict]]:
    from cubbyllm.local_paths import expand
    label, _, rest = spec.partition("=")
    folder, _, hold = rest.partition("@")
    folder = pathlib.Path(expand(folder))
    return label, (folder, json.load(open(expand(hold) if hold else folder / "_holdout.json", encoding="utf-8")))


def main(argv=None) -> int:
    import hashlib
    from multiprocessing import Pool
    from tokenizers import Tokenizer
    from screen_0144_sets import load_all
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", action="append", required=True, help="label=<folder>[@<_holdout.json>]")
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--book", default=None, help="the B2 book's items.jsonl (the private twin)")
    ap.add_argument("--block", type=int, default=8_000_000)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--min-words", type=int, default=5)
    ap.add_argument("--limit-jobs", type=int, default=0, help="the first N blocks only (a timing and a memory read)")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--kinds-into", default=None, help="a finished run's report: add its passages' kinds, scan nothing")
    a = ap.parse_args(argv)
    import psutil
    me = psutil.Process()
    caches = dict(map(_cache, a.cache))
    tk = Tokenizer.from_file(a.tokenizer)
    sets, t = load_all(a.book), time.time()
    items, sent, H, I = targets(sets, lambda b: [e.ids for e in tk.encode_batch(b)], a.min_words)
    keys = np.unique(H)
    stamp = hashlib.sha256(json.dumps(items).encode()).hexdigest()[:16]
    todo = jobs(caches, a.block)[: a.limit_jobs or None]
    print(f"{len(items)} items, {len(sent)} sentences, {len(keys)} windows, {len(todo)} blocks; targets in "
          f"{time.time() - t:.0f}s; main {me.memory_info().rss / 2**30:.2f} GB", flush=True)
    if a.kinds_into:                                 # the scratch of the run that wrote the report, for its items
        return _kinds_into(pathlib.Path(a.kinds_into), stamp, items, todo)
    done, lines = set(), []
    if a.resume and SCRATCH.exists():
        lines = [json.loads(x) for x in open(SCRATCH, encoding="utf-8")]
        if lines and lines[0].get("stamp") != stamp:
            raise SystemExit("the scratch file was written for other items: move it aside, or run without --resume")
        done = {tuple(x["job"]) for x in lines[1:]}
    else:
        lines = [{"stamp": stamp}]
        SCRATCH.write_text(json.dumps(lines[0]) + "\n", encoding="utf-8")
    left = [j for j in todo if (j[0], pathlib.Path(j[1]).stem, j[2]) not in done]
    t, peak = time.time(), 0.0
    with Pool(a.workers, _init, (a.tokenizer, frozenset(sent), keys)) as pool, open(SCRATCH, "a", encoding="utf-8") as f:
        for i, ((cache, path, a0), hits, scanned, cut) in enumerate(pool.imap_unordered(scan_block, left, chunksize=1)):
            out = []
            for s, e, hashes, found in hits:
                by_s = {k for x in found for k in sent[x]}
                by_r = items_of(hashes, H, I)
                out.append([s, e, sorted(by_s), sorted(by_r - by_s)])
            line = {"job": [cache, pathlib.Path(path).stem, a0], "scanned": scanned, "cut": cut, "hits": out}
            f.write(json.dumps(line) + "\n")
            f.flush()
            lines.append(line)
            if i % 25 == 0:
                rss = me.memory_info().rss + sum(c.memory_info().rss for c in me.children(recursive=True))
                peak = max(peak, rss / 2**30)
                rate = sum(x["scanned"] for x in lines[1:]) / max(time.time() - t, 1)
                print(f"{i + 1}/{len(left)} blocks, {rate / 1e6:.2f}M tokens/s, {time.time() - t:.0f}s, "
                      f"memory {rss / 2**30:.2f} GB", flush=True)
    from screen_0144_report import report
    return report(lines[1:], items, caches, todo, a, time.time() - t, peak)


def _kinds_into(path: pathlib.Path, stamp: str, items: list, todo: list) -> int:
    from screen_0144_report import kinds
    lines = [json.loads(x) for x in open(SCRATCH, encoding="utf-8")]
    done = {tuple(x["job"]) for x in lines[1:]}
    if lines[0].get("stamp") != stamp or any((j[0], pathlib.Path(j[1]).stem, j[2]) not in done for j in todo):
        raise SystemExit("the scratch is not a finished run on these items")
    rec = json.loads(path.read_text(encoding="utf-8"))
    rec["kinds"] = kinds(lines[1:], items)
    path.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("kinds", json.dumps(rec["kinds"]), flush=True)
    return 0


__all__ = ["CAP", "EOS", "NL", "items_of", "main", "passages", "scan_block", "starts", "targets"]

if __name__ == "__main__":
    raise SystemExit(main())
