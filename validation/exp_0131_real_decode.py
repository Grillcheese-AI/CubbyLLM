"""Order 0131, the second redo: the development read's pooling and decoding (the gate, section 5 of the round).

    python validation/exp_0131_real_decode.py --cache <$CUBBY_SPEECH/read_0131> --out validation/logs/<x>.json

For each condition (clean, 20, 10, 5 dB) and the reflex off and on, from ``exp_0131_real.py``'s cache:
- **the gate's sets** (held out by speaker): LibriSpeech's two, MLS French's three, ElevenLabs' voices, Nick's takes as
  one speaker. Decoded together and by language.
- **WorldSpeech** (held out by sitting), reported beside the gate, not in it.
- **The decoding:** each phone's manner from the frozen protocol's features (``FROZEN``: three parts, 50 ms of context
  each side, the duration, C = 0.1) at the filterbank, A1 and the STG. At this size (as written in the order before
  the read): at most ``CAP`` phones a speaker, picked by a fixed seed, and ten folds by speaker (no speaker's phones
  are predicted by a model that saw that speaker).
- **The onsets:** the share hit in window B (the line) and in window A (beside it); **the steady vowels:** the octopus
  cells' spikes a second inside them.
- **The gate:** the STG above the filterbank on clean, and not below it at 10 dB (the reflex off: the cochlea as the
  held read had it). The reflex on against off is reported beside it.

Wired: STANDALONE (order 0131's development read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

__wiring__ = "STANDALONE"
CAP, FOLDS, SEED = 100, 10, 131
GATE = ("librispeech_dev-clean", "librispeech_dev-other", "mls_french_dev", "mls_french_test", "mls_french_9_hours",
        "elevenlabs", "nick")
BESIDE = ("worldspeech_fr_ca",)
FR = ("mls_french_dev", "mls_french_test", "mls_french_9_hours", "worldspeech_fr_ca")


ONLY: set | None = None                    # with --only: the speakers ("set/speaker") whose phones are read


def load(folder: pathlib.Path, sets: tuple, stages: tuple = ("fb", "a1", "stg")) -> dict:
    rows = {k: [] for k in stages}
    y, spk, lang, meas = [], [], [], {"onsets": 0, "hit_b": 0, "hit_a": 0, "steady_s": 0.0, "steady_spikes": 0,
                                       "spn_words": 0, "items": 0, "audio_s": 0.0}
    for s in sets:
        for f in sorted((folder / s).glob("*.npz")):
            z = np.load(f)
            speaker = f"{s}/{f.stem.split('__')[0]}"
            if ONLY is not None and speaker not in ONLY:
                continue
            for k in rows:
                if len(z["y"]):
                    rows[k].append(z[k])
            y += list(z["y"])
            spk += [speaker] * len(z["y"])
            lang += ["fr" if s in FR else "en"] * len(z["y"])
            for k in ("onsets", "hit_b", "hit_a"):
                meas[k] += int(z[k])
            meas["steady_s"] += float(z["steady_s"])
            meas["steady_spikes"] = meas["steady_spikes"] + z["steady_spikes"]
            meas["spn_words"] += int(z["spn"])
            meas["items"] += 1
            meas["audio_s"] += float(z["dur"])
    if not y:
        return {}
    return {"X": {k: np.concatenate(v) for k, v in rows.items()}, "y": np.array(y), "spk": np.array(spk),
            "lang": np.array(lang), "meas": meas}


def capped(spk: np.ndarray, cap: int = CAP, seed: int = SEED) -> np.ndarray:
    rng, keep = np.random.default_rng(seed), []
    for s in np.unique(spk):
        idx = np.flatnonzero(spk == s)
        keep.append(np.sort(rng.choice(idx, min(cap, len(idx)), replace=False)))
    return np.concatenate(keep)


def folds(X: np.ndarray, y: np.ndarray, groups: np.ndarray, C: float) -> np.ndarray:
    """Predictions, ten folds by group (speaker or sitting): logistic regression on standardised features."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    from sklearn.preprocessing import StandardScaler
    pred = np.empty(len(y), object)
    for tr, te in GroupKFold(n_splits=min(FOLDS, len(np.unique(groups)))).split(X, y, groups):
        sc = StandardScaler().fit(X[tr])
        pred[te] = LogisticRegression(C=C, max_iter=3000).fit(sc.transform(X[tr]), y[tr]).predict(sc.transform(X[te]))
    return pred


def decode(d: dict) -> dict:
    from exp_0131_decode_dev import FROZEN
    i = capped(d["spk"])
    y, spk, lang = d["y"][i], d["spk"][i], d["lang"][i]
    out = {"phones": int(len(i)), "speakers": int(len(np.unique(spk)))}
    for k, X in d["X"].items():
        ok = folds(X[i], y, spk, FROZEN["C"]) == y
        out[k] = round(float(ok.mean()), 4)
        out[f"{k}_by_lang"] = {g: round(float(ok[lang == g].mean()), 4) for g in np.unique(lang)}
    vals, cnt = np.unique(y, return_counts=True)
    out["majority"], out["chance"] = round(float(cnt.max() / len(y)), 4), round(1.0 / len(vals), 4)
    out["classes"] = {str(v): int(c) for v, c in zip(vals, cnt)}
    return out


def measures(m: dict) -> dict:
    st = np.asarray(m["steady_spikes"], float)
    return {"items": m["items"], "audio_min": round(m["audio_s"] / 60, 1), "onsets": m["onsets"],
            "onsets_b": round(m["hit_b"] / max(m["onsets"], 1), 4), "onsets_a": round(m["hit_a"] / max(m["onsets"], 1), 4),
            "steady_s": round(m["steady_s"], 1),
            "steady_rate_by_cell": [round(float(v) / max(m["steady_s"], 1e-9), 2) for v in np.atleast_1d(st)],
            "spn_words": m["spn_words"]}


def task(job: tuple) -> tuple:
    """One (run, sets, stage): loaded from the cache by the worker itself, decoded in ten folds."""
    global ONLY
    cache, run, name, stage, only = job
    ONLY = set(only) if only else None
    d = load(pathlib.Path(cache) / run, GATE if name == "gate" else BESIDE, (stage,))
    return (run, name, stage, decode(d), measures(d["meas"])) if d else (run, name, stage, None, None)


def main() -> None:
    import os
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--runs", default="", help="comma-separated runs (clean_off, 10_off, ...); all by default")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--stages", default="fb,stg,a1")
    ap.add_argument("--sets", default="gate,worldspeech")
    ap.add_argument("--only", help="a split file (validation/hearing_0131/split.json): only its speakers")
    ap.add_argument("--only-key", default="tuning_speakers")
    a = ap.parse_args()
    cache = pathlib.Path(a.cache)
    runs = a.runs.split(",") if a.runs else sorted(p.name for p in cache.iterdir() if p.is_dir())
    first = [r for r in ("clean_off", "10_off") if r in runs]                      # the gate's two first
    only = sorted(json.loads(pathlib.Path(a.only).read_text(encoding="utf-8"))[a.only_key]) if a.only else None
    jobs = [(str(cache), r, n, k, only) for r in first + [r for r in runs if r not in first]
            for n in a.sets.split(",") for k in a.stages.split(",")]
    out = pathlib.Path(a.out)
    log = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "order": "0131", "step": "1, second redo: the development read", "cap": CAP, "folds": FOLDS, "seed": SEED,
        "runs": {}}
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[k] = "1"
    from multiprocessing import get_context
    with get_context("spawn").Pool(min(a.workers, 6)) as pool:
        for run, name, stage, dec, meas in pool.imap_unordered(task, jobs):
            if dec is None:
                continue
            cell = log["runs"].setdefault(run, {}).setdefault(name, {"decoding": {}, "measures": meas})
            cell["decoding"].update(dec)
            print(run, name, stage, dec[stage], dec[f"{stage}_by_lang"], "majority", dec["majority"], flush=True)
            r = log["runs"]
            try:
                g0, g10 = r["clean_off"]["gate"]["decoding"], r["10_off"]["gate"]["decoding"]
                log["gate"] = {"clean_stg_over_fb": g0["stg"] > g0["fb"], "ten_db_stg_not_below_fb": g10["stg"] >= g10["fb"]}
                log["gate"]["met"] = all(log["gate"].values())
            except KeyError:
                pass
            out.write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps(log.get("gate")), flush=True)


if __name__ == "__main__":
    main()
