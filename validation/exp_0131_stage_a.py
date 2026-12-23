"""Order 0131, section 11's stage A: the speakers split in two, and A1's gain set on speech (Nick's go, 2026-12-23).

    python validation/exp_0131_stage_a.py --dev <$CUBBY_SPEECH/dev_0131> --work <$CUBBY_SPEECH/stage_a_0131>

1. **The split** (``validation/hearing_0131/split.json``): the gate's 147 speakers, sorted, shuffled by seed 131; the
   first 74 are the tuning half, the other 73 the check half (read once, after the freeze). Each half lists its
   utterances, for ``exp_0131_real.py --only``.
2. **The calibration** (``validation/hearing_0131/stage_a.json``): one clean utterance a tuning speaker (seed 131)
   through the cochlea, the nucleus and the sheet's drive; A1's currents before the offset, for 256 of its 2,048
   neurons (seed 131; each neuron is stepped on its own, so a subset gives the share). For each target (2%, 3% and 5%
   of the neurons firing a ms over that speech), A1's offset is found by bisection, as ``Sheet.calibrate`` finds it on
   silence. The STG's offsets stay set at rest, by today's rule, on the A1 that each offset gives.

Wired: STANDALONE (order 0131's development rework).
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
HERE = pathlib.Path(__file__).resolve().parent / "hearing_0131"
TARGETS, SUBSET, SEED = (0.02, 0.03, 0.05), 256, 131


def split(dev: pathlib.Path) -> dict:
    import exp_0131_real as R
    from exp_0131_real_decode import GATE
    by = {}
    for s, spk, u in R.items(dev, list(GATE)):
        by.setdefault(f"{s}/{spk}", []).append(f"{s}/{spk}/{u}")
    keys = sorted(by)
    random.Random(SEED).shuffle(keys)
    tune, check = sorted(keys[:74]), sorted(keys[74:])
    out = {"order": "0131", "rule": "the gate's speakers sorted, shuffled by seed 131; the first 74 tune, the rest check",
           "tuning_speakers": tune, "check_speakers": check,
           "tuning": {"items": sorted(i for k in tune for i in by[k])},
           "check": {"items": sorted(i for k in check for i in by[k])}}
    (HERE / "split.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k in ("tuning", "check"):
        (HERE / f"split_{k}.json").write_text(json.dumps(out[k], indent=1), encoding="utf-8")
    return out


def currents(job: tuple) -> str:
    wav, out, cols = job
    if pathlib.Path(out).exists():
        return out
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import nucleus as Nu
    from cubbyllm.ear.cortex.cochlea import Cochlea
    from cubbyllm.ear.cortex.sheet import Sheet
    sr, x = wavfile.read(wav)
    sh = Sheet()
    cur = sh.a1_currents(sh.drive(Nu.nucleus(Cochlea(seed=131)(x.astype(np.float64) / 32768.0))))
    np.save(out, cur[:, cols].astype(np.float32))
    return out


def main() -> None:
    from cubbyllm.ear.cortex.sheet import _bisect, _neurons
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    dev, work = pathlib.Path(a.dev), pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    sp = split(dev)
    rng = random.Random(SEED)
    picks = [rng.choice(sorted(i for i in sp["tuning"]["items"] if i.startswith(k + "/"))) for k in sp["tuning_speakers"]]
    cols = np.sort(np.random.default_rng(SEED).choice(2048, SUBSET, replace=False))
    jobs = [(str(dev / f"{p}.wav"), str(work / (p.replace("/", "__") + ".npy")), cols) for p in picks]
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    from multiprocessing import get_context
    with get_context("spawn").Pool(min(a.workers, 6)) as pool:
        for i, f in enumerate(pool.imap_unordered(currents, jobs), 1):
            print(i, len(jobs), pathlib.Path(f).name, flush=True)
    X = np.concatenate([np.load(j[1]) for j in jobs], axis=0)
    offsets = {}
    from cubbyllm.ear.cortex import sheet as S
    for t in TARGETS:
        keep, S.REST = S.REST, t                         # _bisect aims at the module's REST share
        try:
            o = _bisect(lambda v: float(_neurons(X + np.float32(v)).mean()), 20)
        finally:
            S.REST = keep
        offsets[f"{t:.2f}"] = round(float(o), 5)
        print("target", t, "offset", offsets[f"{t:.2f}"], "share", round(float(_neurons(X + np.float32(o)).mean()), 4),
              flush=True)
    out = {"order": "0131", "stage": "A", "utterances": len(jobs), "minutes": round(X.shape[0] / 60000, 1),
           "neurons_sampled": SUBSET, "a1_offset_by_target": offsets}
    (HERE / "stage_a.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
