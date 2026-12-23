"""Order 0131, the second redo: two diagnostics on the development read (no held set, no new audio for the first).

    python validation/exp_0131_diag.py --cache <$CUBBY_SPEECH/read_0131> --dev <$CUBBY_SPEECH/dev_0131>
        --out validation/logs/<x>.json

1. **The confusion by class:** the read's cached features (``FROZEN``), the same cap (100 phones a speaker, seed 131)
   and ten folds by speaker (``exp_0131_real_decode.folds``), for the filterbank, A1 and the STG, clean and at 10 dB
   (the reflex off). Each class's recall and F1, and the row-normalised confusion of A1 and of the STG minus the
   filterbank's (positive off the diagonal: more of that confusion than the filterbank makes).
2. **The spiking health:** ten development utterances (one from each of ten speakers, seed 131, the gate's sets),
   clean, through the cochlea, the nucleus and the sheet as the read ran them. For A1 and the STG: each neuron's mean
   rate, the share dead (< 0.5 a second), the share over 150 a second, the share of neurons firing a ms, and the
   share of ms where none fire.

Wired: STANDALONE (order 0131's development diagnostic).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

__wiring__ = "STANDALONE"
CLASSES = ("vowel", "stop", "fricative", "affricate", "nasal", "approximant")


def confusion_task(job: tuple) -> tuple:
    cache, run, stage = job
    from exp_0131_decode_dev import FROZEN
    from exp_0131_real_decode import GATE, capped, folds, load
    d = load(pathlib.Path(cache) / run, GATE, (stage,))
    i = capped(d["spk"])
    y = d["y"][i]
    pred = folds(d["X"][stage][i], y, d["spk"][i], FROZEN["C"])
    cm = np.zeros((len(CLASSES), len(CLASSES)))
    for t, p in zip(y, pred):
        cm[CLASSES.index(t), CLASSES.index(p)] += 1
    rows = cm.sum(1, keepdims=True)
    rec = np.diag(cm) / np.maximum(rows[:, 0], 1)
    prec = np.diag(cm) / np.maximum(cm.sum(0), 1)
    f1 = 2 * rec * prec / np.maximum(rec + prec, 1e-9)
    return run, stage, {"acc": round(float((pred == y).mean()), 4), "n": [int(v) for v in rows[:, 0]],
                        "recall": [round(float(v), 4) for v in rec], "f1": [round(float(v), 4) for v in f1],
                        "cm_rows": (100 * cm / np.maximum(rows, 1)).round(1).tolist()}


def health_task(wav: str) -> dict:
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import nucleus as Nu
    from cubbyllm.ear.cortex.cochlea import Cochlea
    import exp_0131_real as R
    sr, x = wavfile.read(wav)
    r = R._sheet()(Nu.nucleus(Cochlea(seed=131)(x.astype(np.float64) / 32768.0)))
    return {k: r[k].astype(np.uint8) for k in ("a1", "stg")}         # (ms, neurons)


def health(spikes: list[np.ndarray], n_on: int | None = None) -> dict:
    S = np.concatenate(spikes, axis=0).astype(np.float32)             # (ms, neurons)
    rate = S.mean(0) * 1000.0
    act = S.mean(1)

    def part(r):
        p10, p50, p90 = np.percentile(r, (10, 50, 90))
        return {"neurons": int(len(r)), "mean_hz": round(float(r.mean()), 2),
                "p10_p50_p90_hz": [round(float(p10), 2), round(float(p50), 2), round(float(p90), 2)],
                "dead_pct": round(100 * float((r < 0.5).mean()), 1), "over_150hz_pct": round(100 * float((r > 150).mean()), 1)}
    out = {"all": part(rate), "active_per_ms_pct": round(100 * float(act.mean()), 2),
           "silent_ms_pct": round(100 * float((act == 0).mean()), 1)}
    if n_on:
        out["onset"], out["sustained"] = part(rate[:n_on]), part(rate[n_on:])
    return out


def main() -> None:
    import exp_0131_real as R
    from exp_0131_real_decode import GATE
    ap = argparse.ArgumentParser()
    for k in ("cache", "dev", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    items = R.items(pathlib.Path(a.dev), list(GATE))
    by_spk = {}
    for s, spk, u in items:
        by_spk.setdefault(f"{s}/{spk}", []).append(str(pathlib.Path(a.dev) / s / spk / f"{u}.wav"))
    rng = random.Random(131)
    wavs = [rng.choice(sorted(by_spk[k])) for k in rng.sample(sorted(by_spk), 10)]
    jobs = [(a.cache, r, k) for r in ("clean_off", "10_off") for k in ("fb", "a1", "stg")]
    log = {"order": "0131", "what": "the development read's confusion by class, and the spiking health",
           "classes": list(CLASSES), "confusion": {}, "health_utterances": len(wavs)}
    from multiprocessing import get_context
    with get_context("spawn").Pool(min(a.workers, 6)) as pool:
        sp = pool.map(health_task, wavs)
        from cubbyllm.ear.cortex.sheet import Sheet
        log["health"] = {"a1": health([d["a1"] for d in sp]), "stg": health([d["stg"] for d in sp], Sheet().n_on)}
        print(json.dumps(log["health"]), flush=True)
        for run, stage, res in pool.imap_unordered(confusion_task, jobs):
            log["confusion"].setdefault(run, {})[stage] = res
            print(run, stage, res["acc"], res["recall"], flush=True)
            pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    for run, st in log["confusion"].items():
        fb = np.array(st["fb"]["cm_rows"])
        for k in ("a1", "stg"):
            st[f"{k}_minus_fb"] = (np.array(st[k]["cm_rows"]) - fb).round(1).tolist()
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
