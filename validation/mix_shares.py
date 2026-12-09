"""mix_shares -- fixed shares of the draw for named shards (order 0109: `CB_SHARE_JSON`, off by default).

`CB_SHARE_JSON='{"entities": 0.03, "math": 0.05}'` gives each named shard that share of every batch, in the stable
phase and the decay alike; the other shards split the rest in the proportions the mix already gives them. A shared
shard's held-out loss is read apart: `_mix` stays the other shards' mix at their own weights (renormalised), so it is
comparable to a run without the shared shards. Off (unset or empty), `train_base` is unchanged.

Wired: STANDALONE (validation; `train_base.Corpus` and `train_base.evaluate`).
"""
from __future__ import annotations

import json

import numpy as np

__wiring__ = "STANDALONE"


def parse(text: str) -> dict:
    s = {str(k): float(v) for k, v in (json.loads(text) if text else {}).items()}
    if any(v < 0 for v in s.values()) or sum(s.values()) >= 1.0:
        raise SystemExit(f"CB_SHARE_JSON: shares must be >= 0 and sum below 1 ({s})")
    return s


def apply(probs: np.ndarray, names: list, shares: dict) -> np.ndarray:
    """``probs`` with each shared shard at its share and the others scaled to the rest."""
    if not shares:
        return probs
    missing = [k for k in shares if k not in names]
    if missing:
        raise SystemExit(f"CB_SHARE_JSON names shards that are not in the corpus: {missing}")
    shared = np.array([n in shares for n in names])
    rest = probs * ~shared
    if rest.sum() <= 0:
        raise SystemExit("CB_SHARE_JSON: no shard is left for the rest of the mix")
    out = rest / rest.sum() * (1.0 - sum(shares.values()))
    for i, n in enumerate(names):
        if n in shares:
            out[i] = shares[n]
    return out


def mix(losses: dict, names: list, probs: np.ndarray, shares: dict) -> float:
    """The held-out mix over the shards not shared, at their weights renormalised."""
    keep = [(i, n) for i, n in enumerate(names) if n not in shares]
    w = sum(probs[i] for i, _ in keep)
    return float(sum(probs[i] * losses[n] for i, n in keep) / w)
