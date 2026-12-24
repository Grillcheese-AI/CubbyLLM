"""Order 0131, section 14's stage C: a tonic stream in A1 (0, 8 or 16 of its 32 neurons a channel without the 300 ms
SST subtraction), under stage A's and stage B's picks, on the tuning half.

    python validation/exp_0131_stage_c.py --dev ... --align ... --rirs ... --fixture ... --work <$CUBBY_SPEECH/stage_c_0131>
        --stage-a-work <$CUBBY_SPEECH/stage_a_0131> --out validation/logs/<x>.json

At each point: A1's offset set again on speech (stage A's rule and calibration utterances: 2% a ms, 256 neurons by
seed 131); A1 read on the tuning half, clean and at 10 dB; the STG at stage B's pick (point 8), its offsets set on
speech; decoded as read and pooled; the steady classes' recall. tonic = 0 is stage B's pick itself, so it is taken
from stage B's run, not read again. The pick: the highest mean of clean and 10 dB as read; within 0.5 points, the
fewest tonic neurons.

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
TONIC = (8, 16)
CLASSES = ("vowel", "stop", "fricative", "affricate", "nasal", "approximant")


def currents_task(job: tuple) -> np.ndarray:
    wav, cols, tonic = job
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import nucleus as Nu
    from cubbyllm.ear.cortex.cochlea import Cochlea
    from cubbyllm.ear.cortex.sheet import Sheet
    sr, x = wavfile.read(wav)
    sh = Sheet(tonic=tonic)
    return sh.a1_currents(sh.drive(Nu.nucleus(Cochlea(seed=131)(x.astype(np.float64) / 32768.0))))[:, cols]


def a1_task(job: dict) -> str:
    """Stage B's A1 task with a tonic A1: the sheet at rest, A1's offset set to the speech one."""
    out = pathlib.Path(job["out"])
    if out.exists():
        return out.name
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import nucleus as Nu
    from cubbyllm.ear.cortex.cochlea import Cochlea
    from cubbyllm.ear.cortex.sheet import Sheet, _neurons
    import exp_0131_labels as L
    import exp_0131_noise as N
    sr, x = wavfile.read(job["wav"])
    x = x.astype(np.float64) / 32768.0
    ph = L.read(job["align"], job["lang"], job["manner"])["phones"]
    if job["cond"] != "clean":
        x = N.mix(x, job["noise"], float(job["cond"]), pathlib.Path(job["rirs"]))
    sh = Sheet(tonic=job["tonic"], a1_offset=job["a1_offset"])
    a1 = _neurons(sh.a1_currents(sh.drive(Nu.nucleus(Cochlea(seed=131)(x)))) + np.float32(sh.a1_offset)).astype(np.uint8)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, a1=np.packbits(a1, axis=1), n=a1.shape[1], y=np.array([p["manner"] for p in ph]),
                        start=np.array([p["start"] for p in ph]), end=np.array([p["end"] for p in ph]))
    return out.name


def classes_task(job: tuple) -> tuple:
    t, cond, path = job
    import exp_0131_real_decode as D
    from exp_0131_decode_dev import FROZEN
    z = np.load(path)
    sel = np.array([k.startswith(cond + "__") for k in z["key"]])
    spk = np.array([k.split("__")[1] + "/" + k.split("__")[2] for k in z["key"][sel]])
    y = z["y"][sel]
    c = D.capped(spk)
    pred = D.folds(z["X"][sel][c], y[c], spk[c], FROZEN["C"])
    return t, cond, {k: round(100 * float((pred[y[c] == k] == k).mean()), 1) for k in CLASSES}


def main() -> None:
    import exp_0131_labels as L
    import exp_0131_real as R
    import exp_0131_stage_b as B
    ap = argparse.ArgumentParser()
    for k in ("dev", "align", "rirs", "fixture", "work", "stage_a_work", "stage_b_work", "out"):
        ap.add_argument(f"--{k.replace('_', '-')}", dest=k, required=True)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    dev, al, work = pathlib.Path(a.dev), pathlib.Path(a.align), pathlib.Path(a.work)
    calib_wavs = [str(dev / (p.stem.replace("__", "/") + ".wav")) for p in sorted(pathlib.Path(a.stage_a_work).glob("*.npy"))]
    cols = np.sort(np.random.default_rng(131).choice(2048, 256, replace=False))
    tune = json.loads((HERE / "split_tuning.json").read_text(encoding="utf-8"))["items"]
    noise = json.loads((HERE / "noise.json").read_text(encoding="utf-8"))["items"]
    fx = json.loads(pathlib.Path(a.fixture).read_text(encoding="utf-8"))
    tables = {"en": L.manner_table("en", fx), "fr": L.manner_table("fr")}
    out = pathlib.Path(a.out)
    b_log = json.loads((pathlib.Path(__file__).resolve().parent / "logs" / "hearing_0131_stage_b_2026-12-23.json")
                       .read_text(encoding="utf-8"))
    p8 = b_log["points"]["8"]
    log = {"order": "0131", "stage": "C", "stg_point": B.POINTS[8],
           "points": {"0": {"tonic": 0, "a1_offset": b_log["a1_offset"], "clean_stg": p8["clean_stg"],
                            "10_stg": p8["10_stg"], "clean_stg_pooled": p8["clean_stg_pooled"],
                            "10_stg_pooled": p8["10_stg_pooled"], "health": p8["health"]}}}
    classes = json.loads((pathlib.Path(__file__).resolve().parent / "logs" /
                          "hearing_0131_stage_b_classes_2026-12-23.json").read_text(encoding="utf-8"))
    log["points"]["0"]["classes"] = {"clean": classes["stg8_clean"], "10": classes["stg8_10"]}
    from multiprocessing import get_context
    for t in TONIC:
        wt = work / f"t{t:02d}"
        with get_context("spawn").Pool(min(a.workers, 6)) as pool:
            X = np.concatenate(pool.map(currents_task, [(w, cols, t) for w in calib_wavs]), axis=0)
            from cubbyllm.ear.cortex.sheet import _bisect, _neurons
            off = round(float(_bisect(lambda v: float(_neurons(X + np.float32(v)).mean()), 20)), 5)  # REST = 2%
            del X
            print("tonic", t, "a1 offset", off, flush=True)
            jobs = []
            for key in tune:
                s, spk, u = key.split("/")
                j = al / s / spk / f"{u}.json"
                if j.exists():
                    for c in ("clean", "10"):
                        jobs.append({"wav": str(dev / f"{key}.wav"), "align": str(j), "lang": R.lang_of(s),
                                     "manner": tables[R.lang_of(s)], "cond": c, "noise": noise.get(key), "rirs": a.rirs,
                                     "tonic": t, "a1_offset": off, "out": str(wt / "a1" / f"{c}__{s}__{spk}__{u}.npz")})
            jobs.sort(key=lambda d: -os.path.getsize(d["wav"]))
            for n, _ in enumerate(pool.imap_unordered(a1_task, jobs), 1):
                if n % 100 == 0:
                    print("a1", t, n, len(jobs), flush=True)
            files = sorted(str(p) for p in (wt / "a1").glob("*.npz"))
            clean = [f for f in files if pathlib.Path(f).name.startswith("clean__")]
            rng = random.Random(131)
            calib, health = sorted(rng.sample(clean, 20)), sorted(rng.sample(clean, 10))
            _i, _p, h = B.point_task((8, B.POINTS[8], files, calib, health, off, str(wt)))
            cell = {"tonic": t, "a1_offset": off, "health": h}
            for i, cond, which, acc in pool.imap_unordered(B.decode_task, [(8, c, w, str(wt)) for c in ("clean", "10")
                                                                           for w in ("X", "P")]):
                cell[f"{cond}_{'stg' if which == 'X' else 'stg_pooled'}"] = acc
            cell["classes"] = {c: r for _t, c, r in pool.map(classes_task, [(t, c, str(wt / "point_08.npz"))
                                                                              for c in ("clean", "10")])}
            log["points"][str(t)] = cell
            print("tonic", t, json.dumps(cell), flush=True)
            out.write_text(json.dumps(log, indent=1), encoding="utf-8")
    for v in log["points"].values():
        v["mean"] = round((v["clean_stg"] + v["10_stg"]) / 2, 4)
    best = max(v["mean"] for v in log["points"].values())
    log["pick"] = min((k for k, v in log["points"].items() if v["mean"] >= best - 0.005), key=int)
    out.write_text(json.dumps(log, indent=1), encoding="utf-8")
    print("pick", log["pick"], json.dumps(log["points"][log["pick"]]), flush=True)


if __name__ == "__main__":
    main()
