"""Order 0131, section 11's stage B: the STG's grid on stage A's pick (A1 at 2% on speech), the tuning half.

    python validation/exp_0131_stage_b.py --dev <$CUBBY_SPEECH/dev_0131> --align <$CUBBY_SPEECH/align_0131>
        --rirs <SLR28> --fixture <pangram_phones.json> --work <$CUBBY_SPEECH/stage_b_0131> --out validation/logs/<x>.json

1. **A1 once:** each tuning utterance, clean and at 10 dB (the reflex off), through the cochlea, the nucleus and the
   sheet's A1 at stage A's offset; its spikes kept (packed) with its phones' manners.
2. **Each of the 12 points** (surround 0.5/1.0 × ON/OFF no/yes × depression (0.3, 400), (0.2, 125), (0.3, 125)):
   the STG's offsets set so 2% of each population fires a ms over twenty tuning utterances' clean A1 (seed 131); the
   STG layer on every kept A1; the frozen protocol's features; the spiking health on ten tuning utterances, clean
   (reported, not a pick criterion).
3. **The decoding** (the cap, ten folds by speaker) of the STG as read, and of the STG pooled (the sustained half by
   home channel, the onset half as one mean; reported beside). **The pick:** the highest mean of clean and 10 dB as
   read; within 0.5 points, the fewest changes from today.

Wired: STANDALONE (order 0131's development rework).
"""
from __future__ import annotations

import argparse
import itertools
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
DEPRESSION = ((0.3, 400.0), (0.2, 125.0), (0.3, 125.0))
POINTS = [{"surround": s, "onoff": o, "u": u, "recover_ms": r} for s, o, (u, r) in
          itertools.product((0.5, 1.0), (False, True), DEPRESSION)]


def changes(p: dict) -> int:
    return (p["surround"] != 0.5) + p["onoff"] + ((p["u"], p["recover_ms"]) != (0.3, 400.0))


def a1_task(job: dict) -> str:
    out = pathlib.Path(job["out"])
    if out.exists():
        return out.name
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import nucleus as Nu
    from cubbyllm.ear.cortex.cochlea import Cochlea
    import exp_0131_labels as L
    import exp_0131_noise as N
    import exp_0131_real as R
    sr, x = wavfile.read(job["wav"])
    x = x.astype(np.float64) / 32768.0
    ph = L.read(job["align"], job["lang"], job["manner"])["phones"]
    if job["cond"] != "clean":
        x = N.mix(x, job["noise"], float(job["cond"]), pathlib.Path(job["rirs"]))
    sh = R._sheet(job["a1_offset"])
    d = sh.drive(Nu.nucleus(Cochlea(seed=131)(x)))
    from cubbyllm.ear.cortex.sheet import _neurons
    a1 = _neurons(sh.a1_currents(d) + np.float32(sh.a1_offset)).astype(np.uint8)
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, a1=np.packbits(a1, axis=1), n=a1.shape[1], y=np.array([p["manner"] for p in ph]),
                        start=np.array([p["start"] for p in ph]), end=np.array([p["end"] for p in ph]))
    return out.name


def _a1(f) -> tuple[np.ndarray, list[dict], np.ndarray]:
    z = np.load(f)
    a1 = np.unpackbits(z["a1"], axis=1)[:, :int(z["n"])].astype(np.float32)
    return a1, [{"start": float(s), "end": float(e)} for s, e in zip(z["start"], z["end"])], z["y"]


def point_task(job: tuple) -> tuple:
    """One point: calibrate the STG on speech, run it on every kept A1, keep the features and the health."""
    i, p, files, calib, health_files, a1_offset, work = job
    out = pathlib.Path(work) / f"point_{i:02d}.npz"
    from cubbyllm.ear.cortex.sheet import Sheet
    from exp_0131_decode_dev import FROZEN, features
    sh = Sheet(surround=p["surround"], onoff=p["onoff"], u=p["u"], recover_ms=p["recover_ms"], a1_offset=a1_offset)
    if out.exists():
        return i, p, json.loads(str(np.load(out)["health"]))
    sh.calibrate_stg(np.concatenate([_a1(f)[0] for f in calib], axis=0))
    F, P, Y, K = [], [], [], []
    rates = []
    m = sh.stg - sh.n_on
    for f in files:
        a1, ph, y = _a1(f)
        stg = sh.stg_layer(a1)
        if f in health_files:
            rates.append(stg)
        if not len(ph):
            continue
        X = features(stg.T, ph, FROZEN, False)
        sus = np.stack([stg[:, sh.n_on:][:, sh.sus_home[:m] == c].mean(1) if (sh.sus_home[:m] == c).any()
                        else np.zeros(len(stg)) for c in range(64)], axis=1)
        pooled = np.concatenate([stg[:, :sh.n_on].mean(1, keepdims=True), sus], axis=1)
        F.append(X.astype(np.float32))
        P.append(features(pooled.T, ph, FROZEN, False).astype(np.float32))
        Y += list(y)
        K += [pathlib.Path(f).stem] * len(y)                          # cond__set__speaker__utt
    S_ = np.concatenate(rates, axis=0)
    r = S_.mean(0) * 1000.0

    def part(v):
        return {"mean_hz": round(float(v.mean()), 1), "p10_p90_hz": [round(float(np.percentile(v, 10)), 1),
                round(float(np.percentile(v, 90)), 1)], "over_150_pct": round(100 * float((v > 150).mean()), 1),
                "dead_pct": round(100 * float((v < 0.5).mean()), 1)}
    health = {"onset": part(r[:sh.n_on]), "sustained": part(r[sh.n_on:])}
    np.savez_compressed(out, X=np.concatenate(F), P=np.concatenate(P), y=np.array(Y), key=np.array(K),
                        health=json.dumps(health))
    return i, p, health


def decode_task(job: tuple) -> tuple:
    i, cond, which, work = job
    from exp_0131_decode_dev import FROZEN
    from exp_0131_real_decode import capped, folds
    z = np.load(pathlib.Path(work) / f"point_{i:02d}.npz")
    keys = z["key"]
    sel = np.array([k.startswith(cond + "__") for k in keys])
    spk = np.array([k.split("__")[1] + "/" + k.split("__")[2] for k in keys[sel]])
    y = z["y"][sel]
    c = capped(spk)
    return i, cond, which, round(float((folds(z[which][sel][c], y[c], spk[c], FROZEN["C"]) == y[c]).mean()), 4)


def main() -> None:
    import exp_0131_labels as L
    import exp_0131_real as R
    ap = argparse.ArgumentParser()
    for k in ("dev", "align", "rirs", "fixture", "work", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    work, dev, al = pathlib.Path(a.work), pathlib.Path(a.dev), pathlib.Path(a.align)
    offset = json.loads((HERE / "stage_a.json").read_text(encoding="utf-8"))["a1_offset_by_target"]["0.02"]
    tune = json.loads((HERE / "split_tuning.json").read_text(encoding="utf-8"))["items"]
    noise = json.loads((HERE / "noise.json").read_text(encoding="utf-8"))["items"]
    fx = json.loads(pathlib.Path(a.fixture).read_text(encoding="utf-8"))
    tables = {"en": L.manner_table("en", fx), "fr": L.manner_table("fr")}
    jobs = []
    for key in tune:
        s, spk, u = key.split("/")
        j = al / s / spk / f"{u}.json"
        if not j.exists():
            continue
        for c in ("clean", "10"):
            jobs.append({"wav": str(dev / f"{key}.wav"), "align": str(j), "lang": R.lang_of(s),
                         "manner": tables[R.lang_of(s)], "cond": c, "noise": noise.get(key), "rirs": a.rirs,
                         "a1_offset": offset, "out": str(work / "a1" / f"{c}__{s}__{spk}__{u}.npz")})
    jobs.sort(key=lambda d: -os.path.getsize(d["wav"]))
    from multiprocessing import get_context
    with get_context("spawn").Pool(min(a.workers, 6), maxtasksperchild=20) as pool:
        for n, name in enumerate(pool.imap_unordered(a1_task, jobs), 1):
            if n % 50 == 0:
                print("a1", n, len(jobs), flush=True)
    files = sorted(str(p) for p in (work / "a1").glob("*.npz"))
    clean = [f for f in files if pathlib.Path(f).name.startswith("clean__")]
    rng = random.Random(131)
    calib, health = sorted(rng.sample(clean, 20)), sorted(rng.sample(clean, 10))
    log = {"order": "0131", "stage": "B", "a1_offset": offset, "points": {}}
    out = pathlib.Path(a.out)
    with get_context("spawn").Pool(min(a.workers, 6)) as pool:
        for i, p, h in pool.imap_unordered(point_task, [(i, p, files, calib, health, offset, str(work))
                                                        for i, p in enumerate(POINTS)]):
            log["points"][str(i)] = {"point": p, "changes": changes(p), "health": h}
            print("point", i, p, json.dumps(h), flush=True)
            out.write_text(json.dumps(log, indent=1), encoding="utf-8")
        for i, cond, which, acc in pool.imap_unordered(decode_task, [(i, c, w, str(work)) for i in range(len(POINTS))
                                                                    for c in ("clean", "10") for w in ("X", "P")]):
            log["points"][str(i)][f"{cond}_{'stg' if which == 'X' else 'stg_pooled'}"] = acc
            print("decode", i, cond, which, acc, flush=True)
            out.write_text(json.dumps(log, indent=1), encoding="utf-8")
    ok = {k: v for k, v in log["points"].items() if "clean_stg" in v and "10_stg" in v}
    for v in ok.values():
        v["mean"] = round((v["clean_stg"] + v["10_stg"]) / 2, 4)
    best = max(v["mean"] for v in ok.values())
    near = [k for k, v in ok.items() if v["mean"] >= best - 0.005]
    log["pick"] = min(near, key=lambda k: (ok[k]["changes"], -ok[k]["mean"]))
    out.write_text(json.dumps(log, indent=1), encoding="utf-8")
    print("pick", log["pick"], json.dumps(ok[log["pick"]]), flush=True)


if __name__ == "__main__":
    main()
