"""exp_0095_trained_on -- order 0095, step 5: was the B2 book in the base's pretraining tokens?

The manifests say where a file went; this looks in the tokens themselves. From a text file (``--probe``) it takes
``--n`` long lines (seeded), normalizes them as the corpus cleaner leaves text (one space, no ligatures), tokenizes
each with the base's tokenizer and keeps an inner run of ``--k`` tokens (the first and last tokens of a line depend on
what is around it, so they are left out); then it scans the token shards (``--shards``) for each run, exactly.

A positive control is run the same way (``--control``: a file the manifests put in the same shard), so "not found"
means "not there", not "the search cannot find a line". Only counts are written (no line of either file):
``validation/logs/exp_0095_trained_on_<date>.json``.

  python validation/exp_0095_trained_on.py --probe <book.txt> --control <a book in the shard> \
      --tokenizer <base>/grilly/tokenizer.json --shards <cache>/books.u32 <cache>/kbtxt.u32

Wired: STANDALONE (order 0095's step 5).
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import random
import re
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
LIG = (("ﬁ", "fi"), ("ﬀ", "ff"), ("ﬂ", "fl"), ("ﬃ", "ffi"), ("ﬄ", "ffl"))


def runs(path: str, tok, n: int, k: int, seed: int) -> list[list[int]]:
    text = open(path, encoding="utf-8", errors="replace").read()
    for a, b in LIG:
        text = text.replace(a, b)
    lines = [re.sub(r"\s+", " ", l).strip() for l in text.splitlines()]
    lines = [l for l in dict.fromkeys(lines) if len(l) >= 60 and not re.search(r"___|\d\.\s*[A-D]\b", l)]
    random.Random(seed).shuffle(lines)
    out = []
    for l in lines:
        ids = tok.encode(" " + l).ids
        if len(ids) >= k + 2:
            out.append(ids[1:1 + k])
        if len(out) == n:
            break
    return out


def scan(shard: str, probes: list[list[int]], chunk: int = 1 << 27) -> list[int]:
    """How many times each probe's tokens occur in the shard, contiguous."""
    arr = np.memmap(shard, dtype=np.uint32, mode="r")
    hits = [0] * len(probes)
    k = max(len(p) for p in probes)
    for lo in range(0, len(arr), chunk):
        seg = np.asarray(arr[lo:min(len(arr), lo + chunk + k)])
        head = seg[:chunk]
        for i, p in enumerate(probes):                 # the run's rarest token first, then the rest by offset
            at = min(range(len(p)), key=lambda t: int(np.count_nonzero(head[:1 << 20] == p[t])))
            idx = np.flatnonzero(seg == p[at]) - at      # starts in this chunk; the overlap reads its tail
            idx = idx[(idx >= 0) & (idx < len(head)) & (idx + len(p) <= len(seg))]
            for t, tok in enumerate(p):
                if t != at and len(idx):
                    idx = idx[seg[idx + t] == tok]
            hits[i] += len(idx)
    return hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", required=True)
    ap.add_argument("--control", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--shards", nargs="+", required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--k", type=int, default=12)
    ap.add_argument("--seed", type=int, default=95)
    a = ap.parse_args()
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(a.tokenizer)
    sets = {"probe": runs(a.probe, tok, a.n, a.k, a.seed), "control": runs(a.control, tok, a.n, a.k, a.seed)}
    rep = {"order": "0095", "k_tokens": a.k, "date": datetime.date.today().isoformat(),
           "probe_sha256": hashlib.sha256(open(a.probe, "rb").read()).hexdigest(),
           "control_sha256": hashlib.sha256(open(a.control, "rb").read()).hexdigest(), "shards": {}}
    for sh in a.shards:
        t = time.perf_counter()
        name = pathlib.Path(sh).name
        rep["shards"][name] = {}
        for which, probes in sets.items():
            hits = scan(sh, probes)
            rep["shards"][name][which] = {"lines": len(probes), "lines_found": sum(h > 0 for h in hits),
                                          "occurrences": sum(hits)}
        rep["shards"][name]["s"] = round(time.perf_counter() - t, 1)
        print(name, rep["shards"][name], flush=True)
    log = ROOT / "validation" / "logs" / f"exp_0095_trained_on_{rep['date']}.json"
    log.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print("->", log)


if __name__ == "__main__":
    main()
