"""exp_0100_contam -- order 0100's step 3: every public set against the token blocks the base's two runs read.

What is scanned: both runs' subset caches (run 1 ``token_cache_base``, run 2 ``token_cache_cont``), every source
shard's training region (its held-out tail out, ``_holdout.json``), all of it. The runs drew 2.77B and 4.80B tokens
from these regions, so the scan covers every block they read (a block read twice is scanned once).

Two checks, in one pass, block by block (``--block`` tokens, the 13-token check overlapping the next block by 12):
- **Whole sentences, after normalising:** the block is decoded (``</s>`` as a line end), normalised (NFKC, lower case,
  curly quotes and apostrophes made straight, runs of spaces made one) and cut at sentence ends and line ends; a set's
  sentence (the same normalising and cutting) is found when a training sentence is equal to it. Sentences under
  ``--min-words`` words are not looked for (too common to say anything). A sentence cut by a block's edge is missed.
- **Runs of 13 tokens:** every 13-token window of a set's text in the base's own tokenizer, the text alone and after
  a space; the training stream's windows hashed (64-bit polynomial, wrapping) and looked up. With about 5M set
  windows against 7.6B positions, the expected count of false hits over the whole scan is about 0.002.

An item is counted once when any of its texts is found either way. The parts looked for: BLiMP, QFrBLiMP and
MultiBLiMP-fr both sentences of a pair; XNLI the premise and the hypothesis (not the template); the new Wikipedia
pieces; the book's options. The log keeps counts and item ids only, no text:
``validation/logs/exp_0100_contam_<date>.json``.

  <grilly2's python> validation/exp_0100_contam.py --run1 <run 1's cache> --run2 <run 2's cache> [--workers 5]

Wired: STANDALONE (order 0100's read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import time
import unicodedata

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
K = 13
P = np.uint64(1_000_003)
QUOTES = str.maketrans({"’": "'", "‘": "'", "‛": "'", "“": '"', "”": '"', "«": '"', "»": '"', " ": " "})
SPACES = re.compile(r"[ \t\r\f\v]+")
CUT = re.compile(r"(?<=[.!?…])\s+|\n+")
PUBLIC = ("blimp", "qfrblimp", "multiblimp_fr", "xnli_en", "xnli_fr", "wiki_en", "wiki_fr")


def normalise(text: str) -> str:
    return SPACES.sub(" ", unicodedata.normalize("NFKC", text).translate(QUOTES).lower())


def sentences(text: str) -> list[str]:
    return [s.strip() for s in CUT.split(normalise(text.replace("</s>", "\n"))) if s.strip()]


def window_hashes(ids: np.ndarray) -> np.ndarray:
    """The polynomial hash of every K-token window (uint64, wrapping): len(ids) - K + 1 values."""
    t = ids.astype(np.uint64)
    n = len(t) - K + 1
    if n <= 0:
        return np.zeros(0, np.uint64)
    h = np.zeros(n, np.uint64)
    with np.errstate(over="ignore"):
        for j in range(K):
            h = h * P + t[j:j + n]
    return h


def parts(name: str, items_path: str | None = None) -> list[tuple[str, list[str]]]:
    """[(item id, [texts to look for])] for one set."""
    from exp_0100_sets import _ds, load
    if name.startswith("xnli_"):
        import pyarrow.parquet as pq
        rows = pq.read_table(_ds(f"xnli/{name[5:]}/test-00000-of-00001.parquet")).to_pylist()
        return [(str(i), [r["premise"], r["hypothesis"]]) for i, r in enumerate(rows)]
    return [(it["id"], it["texts"]) for it in load(name, items_path)]


def targets(sets: dict, encode, min_words: int) -> tuple[dict, dict, np.ndarray]:
    """-> ({sentence: {(set, id)}}, {hash: {(set, id)}}, sorted unique hashes)."""
    sent, win = {}, {}
    for name, its in sets.items():
        for iid, texts in its:
            for t in texts:
                for s in sentences(t):
                    if len(s.split()) >= min_words:
                        sent.setdefault(s, set()).add((name, iid))
                for v in (t, " " + t):
                    ids = np.asarray(encode(v), np.int64)
                    for h in window_hashes(ids).tolist():
                        win.setdefault(h, set()).add((name, iid))
    return sent, win, np.array(sorted(win), dtype=np.uint64)


_W = {}


def _init(tok_path, sent, win, keys):
    import os
    os.environ["RAYON_NUM_THREADS"] = "1"
    from tokenizers import Tokenizer
    _W.update(tk=Tokenizer.from_file(tok_path), sent=sent, win=win, keys=keys)


def scan_block(job: tuple) -> tuple[set, set, int]:
    """One block: (path, start, end, overlap end) -> (sentence hits, 13-token hits, tokens scanned)."""
    path, a, b, c = job
    arr = np.memmap(path, dtype=np.uint32, mode="r")
    ids = np.asarray(arr[a:c])
    hit_s, hit_w = set(), set()
    text = _W["tk"].decode(ids[:b - a].tolist(), skip_special_tokens=False)
    for s in set(sentences(text)).intersection(_W["sent"]):
        hit_s |= _W["sent"][s]
    h = window_hashes(ids)[: b - a]
    keys = _W["keys"]
    j = np.minimum(np.searchsorted(keys, h), len(keys) - 1)
    for v in np.unique(h[keys[j] == h]).tolist():
        hit_w |= _W["win"][v]
    return hit_s, hit_w, b - a


def jobs(caches: dict, block: int) -> list[tuple]:
    out = []
    for cache in caches.values():
        hold = json.load(open(cache / "_holdout.json", encoding="utf-8"))
        for f in sorted(cache.glob("*.u32")):
            n = f.stat().st_size // 4 - int(hold.get(f.stem, 0))
            out += [(str(f), a, min(a + block, n), min(a + block + K - 1, n)) for a in range(0, max(n, 0), block)]
    return out


def main(argv=None) -> int:
    from multiprocessing import Pool
    from cubbyllm.local_paths import expand
    ap = argparse.ArgumentParser()
    ap.add_argument("--run1", default="$CUBBY_TRAINING_DATA/token_cache_base")
    ap.add_argument("--run2", default="$CUBBY_TRAINING_DATA/token_cache_cont")
    ap.add_argument("--book", default=None, help="the book's items.jsonl (the private twin), if it is scanned too")
    ap.add_argument("--block", type=int, default=8_000_000)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--min-words", type=int, default=5)
    ap.add_argument("--limit-jobs", type=int, default=0, help="the first N blocks only (a timing)")
    a = ap.parse_args(argv)
    caches = {"run1": pathlib.Path(expand(a.run1)), "run2": pathlib.Path(expand(a.run2))}
    tok = str(caches["run2"] / "tokenizer" / "grillcheese_bbpe128k.json")
    from tokenizers import Tokenizer
    tk = Tokenizer.from_file(tok)
    sets = {n: parts(n) for n in PUBLIC} | ({"book": parts("book", a.book)} if a.book else {})
    t = time.time()
    sent, win, keys = targets(sets, lambda s: tk.encode(s).ids, a.min_words)
    todo = jobs(caches, a.block)[: a.limit_jobs or None]
    print(f"{len(sent)} sentences, {len(keys)} windows, {len(todo)} blocks; targets in {time.time() - t:.0f}s",
          flush=True)
    hit_s, hit_w, scanned, t = set(), set(), 0, time.time()
    with Pool(a.workers, _init, (tok, sent, win, keys)) as pool:
        for i, (s, w, n) in enumerate(pool.imap_unordered(scan_block, todo, chunksize=1)):
            hit_s |= s
            hit_w |= w
            scanned += n
            if i % 50 == 0:
                print(f"{i}/{len(todo)} blocks, {scanned / 1e9:.2f}B tokens, {time.time() - t:.0f}s", flush=True)
    took = time.time() - t
    out = {"order": "0100", "step": 3, "date": time.strftime("%Y-%m-%d"), "tokens_scanned": scanned,
           "blocks": len(todo), "block": a.block, "seconds": round(took), "min_words": a.min_words,
           "window": K, "caches": {k: v.name for k, v in caches.items()}, "partial": bool(a.limit_jobs), "sets": {}}
    for name, its in sets.items():
        ids = [iid for iid, _ in its]
        s_ids = {i for n, i in hit_s if n == name}
        w_ids = {i for n, i in hit_w if n == name}
        any_ids = s_ids | w_ids
        out["sets"][name] = {"items": len(ids), "sentence": len(s_ids), "run13": len(w_ids), "any": len(any_ids),
                             "rate": round(len(any_ids) / max(len(ids), 1), 6),
                             "marked": len(any_ids) / max(len(ids), 1) > 0.001,
                             "ids": sorted(any_ids, key=str)[:2000]}
        print(name, {k: v for k, v in out["sets"][name].items() if k != "ids"}, flush=True)
    p = ROOT / "validation" / "logs" / f"exp_0100_contam_{out['date']}{'_partial' if a.limit_jobs else ''}.json"
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("->", p.name, f"{took:.0f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
