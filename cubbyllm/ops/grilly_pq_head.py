"""cubbyllm/ops/grilly_pq_head.py -- order 0116: the output head as product-quantized codes, scored on the card.

A head whose matrix (V x d) is kept as ``codes`` (V x M, each an index into its slice's K centroids) and ``centroids``
(M x K x d/M). A query's logits are the sum over slices of its score against each slice's centroids, gathered by the
codes: ``logits[v] = sum_m <h_m, C_m[codes[v, m]]>``, exactly ``h @ W_hat.T`` for the rebuilt matrix ``W_hat``. The
work is M x K x d/M multiply-adds (K x d in all) and V x M gathered adds, against V x d for the dense head; every row is
still scored, so the softmax is exact.

Written in torch's API only, so it runs on grilly2 (``import grilly``, the default) or on torch (``lib=torch``), as
``grilly_readout`` does. ``time_heads`` gives the median of ``n`` calls of each head at a batch size.

Wired: STANDALONE (order 0116's speed read, ``validation/exp_0116_pq_vocab.py``); nothing served uses it.
"""
from __future__ import annotations

import time

import numpy as np

__wiring__ = "STANDALONE"


class PQHead:
    def __init__(self, codes: np.ndarray, centroids: np.ndarray, temperature: float = 1.0, lib=None) -> None:
        if lib is None:
            import grilly as lib
        self.t = lib
        V, M = codes.shape
        Mc, K, w = centroids.shape
        if Mc != M:
            raise ValueError(f"codes have {M} slices, the centroids {Mc}")
        self.V, self.M, self.K, self.w, self.temperature = V, M, K, w, float(temperature)
        flat = (np.arange(M, dtype=np.int64)[None, :] * K + codes.astype(np.int64)).reshape(-1)   # (V * M,)
        self.idx = lib.tensor(flat)
        self.C = lib.tensor(np.ascontiguousarray(np.transpose(centroids, (0, 2, 1)), np.float32))  # (M, w, K)

    def logits(self, h) -> "np.ndarray":
        """``h`` (B, d), numpy or the library's tensor -> (B, V) logits, as the library's tensor."""
        t = self.t
        x = h if not isinstance(h, np.ndarray) else t.tensor(np.ascontiguousarray(h, np.float32))
        B = x.shape[0]
        S = x.reshape(B, self.M, self.w).transpose(0, 1) @ self.C                  # (M, B, K)
        S = S.transpose(0, 1).reshape(B, self.M * self.K)                         # (B, M * K)
        out = t.index_select(S, 1, self.idx).reshape(B, self.V, self.M).sum(-1)   # (B, V)
        return out * self.temperature if self.temperature != 1.0 else out


def dense_logits(h, W, lib):
    """The dense head as served: ``F.linear(h, W)``."""
    return lib.nn.functional.linear(h, W)


def time_heads(head: PQHead, W: np.ndarray, batch: int, n: int = 100, seed: int = 0) -> dict:
    """Median milliseconds a call of the PQ head and the dense head (``W`` V x d) at ``batch``, on the same library."""
    t = head.t
    h = t.tensor(np.random.default_rng(seed).standard_normal((batch, head.M * head.w)).astype(np.float32))
    Wt = t.tensor(np.ascontiguousarray(W, np.float32))
    out = {}
    for name, fn in (("pq", lambda: head.logits(h)), ("dense", lambda: dense_logits(h, Wt, t))):
        fn().numpy()                                                              # warm: pipelines and buffers
        ms = []
        for _ in range(n):
            t0 = time.perf_counter()
            fn().numpy()                                                          # read back: the call has finished
            ms.append(1000 * (time.perf_counter() - t0))
        out[name] = round(float(np.median(ms)), 3)
    out["speedup"] = round(out["dense"] / out["pq"], 2) if out["pq"] else None
    return out


__all__ = ["PQHead", "dense_logits", "time_heads"]
