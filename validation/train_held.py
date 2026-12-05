"""train_held -- ``train_colab.py``'s held-out read on a token cache (order 0107; on with ``CB_HELD=1``, off by default).

Off, ``train_colab`` in corpus mode prints only the recent training loss and draws windows from every shard's whole
length, held-out tail included. On:
- **the tails are held out:** each shard's tail as ``train_base.Corpus`` defines it (``_holdout.json``'s length for a
  subset built by ``make_base_cache.py``, else ``min(val_tokens, 5%)``) is trimmed from what ``batches`` draws
  (``WeightedCorpusPipeline.hold_out``);
- **held bpc:** ``evaluate`` scores ``windows`` fixed, evenly spaced windows of each tail; the mix is the training
  mix's weights over the shards' mean losses; bpc = nats / ln 2 / chars-per-token (train_colab's ``cpt``);
- **the step log:** every step's loss and gradient norm (before the clip) go to ``<ckpt>.steps.tsv``, so the order's
  divergences and spikes are counted from the run, not from the 20-step averages it prints; ``spikes`` counts them.

Wired: STANDALONE (``validation/train_colab.py`` imports it under ``CB_HELD``).
"""
from __future__ import annotations

import json
import math
import os

import numpy as np

__wiring__ = "STANDALONE"


def tail_lengths(cache_dir: str, sizes: dict, val_tokens: int = 2_000_000) -> dict:
    """{shard: held-out tail length}, as ``train_base.Corpus`` reads it."""
    hp = os.path.join(cache_dir, "_holdout.json")
    holds = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
    return {n: int(holds[n]) if n in holds else min(int(val_tokens), int(0.05 * size)) for n, size in sizes.items()}


def windows_of(tail, seq: int, n: int) -> np.ndarray:
    """``n`` evenly spaced windows of ``seq + 1`` tokens over ``tail`` (fewer if the tail is short)."""
    span = len(tail) - seq - 1
    if span < 0:
        return np.zeros((0, seq + 1), dtype=np.int64)
    starts = sorted({(span * i) // max(n - 1, 1) for i in range(n)})
    return np.stack([np.asarray(tail[s:s + seq + 1], dtype=np.int64) for s in starts])


def evaluate(model, tails: dict, weights: dict, seq: int, dev, vocab: int, cpt: float, windows: int = 16,
             batch: int = 8, autocast=None) -> dict:
    import torch
    import torch.nn.functional as F
    out, mix, wsum = {}, 0.0, 0.0
    with torch.no_grad():
        for name, tail in tails.items():
            w = windows_of(tail, seq, windows)
            if not len(w):
                continue
            losses = []
            for i in range(0, len(w), batch):
                t = torch.from_numpy(w[i:i + batch]).to(dev)
                ctx = autocast(dev) if autocast else _null()
                with ctx:
                    logits = model.forward(t[:, :-1])
                losses.append(float(F.cross_entropy(logits.float().reshape(-1, vocab), t[:, 1:].reshape(-1))))
            out[name] = round(float(np.mean(losses)), 5)
            mix += weights.get(name, 1.0) * out[name]
            wsum += weights.get(name, 1.0)
    ce = mix / max(wsum, 1e-9)
    return {"ce": round(ce, 5), "bpc": round(ce / math.log(2) / cpt, 5), "by_shard": out}


class _null:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class StepLog:
    """``<ckpt>.steps.tsv``: step, loss, gradient norm; appended, so a resumed run continues it."""

    def __init__(self, path: str):
        self.path = path
        self.fh = open(path, "a", encoding="utf-8", buffering=1)

    def write(self, step: int, loss: float, gnorm) -> None:
        self.fh.write(f"{step}\t{loss:.6f}\t{'' if gnorm is None else f'{gnorm:.4f}'}\n")


def spikes(losses, window: int = 100, spike: float = 1.5, diverge: float = 2.0, run: int = 50) -> dict:
    """The order's counts over a run's step losses: a spike is a step above ``spike`` x its running mean (the mean of
    the ``window`` steps before it); a divergence is a NaN, or more than ``run`` steps in a row above ``diverge`` x it.
    A step above ``diverge`` x the mean does not enter the mean: a sustained blow-up would otherwise raise its own
    yardstick and stop counting after a few steps."""
    n_spike, longest, cur, nan = 0, 0, 0, False
    buf = []
    for x in losses:
        if not (x == x) or math.isinf(x):
            nan = True
            break
        if len(buf) >= 10:
            mean = sum(buf) / len(buf)
            n_spike += x > spike * mean
            cur = cur + 1 if x > diverge * mean else 0
            longest = max(longest, cur)
            if cur:
                continue
        buf.append(x)
        if len(buf) > window:
            buf.pop(0)
    return {"spikes": n_spike, "longest_over_2x": longest, "nan": nan, "diverged": nan or longest > run}
