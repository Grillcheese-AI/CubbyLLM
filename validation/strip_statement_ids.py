"""validation/strip_statement_ids.py -- take Wikidata statement ids out of a tokenized shard (order 0109).

openbmb's ``factnet_factsense_enfr`` (inside the pinned ``unified`` shard) begins every fact with its statement id,
``Q42$F078E5B3-F9A8-480E-B7AC-D97778CBBEF9`` and a blank line, and its facts were joined without a separator, so the
shard reads ``...de Sabellius.Q131162$A0AD...B5B7\\n\\nDenys...``. Cowork found them in the 0109 run's samples
(2026-12-09); Nick: "clean the ids". The id goes and the blank line stays, so the facts read as paragraphs.

Token level, no re-tokenization of the source: every token holding a ``$`` opens a window, the window's text is
searched for a full statement id, and the tokens the id covers go (a boundary token the id only partly covers is
re-encoded from its remaining text). The held-out tail (the last ``--hold`` tokens) is copied as it is, so held-out
losses stay comparable with earlier runs; ``_sizes.json`` holds the original sizes and does not change.

    python validation/strip_statement_ids.py --src <shard.u32> --dst <out.u32> --tokenizer <tokenizer.json> --hold N
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
__wiring__ = "STANDALONE"

ID = re.compile(r"[Qq]\d+\$[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}")
LOOSE = re.compile(r"[Qq]\d+\$[0-9A-Fa-f]{6,}")          # what is left after: counted, reported
BACK, AHEAD = 12, 64                                       # tokens before / after a "$" token searched


def edits(arr, n: int, pieces: list, encode, dollar: np.ndarray, chunk: int = 1 << 26):
    """Non-overlapping ``(start, end, replacement ids)`` over ``arr[:n]``: each removes one statement id."""
    out, last = [], 0
    for c0 in range(0, n, chunk):
        seg = np.asarray(arr[c0:min(n, c0 + chunk)])
        for p in (np.nonzero(np.isin(seg, dollar))[0] + c0).tolist():
            if p < last:
                continue
            a, b = max(last, p - BACK), min(n, p + AHEAD)
            ids = arr[a:b].tolist()
            offs, t = [0], ""
            for i in ids:
                t += pieces[i]
                offs.append(len(t))
            dollar_at = offs[p - a]                        # the "$" token's first character
            m = next((m for m in ID.finditer(t) if m.start() <= dollar_at < m.end()), None)
            if m is None:
                continue
            i0 = max(k for k in range(len(ids)) if offs[k] <= m.start())      # the first token the id touches
            i1 = min(k for k in range(1, len(ids) + 1) if offs[k] >= m.end())  # one past the last
            keep = t[offs[i0]:m.start()] + t[m.end():offs[i1]]
            out.append((a + i0, a + i1, encode(keep) if keep else []))
            last = a + i1
    return out


def write(arr, n_total: int, ed: list, dst: str, block: int = 1 << 24) -> int:
    """``arr`` with ``ed`` applied, to ``dst``; returns the tokens written."""
    written, pos = 0, 0
    with open(dst, "wb") as f:
        def copy(a, b):
            nonlocal written
            for s in range(a, b, block):
                x = np.asarray(arr[s:min(b, s + block)], dtype=np.uint32)
                f.write(x.tobytes())
                written += len(x)
        for s, e, rep in ed:
            copy(pos, s)
            if rep:
                f.write(np.asarray(rep, dtype=np.uint32).tobytes())
                written += len(rep)
            pos = e
        copy(pos, n_total)
    return written


def leftovers(arr, pieces: list, dollar: np.ndarray, chunk: int = 1 << 26) -> int:
    """Loose ``Q..$hex`` matches still in ``arr`` (every "$" token's window)."""
    n, k = len(arr), 0
    for c0 in range(0, n, chunk):
        seg = np.asarray(arr[c0:min(n, c0 + chunk)])
        for p in (np.nonzero(np.isin(seg, dollar))[0] + c0).tolist():
            t = "".join(pieces[i] for i in arr[max(0, p - BACK):p + 1].tolist())
            k += bool(LOOSE.search(t + "".join(pieces[i] for i in arr[p + 1:p + 4].tolist())))
    return k


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--hold", type=int, required=True, help="held-out tail tokens, copied unchanged")
    ap.add_argument("--report", help="a JSON report here")
    a = ap.parse_args()
    from cubbyllm.training.data import _load_tokenizer
    encode, decode, _eos, _ = _load_tokenizer(a.tokenizer)
    t0 = time.time()
    arr = np.memmap(a.src, dtype=np.uint32, mode="r")
    vocab = 1 + max(int(np.asarray(arr[s:s + (1 << 26)]).max()) for s in range(0, len(arr), 1 << 26))
    pieces = [decode([i]) for i in range(vocab)]
    dollar = np.array([i for i, p in enumerate(pieces) if "$" in p], dtype=np.uint32)
    n_train = len(arr) - a.hold
    ed = edits(arr, n_train, pieces, encode, dollar)
    removed = sum(e - s - len(r) for s, e, r in ed)
    print(f"{len(ed):,} ids, {removed:,} tokens out of {n_train:,} ({time.time() - t0:.0f} s)", flush=True)
    n = write(arr, len(arr), ed, a.dst)
    out = np.memmap(a.dst, dtype=np.uint32, mode="r")
    assert n == len(arr) - removed and np.array_equal(out[-a.hold:], arr[-a.hold:]), "the tail moved"
    left = leftovers(out[:len(out) - a.hold], pieces, dollar)
    rep = {"src_tokens": int(len(arr)), "dst_tokens": int(n), "ids": len(ed), "tokens_removed": int(removed),
           "hold": a.hold, "tail_identical": True, "loose_left_in_train": int(left),
           "seconds": round(time.time() - t0)}
    print(json.dumps(rep, indent=1))
    if a.report:
        json.dump(rep, open(a.report, "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
