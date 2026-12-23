"""Order 0131, the second redo's check: the check half (73 speakers) read once at the frozen settings, and the gate.

    python validation/exp_0131_check.py --dev ... --align ... --rirs ... --fixture ... --work <$CUBBY_SPEECH/check_0131>
        --cache <$CUBBY_SPEECH/read_0131> --out validation/logs/<x>.json

The settings come from ``validation/hearing_0131/frozen_redo2.json``; nothing is set on the check half. Each check
utterance, clean and at 10 dB (the reflex off): A1 at the frozen offset, the STG at the frozen settings and offsets,
the frozen protocol's features. The filterbank's features are the development read's cache (the same audio). Decoded
with the cap and ten folds by speaker within the check half. **The gate:** the STG above the filterbank clean, and not
under it at 10 dB. A1 pooled and the STG pooled are reported beside.

Wired: STANDALONE (order 0131's check read).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

__wiring__ = "STANDALONE"
HERE = pathlib.Path(__file__).resolve().parent / "hearing_0131"


def stg_task(job: tuple) -> tuple:
    f, fz = job
    from cubbyllm.ear.cortex.sheet import Sheet
    from exp_0131_decode_dev import FROZEN, features
    from exp_0131_pooled import pooled
    import exp_0131_stage_b as B
    s = fz["sheet"]
    sh = Sheet(surround=s["surround"], onoff=s["onoff"], u=s["u"], recover_ms=s["recover_ms"], tonic=s["tonic"],
               a1_offset=s["a1_offset"])
    sh.stg_offset, sh.sus_offset = s["stg_offset"], s["sus_offset"]
    a1, ph, y = B._a1(f)
    if not len(ph):
        return pathlib.Path(f).stem, None
    stg = sh.stg_layer(a1)
    return pathlib.Path(f).stem, {"stg": features(stg.T, ph, FROZEN, False).astype(np.float32),
                                  "a1p": pooled(features(a1.T, ph, FROZEN, False)).astype(np.float32), "y": y,
                                  "rate": float(stg.mean() * 1000)}


def acc_task(job: tuple) -> tuple:
    name, X, y, spk = job
    import exp_0131_real_decode as D
    from exp_0131_decode_dev import FROZEN
    c = D.capped(spk)
    return name, round(float((D.folds(X[c], y[c], spk[c], FROZEN["C"]) == y[c]).mean()), 4)


def main() -> None:
    import exp_0131_labels as L
    import exp_0131_real as R
    import exp_0131_real_decode as D
    import exp_0131_stage_b as B
    ap = argparse.ArgumentParser()
    for k in ("dev", "align", "rirs", "fixture", "work", "cache", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    fz = json.loads((HERE / "frozen_redo2.json").read_text(encoding="utf-8"))
    split = json.loads((HERE / "split.json").read_text(encoding="utf-8"))
    noise = json.loads((HERE / "noise.json").read_text(encoding="utf-8"))["items"]
    fx = json.loads(pathlib.Path(a.fixture).read_text(encoding="utf-8"))
    tables = {"en": L.manner_table("en", fx), "fr": L.manner_table("fr")}
    dev, al, work = pathlib.Path(a.dev), pathlib.Path(a.align), pathlib.Path(a.work)
    jobs = []
    for key in split["check"]["items"]:
        s, spk, u = key.split("/")
        j = al / s / spk / f"{u}.json"
        if j.exists():
            for c in ("clean", "10"):
                jobs.append({"wav": str(dev / f"{key}.wav"), "align": str(j), "lang": R.lang_of(s),
                             "manner": tables[R.lang_of(s)], "cond": c, "noise": noise.get(key), "rirs": a.rirs,
                             "a1_offset": fz["sheet"]["a1_offset"], "out": str(work / "a1" / f"{c}__{s}__{spk}__{u}.npz")})
    jobs.sort(key=lambda d: -os.path.getsize(d["wav"]))
    log = {"order": "0131", "what": "the check half, read once at the frozen settings", "frozen": fz["sheet"],
           "speakers": len(split["check_speakers"]), "runs": {}}
    from multiprocessing import get_context
    with get_context("spawn").Pool(min(a.workers, 6), maxtasksperchild=20) as pool:
        for n, _ in enumerate(pool.imap_unordered(B.a1_task, jobs), 1):
            if n % 100 == 0:
                print("a1", n, len(jobs), flush=True)
        files = sorted(str(p) for p in (work / "a1").glob("*.npz"))
        got = dict(pool.imap_unordered(stg_task, [(f, fz) for f in files]))
        acc_jobs = []
        for cond in ("clean", "10"):
            keys = [k for k in sorted(got) if k.startswith(cond + "__") and got[k] is not None]
            spk = np.concatenate([[k.split("__")[1] + "/" + k.split("__")[2]] * len(got[k]["y"]) for k in keys])
            y = np.concatenate([got[k]["y"] for k in keys])
            for which in ("stg", "a1p"):
                acc_jobs.append((f"{cond}_{which}", np.concatenate([got[k][which] for k in keys]), y, spk))
            D.ONLY = set(split["check_speakers"])
            d = D.load(pathlib.Path(a.cache) / f"{cond}_off", D.GATE, ("fb",))
            acc_jobs.append((f"{cond}_fb", d["X"]["fb"], d["y"], d["spk"]))
            log["runs"][cond] = {"stg_rate_hz": round(float(np.mean([got[k]["rate"] for k in keys])), 1),
                                 "utterances": len(keys)}
        for name, acc in pool.imap_unordered(acc_task, acc_jobs):
            cond, which = name.split("_", 1)
            log["runs"][cond][which] = acc
            print(name, acc, flush=True)
    r = log["runs"]
    log["gate"] = {"clean_stg_over_fb": r["clean"]["stg"] > r["clean"]["fb"],
                   "ten_db_stg_not_below_fb": r["10"]["stg"] >= r["10"]["fb"]}
    log["gate"]["met"] = all(log["gate"].values())
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps(log["gate"]), flush=True)


if __name__ == "__main__":
    main()
