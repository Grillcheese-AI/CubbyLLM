"""Order 0131, the second redo: where the information goes (question 4 to Cowork; nothing runs before the yes).

    python validation/exp_0131_stages.py --dev <$CUBBY_SPEECH/dev_0131> --align <$CUBBY_SPEECH/align_0131>
        --cache <$CUBBY_SPEECH/stages_0131> --fixture <pangram_phones.json> --out validation/logs/<x>.json

The gate's sets, clean, the reflex off: each utterance through the cochlea and the nucleus as the development read
ran them, and each phone's features under the frozen protocol (``FROZEN``) at every stage before A1:
- ``ihc``: the hair cell's output a channel, a ms's mean, in dB (no spikes);
- ``rate``: the nerve's fibres' rates summed a channel (the spike draw's expectation), as counts a ms;
- ``nerve``: the nerve's spikes counted a channel (after the draw);
- ``bushy`` and ``chopper``: the nucleus's cells, counted a ms.
The filterbank, A1 and the STG come from the development read's cache (``clean_off``). The same cap (100 phones a
speaker, seed 131) and the same ten folds by speaker. The first stage more than 3 points under the filterbank is where
the rework goes (the line written in the order before the run).

Wired: STANDALONE (order 0131's development diagnostic).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

__wiring__ = "STANDALONE"
FS, MS = 16000, 16
STAGES = ("ihc", "rate", "nerve", "bushy", "chopper")


def _per_ms(a: np.ndarray, T: int) -> np.ndarray:
    return a[:, :T * MS].reshape(a.shape[0], T, MS).astype(np.float64).mean(2)


def one(job: dict) -> str:
    out = pathlib.Path(job["out"])
    if out.exists():
        return f"cached {out.name}"
    from scipy.io import wavfile
    from cubbyllm.ear.cortex import nucleus as Nu
    from cubbyllm.ear.cortex.cochlea import Cochlea
    from exp_0131_decode_dev import FROZEN, features
    import exp_0131_labels as L
    t0 = time.perf_counter()
    sr, x = wavfile.read(job["wav"])
    x = x.astype(np.float64) / 32768.0
    ph = L.read(job["align"], job["lang"], job["manner"])["phones"]
    if job.get("cond", "clean") != "clean":                        # section 16: the room and the noise as the read
        import exp_0131_noise as N
        x = N.mix(x, job["noise"], float(job["cond"]), pathlib.Path(job["rirs"]))
    nerve = Cochlea(seed=131, population=job.get("population"))(x)          # section 17: more fibres
    nuc = Nu.nucleus(nerve)
    T, n = len(x) // MS, len(nerve["cf"])
    rate = Nu.per_channel(nerve["rate"], np.repeat(np.arange(n), nerve["rate"].shape[0] // n), n) / FS
    a = {"ihc": _per_ms(nerve["ihc"], T), "rate": _per_ms(rate, T) * MS, "nerve": _per_ms(nuc["counts"], T) * MS,
         "bushy": _per_ms(nuc["bushy"], T) * MS, "chopper": _per_ms(nuc["chopper"], T) * MS}
    F = {k: features(v, ph, FROZEN, k == "ihc").astype(np.float32) for k, v in a.items()} if ph else {}
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.npz")
    np.savez_compressed(tmp, y=np.array([p["manner"] for p in ph]), **F)
    os.replace(tmp, out)
    return f"done {out.name} {len(x) / FS:.1f}s in {time.perf_counter() - t0:.1f}s"


def main() -> None:
    import exp_0131_labels as L
    import exp_0131_real as R
    from exp_0131_real_decode import GATE, capped, folds
    from exp_0131_decode_dev import FROZEN
    ap = argparse.ArgumentParser()
    for k in ("dev", "align", "cache", "fixture", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--conds", default="clean", help="section 16: clean,10")
    ap.add_argument("--rirs", default="")
    ap.add_argument("--only", help="split.json: only its tuning speakers")
    ap.add_argument("--population", type=int, default=None, help="section 17: fibres a channel, as a population")
    a = ap.parse_args()
    fx = json.loads(pathlib.Path(a.fixture).read_text(encoding="utf-8"))
    tables = {"en": L.manner_table("en", fx), "fr": L.manner_table("fr")}
    dev, al, cache = pathlib.Path(a.dev), pathlib.Path(a.align), pathlib.Path(a.cache)
    keep = set(json.loads(pathlib.Path(a.only).read_text(encoding="utf-8"))["tuning_speakers"]) if a.only else None
    noise = json.loads((pathlib.Path(__file__).resolve().parent / "hearing_0131" / "noise.json").read_text(
        encoding="utf-8"))["items"]
    js = [{"wav": str(dev / s / spk / f"{u}.wav"), "align": str(al / s / spk / f"{u}.json"), "lang": R.lang_of(s),
           "manner": tables[R.lang_of(s)], "cond": c, "noise": noise.get(f"{s}/{spk}/{u}"), "rirs": a.rirs,
           "population": a.population,
           "out": str(cache / c / s / f"{spk}__{u}.npz")}
          for s, spk, u in R.items(dev, list(GATE)) if (al / s / spk / f"{u}.json").exists()
          and (keep is None or f"{s}/{spk}" in keep) for c in a.conds.split(",")]
    js.sort(key=lambda d: -os.path.getsize(d["wav"]))
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    from multiprocessing import get_context
    with get_context("spawn").Pool(min(a.workers, 6), maxtasksperchild=20) as pool:
        for i, line in enumerate(pool.imap_unordered(one, js), 1):
            print(f"{time.strftime('%H:%M:%S')} {i}/{len(js)} {line}", flush=True)
    log = {"order": "0131", "what": "manner at each stage before A1 (section 16), the reflex off", "runs": {}}
    for c in a.conds.split(","):
        X, y, spk = {k: [] for k in STAGES}, [], []
        for s in GATE:
            for f in sorted((cache / c / s).glob("*.npz")):
                z = np.load(f)
                if len(z["y"]):
                    for k in STAGES:
                        X[k].append(z[k])
                    y += list(z["y"])
                    spk += [f"{s}/{f.stem.split('__')[0]}"] * len(z["y"])
        y, spk = np.array(y), np.array(spk)
        i = capped(spk)
        run = {"phones": int(len(i)), "speakers": int(len(np.unique(spk)))}
        for k in STAGES:
            run[k] = round(float((folds(np.concatenate(X[k])[i], y[i], spk[i], FROZEN["C"]) == y[i]).mean()), 4)
            print(c, k, run[k], flush=True)
            log["runs"][c] = run
            pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main()
