"""Order 0131, section 18: the nucleus's grid on the fibre pick's nerve, the tuning half, clean and at 10 dB.

    python validation/exp_0131_nucleus.py --population N --dev ... --align ... --rirs ... --fixture ...
        --cache <$CUBBY_SPEECH/nucleus_0131> --out validation/logs/<x>.json

1. **The rules, set on clean tuning speech** (ten tuning utterances, seed 131): the divisive sidebands' g, so the
   choppers' mean positive drive equals the subtractive one's; the low bushy cells' threshold, so their mean rate in the
   channels under 2 kHz equals today's bushy cells' rate there on today's nerve.
2. **Each utterance once:** the nerve at the pick, then both bushy variants (today's; under 2 kHz at the set threshold)
   and the four chopper variants (subtractive or divisive, one or three gains), each one's frozen-protocol features.
3. **The 8 points** (bushy variant x chopper variant) decoded together, each population alone beside; the spiking
   health of each variant on ten tuning utterances, clean. The pick by the mean of clean and 10 dB together.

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
FS, MS, LOW_HZ = 16000, 16, 2000.0
HERE = pathlib.Path(__file__).resolve().parent / "hearing_0131"
CHOP = {"c_sub1": (None, (1.0,)), "c_sub3": (None, (0.5, 1.0, 2.0)), "c_div1": ("g", (1.0,)), "c_div3": ("g", (0.5, 1.0, 2.0))}


def _counts(wav: str, population: int | None, job: dict | None = None):
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import nucleus as Nu
    from cubbyllm.ear.cortex.cochlea import Cochlea
    sr, x = wavfile.read(wav)
    x = x.astype(np.float64) / 32768.0
    if job and job["cond"] != "clean":
        import exp_0131_noise as N
        x = N.mix(x, job["noise"], float(job["cond"]), pathlib.Path(job["rirs"]))
    nerve = Cochlea(seed=131, population=population)(x)
    c = Nu.per_channel(nerve["spikes"], nerve["channel"], len(nerve["cf"]))
    return c * np.float32(nerve.get("scale", 1.0)), np.asarray(nerve["cf"]), len(x)


def calib_task(job: tuple) -> dict:
    wav, population = job
    from cubbyllm.ear.cortex import nucleus as Nu
    today, cf, _n = _counts(wav, None)
    pick, _cf, _n = _counts(wav, population)
    ex = pick - np.float32(Nu.spont_rate() / FS)
    sb = Nu.sidebands(ex)
    low = cf < LOW_HZ
    return {"ex": ex, "sb": sb, "low": pick[low], "today_low_rate": float(Nu.bushy(today[low]).mean())}


def _bisect(f, lo: float, hi: float, iters: int = 30) -> float:
    for _ in range(iters):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > 0 else (lo, mid)
    return (lo + hi) / 2


def item_task(job: dict) -> str:
    out = pathlib.Path(job["out"])
    if out.exists():
        return out.name
    from cubbyllm.ear.cortex import nucleus as Nu
    from exp_0131_decode_dev import FROZEN, features
    import exp_0131_labels as L
    counts, cf, n = _counts(job["wav"], job["population"], job)
    ph = L.read(job["align"], job["lang"], job["manner"])["phones"]
    T = n // MS
    per_ms = lambda a: a[:, :T * MS].reshape(a.shape[0], T, MS).astype(np.float64).mean(2) * MS
    low = cf < LOW_HZ
    cells = {"b_today": Nu.bushy(counts), "b_low": Nu.bushy(counts[low], threshold=job["bushy_threshold"])}
    for k, (div, gains) in CHOP.items():
        ch = [Nu.chopper(counts, gain=0.75 * g, divisive=job["g"] if div else None) for g in gains]
        cells[k] = np.concatenate(ch, axis=0)
    F = {k: features(per_ms(v), ph, FROZEN, False).astype(np.float32) for k, v in cells.items()} if ph else {}
    rates = {k: (v.mean(1) * FS).astype(np.float32) for k, v in cells.items()}
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out.with_suffix(".tmp.npz"), y=np.array([p["manner"] for p in ph]), **F,
                        **{f"rate_{k}": v for k, v in rates.items()})
    os.replace(out.with_suffix(".tmp.npz"), out)
    return out.name


def acc_task(job: tuple) -> tuple:
    name, X, y, spk = job
    import exp_0131_real_decode as D
    from exp_0131_decode_dev import FROZEN
    c = D.capped(spk)
    return name, round(float((D.folds(X[c], y[c], spk[c], FROZEN["C"]) == y[c]).mean()), 4)


def main() -> None:
    import exp_0131_labels as L
    import exp_0131_real as R
    ap = argparse.ArgumentParser()
    for k in ("dev", "align", "rirs", "fixture", "cache", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--population", type=int, default=None)
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    dev, al, cache = pathlib.Path(a.dev), pathlib.Path(a.align), pathlib.Path(a.cache)
    tune = json.loads((HERE / "split_tuning.json").read_text(encoding="utf-8"))["items"]
    noise = json.loads((HERE / "noise.json").read_text(encoding="utf-8"))["items"]
    fx = json.loads(pathlib.Path(a.fixture).read_text(encoding="utf-8"))
    tables = {"en": L.manner_table("en", fx), "fr": L.manner_table("fr")}
    keys = [k for k in tune if (al / f"{k}.json").exists()]
    rng = random.Random(131)
    calib, health = sorted(rng.sample(keys, 10)), set(rng.sample(keys, 10))
    from multiprocessing import get_context
    log = {"order": "0131", "section": 18, "population": a.population, "points": {}}
    with get_context("spawn").Pool(min(a.workers, 6), maxtasksperchild=20) as pool:
        cal = pool.map(calib_task, [(str(dev / f"{k}.wav"), a.population) for k in calib])
        from cubbyllm.ear.cortex import nucleus as Nu
        ex, sb = np.concatenate([c["ex"] for c in cal], 1), np.concatenate([c["sb"] for c in cal], 1)
        m_sub = float(np.maximum((ex - 0.5 * sb) * 0.75, 0).mean())    # the positive drive: what the integrator sees
        g = _bisect(lambda v: float(np.maximum(ex / (1 + v * np.maximum(sb, 0)) * 0.75, 0).mean()) - m_sub, 0.0, 200.0)
        lowc = np.concatenate([c["low"] for c in cal], 1)
        w = np.array([c["low"].shape[1] for c in cal], float)
        target = float(np.average([c["today_low_rate"] for c in cal], weights=w))
        thr = _bisect(lambda v: float(Nu.bushy(lowc, threshold=v).mean()) - target, 0.05, 3.0, 16)
        del ex, sb, lowc
        log["rules"] = {"divisive_g": round(g, 5), "subtractive_mean_drive": m_sub,
                        "bushy_low_threshold": round(thr, 5), "bushy_low_target_per_sample": target}
        print("rules", json.dumps(log["rules"]), flush=True)
        jobs = [{"wav": str(dev / f"{k}.wav"), "align": str(al / f"{k}.json"), "lang": R.lang_of(k.split("/")[0]),
                 "manner": tables[R.lang_of(k.split("/")[0])], "cond": c, "noise": noise.get(k), "rirs": a.rirs,
                 "population": a.population, "g": g, "bushy_threshold": thr,
                 "out": str(cache / c / (k.replace("/", "__") + ".npz"))} for k in keys for c in ("clean", "10")]
        jobs.sort(key=lambda d: -os.path.getsize(d["wav"]))
        for n, _ in enumerate(pool.imap_unordered(item_task, jobs), 1):
            if n % 100 == 0:
                print("items", n, len(jobs), flush=True)
        acc_jobs, data = [], {}
        for c in ("clean", "10"):
            fs = sorted((cache / c).glob("*.npz"))
            zs = [(f, np.load(f)) for f in fs]
            zs = [(f, z) for f, z in zs if len(z["y"])]
            y = np.concatenate([z["y"] for _f, z in zs])
            spk = np.concatenate([[f.stem.split("__")[0] + "/" + f.stem.split("__")[1]] * len(z["y"]) for f, z in zs])
            col = {k: np.concatenate([z[k] for _f, z in zs]) for k in ("b_today", "b_low", *CHOP)}
            for b, ch in itertools.product(("b_today", "b_low"), CHOP):
                acc_jobs.append((f"{c}|{b}+{ch}", np.concatenate([col[b], col[ch]], 1), y, spk))
            for k in col:
                acc_jobs.append((f"{c}|{k}", col[k], y, spk))
            if c == "clean":
                hz = [(f, z) for f, z in zs if f.stem.replace("__", "/") in health]
                for k in col:
                    r = np.concatenate([z[f"rate_{k}"] for _f, z in hz])
                    data[k] = {"mean_hz": round(float(r.mean()), 1), "dead_pct": round(100 * float((r < 0.5).mean()), 1),
                               "over_150_pct": round(100 * float((r > 150).mean()), 1)}
        log["health"] = data
        for name, acc in pool.imap_unordered(acc_task, acc_jobs):
            c, k = name.split("|")
            log["points"].setdefault(k, {})[c] = acc
            print(name, acc, flush=True)
            pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    pts = {k: v for k, v in log["points"].items() if "+" in k and "clean" in v and "10" in v}
    for v in pts.values():
        v["mean"] = round((v["clean"] + v["10"]) / 2, 4)
    changes = lambda k: (k.startswith("b_low")) + ("div" in k) + k.endswith("3")
    best = max(v["mean"] for v in pts.values())
    log["pick"] = min((k for k, v in pts.items() if v["mean"] >= best - 0.005), key=lambda k: (changes(k), -pts[k]["mean"]))
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    print("pick", log["pick"], json.dumps(pts[log["pick"]]), flush=True)


if __name__ == "__main__":
    main()
