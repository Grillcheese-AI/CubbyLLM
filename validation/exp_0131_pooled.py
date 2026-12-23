"""Order 0131: A1 pooled by channel, from the read's cache (no audio): the readout's noise against the neurons' loss.

    python validation/exp_0131_pooled.py --cache <$CUBBY_SPEECH/read_0131> --out validation/logs/<x>.json

A1's cached features are the frozen protocol's (``FROZEN``): for each of 5 windows (3 parts, 2 contexts), 2,048
values in neuron order (32 a channel, channel-major), then the duration. Pooled: each window's 32 values of a channel
averaged (64 a window; 321 in all), so a phone's features carry the channel's mean, not each neuron's. The values are
log-compressed per neuron before the mean, so this is close to, not exactly, the log of the pooled count. The same
cap and ten folds by speaker, on the tuning half (``split.json``), for today's sheet and stage A's pick.

Wired: STANDALONE (order 0131's development diagnostic).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

__wiring__ = "STANDALONE"


def pooled(X: np.ndarray, n: int = 2048, per: int = 32) -> np.ndarray:
    win = (X.shape[1] - 1) // n
    parts = [X[:, w * n:(w + 1) * n].reshape(len(X), n // per, per).mean(2) for w in range(win)]
    return np.concatenate(parts + [X[:, -1:]], axis=1)


def task(job: tuple) -> tuple:
    import exp_0131_real_decode as D
    from exp_0131_decode_dev import FROZEN
    cache, run, only = job
    D.ONLY = set(only)
    d = D.load(pathlib.Path(cache) / run, D.GATE, ("a1",))
    i = D.capped(d["spk"])
    X = pooled(d["X"]["a1"][i])
    acc = float((D.folds(X, d["y"][i], d["spk"][i], FROZEN["C"]) == d["y"][i]).mean())
    return run, round(acc, 4), int(X.shape[1])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    only = json.loads((pathlib.Path(__file__).resolve().parent / "hearing_0131" / "split.json").read_text(
        encoding="utf-8"))["tuning_speakers"]
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    jobs = [(a.cache, r, only) for r in ("clean_off", "10_off", "clean_off_a1_02", "10_off_a1_02")]
    log = {"order": "0131", "what": "A1 pooled by channel (64 a window), tuning half", "runs": {}}
    from multiprocessing import get_context
    with get_context("spawn").Pool(3) as pool:
        for run, acc, dims in pool.imap_unordered(task, jobs):
            log["runs"][run] = {"a1_pooled": acc, "dims": dims}
            print(run, acc, dims, flush=True)
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
