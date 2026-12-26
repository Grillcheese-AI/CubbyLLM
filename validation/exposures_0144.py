"""exposures_0144 -- order 0144: each development fact's realized exposures in a run, rebuilt from the trainer's seed.

``train_base.Corpus.batch`` draws a micro-batch from numpy's generator seeded by (seed, step, micro). It picks the
shards by the mix's probabilities for the step's phase, then a start in each shard's training region, in that order,
and nothing else draws from that generator. So the windows rebuild from the run's seed, its steps, its accumulation
and micro-batch, its decay start, and the staged cache's shards, without reading a token (Cowork, 2026-12-25 23:19).
- ``windows(...)``: the start of every window drawn from one shard, step by step, micro-batch by micro-batch.
- ``count(starts, s0, s1, seq)``: for each line (``[s0, s1)``, sorted and disjoint), how many windows hold it whole.
  A window is ``seq + 1`` tokens, the inputs and their targets.
- ``staged(spans, line_tokens)``: the build's spans are the shard's before staging, and staging puts the world line
  (``line_tokens`` long) at each document's start, so a line in document d moves by ``line_tokens * (d + 1)``.

  python validation/exposures_0144.py --cache <staged cache> --ckpt <the run's final> --work <the build's folder> \
      --tokenizer <tokenizer.json> --out <exposures.local.json>      (with the session's CB_* env: the same mix)

Writes each fact's count by language (ids only: a local file) and prints the histogram. The read takes it with
``--realized``. Steps past the decay start are drawn with the decay mix, as the trainer draws them. A resumed run
redraws the steps it lost the same way, so each step is counted once.

Wired: STANDALONE (a read after the run). It builds the trainer's Corpus, so it runs under the card's lock.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

__wiring__ = "STANDALONE"


def windows(seed: int, steps: int, accum: int, micro: int, decay_start: int, names: list, probs: dict,
            train_len: dict, seq: int, shard: str, first_step: int = 1) -> np.ndarray:
    """Every window start drawn from ``shard`` in steps ``first_step..steps``, as ``Corpus.batch`` draws them."""
    k, out = names.index(shard), []
    for step in range(first_step, steps + 1):
        p = probs["decay" if step > decay_start else "stable"]
        for m in range(accum):
            rng = np.random.default_rng([seed, int(step), int(m)])
            picks = rng.choice(len(names), size=micro, p=p)
            for j in picks:
                i = int(rng.integers(0, train_len[names[j]] - seq - 1))   # every pick draws: the state stays in step
                if j == k:
                    out.append(i)
    return np.asarray(out, dtype=np.int64)


def count(starts: np.ndarray, s0: np.ndarray, s1: np.ndarray, seq: int) -> np.ndarray:
    """For each line ``[s0[i], s1[i])``: the windows ``[w, w + seq + 1)`` that hold it whole."""
    a = np.asarray(starts, dtype=np.int64)
    lo = np.searchsorted(s0, a, side="left")                 # the first line starting at or after the window
    hi = np.searchsorted(s1, a + seq + 1, side="right")      # the lines ending inside it
    ok = hi > lo
    diff = np.zeros(len(s0) + 1, dtype=np.int64)
    np.add.at(diff, lo[ok], 1)
    np.add.at(diff, hi[ok], -1)
    return np.cumsum(diff)[:-1]


def staged(spans, line_tokens: int) -> tuple[np.ndarray, np.ndarray]:
    move = line_tokens * (spans["doc"].astype(np.int64) + 1)
    return spans["start"].astype(np.int64) + move, spans["end"].astype(np.int64) + move


def by_fact(n: np.ndarray, spans, keys: list) -> dict:
    out: dict = {}
    for c, f, lang in zip(n.tolist(), spans["fact"].tolist(), spans["lang"].tolist()):
        d = out.setdefault(keys[f], {"en": 0, "fr": 0})
        d["en" if lang == 0 else "fr"] += c
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for k in ("--cache", "--ckpt", "--work", "--tokenizer", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--shard", default="dev_facts")
    a = ap.parse_args(argv)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import torch
    from tokenizers import Tokenizer

    import train_base as T
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
    from world_lines_0144 import line_ids
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    corpus = T.Corpus(a.cache, T.SEQ, T.VAL_TOKENS, T.SEED)
    meta = json.load(open(os.path.join(a.work, "dev_facts_meta.json"), encoding="utf-8"))
    n_line = len(line_ids(Tokenizer.from_file(a.tokenizer), "reality"))
    want = int(meta["shard"]["tokens"]) + n_line * int(meta["shard"]["documents"])   # the tier documents and the tail
    if a.shard in corpus.align or len(corpus.arrays[a.shard]) != want:    # whole, unaligned, one line a document
        raise SystemExit(f"{a.shard}: {len(corpus.arrays[a.shard]):,} tokens staged, {want:,} expected "
                         f"(or aligned): not the build's shard with its world lines")
    accum = max(1, int(ck["sched"]["tokens_per_step"]) // (T.MICRO * T.SEQ))
    starts = windows(T.SEED, int(ck["step"]), accum, T.MICRO, int(ck["sched"]["decay_start"]), corpus.names,
                     corpus.probs, corpus.train_len, T.SEQ, a.shard)
    spans = np.load(os.path.join(a.work, "dev_facts_lines.npz"))
    keys = json.load(open(os.path.join(a.work, "dev_facts_facts.json"), encoding="utf-8"))
    s0, s1 = staged(spans, n_line)
    got = by_fact(count(starts, s0, s1, T.SEQ), spans, keys)
    json.dump(got, open(a.out, "w", encoding="utf-8"))
    tot = np.array([v["en"] + v["fr"] for v in got.values()])
    print(json.dumps({"steps": int(ck["step"]), "windows": len(starts), "facts": len(got),
                      "held_out_tokens": len(corpus.arrays[a.shard]) - corpus.train_len[a.shard],
                      "mean": round(float(tot.mean()), 2) if len(tot) else None,
                      "zero": int((tot == 0).sum())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
