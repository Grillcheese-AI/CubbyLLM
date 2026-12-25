"""cubbyllm/model/heads/qfhrr_codes.py -- order 0146's targets and cleanup, torch-free: an item's code is T2.

**T2** (Cowork, 2026-12-24, on the count at ``fc51af45``): an item's code is the seeded one-hot code of ``"e:<QID>"``
in the fast-word table's shape, k = 80 blocks of l = 128 bins (``cubbyllm/worlds/fast_words.py``'s recipe:
BLAKE2b over the namespaced gram, the seed's ``integers(0, l, k)``), the same for both languages. Its compact reading
is 80 integers in 0..127, one bin a block. No two of a million items agree on more than 10 blocks
(``validation/logs/codes_0146_2026-12-24.json``); a label's code (T1) was its heaviest word's hash, shared across
labels, so it was not taken.

**The bins are categories, not points on a circle** (0146, "Amended 2026-12-24, second"): a neighbouring bin means
nothing. So cleanup compares by equality: it picks the pool item whose bins equal the predicted bins on the most
blocks, and a tie is wrong (``-1``), so a guess between two items is never read as a pick.

Wired: STANDALONE (order 0146's head reads it in ``qfhrr_phase.py``; the trainer's hook comes with the targets).
"""
from __future__ import annotations

import hashlib

import numpy as np

__wiring__ = "STANDALONE"

K, L = 80, 128          # the fast-word table's blocks and bins (fast_words.FastWordEncoder.build's defaults)
KINDS = ("head_en", "head_fr", "alias_en", "alias_fr", "fact_en", "fact_fr")   # a mention's kind (item 3's targets)


def entity_bins(qid: str, k: int = K, l: int = L) -> np.ndarray:  # noqa: E741
    """T2: the seeded bin a block for ``"e:<QID>"`` -- the count's ``e_code``, bit for bit."""
    digest = hashlib.blake2b(f"e:{qid}".encode("utf-8"), digest_size=8).digest()
    return np.random.default_rng(int.from_bytes(digest, "little") % (2**63)).integers(0, l, size=k).astype(np.uint8)


def pool_codes(qids) -> np.ndarray:
    """(N, K) uint8: every pool item's bins, in the order given."""
    return np.stack([entity_bins(q) for q in qids]) if len(qids) else np.zeros((0, K), np.uint8)


class Cleanup:
    """The pool's codes indexed by (block, bin), so a query costs about 80 x N / 128 increments, not N x 80
    comparisons (a pool of a million answers a query in milliseconds)."""

    def __init__(self, codes: np.ndarray) -> None:
        codes = np.asarray(codes, dtype=np.int64)
        self.n, self.k = codes.shape
        key = (np.arange(self.k)[None, :] * L + codes).ravel()          # block j's bin b -> j * L + b
        order = np.argsort(key, kind="stable")
        self.items = (order // self.k).astype(np.int64)                 # the item of each sorted (block, bin) entry
        self.starts = np.searchsorted(key[order], np.arange(self.k * L + 1))

    def agreements(self, bins: np.ndarray) -> np.ndarray:
        """(N,) int: how many blocks of each pool item equal ``bins``."""
        keys = np.arange(self.k) * L + np.asarray(bins, dtype=np.int64)
        hits = np.concatenate([self.items[self.starts[q]:self.starts[q + 1]] for q in keys])
        return np.bincount(hits, minlength=self.n)

    def pick(self, bins: np.ndarray) -> tuple[int, int]:
        """(the pool index whose blocks agree most, how many), or (-1, how many) when the most is shared."""
        agree = self.agreements(bins)
        best = int(agree.max()) if self.n else 0
        top = np.flatnonzero(agree == best)
        return (int(top[0]) if len(top) == 1 else -1), best


__all__ = ["Cleanup", "K", "KINDS", "L", "entity_bins", "pool_codes"]
