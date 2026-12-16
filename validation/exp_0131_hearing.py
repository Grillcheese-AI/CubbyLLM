"""Order 0131, step 1's read (H-S18): the hearing cortex on the pangram's readings, against the lines in the order.

    python validation/exp_0131_hearing.py --store <the ear store's pangram_0131 folder> --out validation/logs/x.json

The readings are the manifest's originals (the "cat" variants wait for step 2), decoded to 16 kHz mono; their word
times are ElevenLabs' own (the manifest), each word's phones split evenly (approximate). Nothing of the audio is
kept: the log holds numbers only.

In order:
1. **The synthetic sounds** the nucleus was set on (onsets hit, octopus rate in steady sounds, spikes in silence).
2. **At rest:** A1 and STG calibrated on 2 s of silence; then another 2 s of silence (the nerve's next seed): the
   share of each, and the neurons firing on more than half the milliseconds (saturated). Line: 1% to 4%, none.
3. **Determinism:** the first reading twice; every spike equal (here on the CPU; the card's run is its own).
4. **Each reading:** onsets (line: >= 80% with an octopus spike within 10 ms), the octopus rate in steady vowels
   (line: <= 10 a second, each cell, pooled over the readings), the nerve's vector strength in voiced frames (line:
   the median over channels under 2 kHz >= 0.3 against the pitch, over 4 kHz <= 0.1; the fine structure reported),
   the STG's bursts (line: one within -50 ms to +150 ms of "That" and of "Look" in every reading; other words
   reported), and the reported reads (choppers against the spectrum, PV+ latencies, /d/ and /b/).
5. **Decoding** each phone's manner from the STG's counts, one speaker held out at a time (logistic regression,
   C = 0.1 fixed before any fit). Line: >= 50% right. The same on A1 and on the filterbank, reported; the majority
   class reported beside chance.

With ``--redo`` (step 1's redo): the phones by the readings' character times, the locking lines against the nearest
harmonic, the sheet's STG with its two populations, and the decoding under the frozen protocol
(``exp_0131_decode_dev.FROZEN``). Without it, step 1's read as it ran (``Sheet(onset=1.0)``).

With ``--redo --held`` (the held read, once): Nick's takes (``nick_take*.wav``, labelled by their frozen
``.chars.json``, ElevenLabs' forced alignment) are read beside the 14 development readings. The lines are read on
his takes alone; the decoding is fitted on the 7 ElevenLabs voices and tested on his takes (``decode_held``), under
the frozen protocol. The log keeps each alignment's SHA-256, so the labels read are the ones frozen.

Wired: STANDALONE (order 0131's read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from cubbyllm.ear.cortex import nucleus as Nu                          # noqa: E402
from cubbyllm.ear.cortex.cochlea import Cochlea                        # noqa: E402
from cubbyllm.ear.cortex.sheet import REST, Sheet                      # noqa: E402
import exp_0131_measures as M                                          # noqa: E402

__wiring__ = "STANDALONE"
FS = M.FS


def run(x: np.ndarray, sheet: Sheet, seed: int = 131) -> dict:
    nerve = Cochlea(seed=seed)(x)
    nuc = Nu.nucleus(nerve)
    return {"nerve": nerve, "nuc": nuc, **sheet(nuc)}


def synthetic_read() -> dict:
    x, on, st = M.synthetic()
    nuc = Nu.nucleus(Cochlea()(x))
    oc = nuc["octopus"]
    out = {"onsets": len(on), "cells": []}
    for k in range(oc.shape[0]):
        ts = np.flatnonzero(oc[k]) / FS
        out["cells"].append({"hit": int(sum(any(abs(s - o) <= 0.010 for s in ts) for o in on)),
                             "steady_rate": round(sum(sum(a <= s < b for s in ts) for a, b in st) / sum(b - a for a, b in st), 2),
                             "silence_spikes": int(sum(s < on[0] - 0.01 for s in ts)), "spikes": int(len(ts))})
    return out


def at_rest(sheet: Sheet) -> dict:
    sil = np.zeros(2 * FS)
    got = sheet.calibrate(Nu.nucleus(Cochlea()(sil)))
    r = run(sil, sheet, seed=132)
    sat = {k: int((r[k].mean(0) > 0.5).sum()) for k in ("a1", "stg")}
    share = {k: round(float(r[k].mean()), 4) for k in ("a1", "stg")}
    return {"calibrated": [round(g, 4) for g in got],
            "offsets": [round(sheet.a1_offset, 4), round(sheet.stg_offset, 4), round(sheet.sus_offset, 4)],
            "share": share, "saturated": sat, "nerve_rate": round(float(r["nerve"]["spikes"].mean() * FS), 2),
            "line": all(0.01 <= v <= 0.04 for v in share.values()) and not any(sat.values())}


def reading(x: np.ndarray, words: list[dict], ph: list[dict], sheet: Sheet, protocol: dict | None = None
            ) -> tuple[dict, dict]:
    t0 = time.perf_counter()
    r = run(x, sheet)
    secs = time.perf_counter() - t0
    nerve, nuc = r["nerve"], r["nuc"]
    times, f0 = M.pitch(x)
    vs = M.vector_strength(nerve["spikes"], nerve["channel"], nerve["cf"], times, f0)
    cf = nerve["cf"]
    on = M.onsets(x)
    oc = nuc["octopus"]
    ots = [np.flatnonzero(oc[k]) / FS for k in range(oc.shape[0])]
    hit = sum(any(np.any(np.abs(ts - o) <= 0.010) for ts in ots) for o in on)
    st = M.steady(x, times, f0)
    st_secs = sum(b - a for a, b in st)
    st_spikes = [int(sum(((ts >= a) & (ts < b)).sum() for a, b in st)) for ts in ots]
    T = r["stg"].shape[0] // 10

    def burst_at(stg):
        bb = np.array(M.bursts(stg[:T * 10].reshape(T, 10, -1).mean((1, 2)), REST)) / 100.0
        return [bool(np.any((bb >= w["start"] - 0.05) & (bb <= w["start"] + 0.15))) for w in words]
    # the redo reads the phrase line on the onset population (Nick, 2026-12-14); the layer's is reported beside it
    at = burst_at(r["stg"][:, :sheet.n_on] if protocol is not None else r["stg"])
    at_layer = burst_at(r["stg"]) if protocol is not None else at
    look = [i for i, w in enumerate(words) if w["text"].strip(",.").lower() == "look"][0]
    feats = {k: [] for k in ("stg", "a1", "fb")}
    bm2 = r["nerve"]["bm"].astype(np.float64) ** 2
    for p in ph if protocol is None else ():
        a, b = int(p["start"] * 1000), max(int(p["start"] * 1000) + 1, int(p["end"] * 1000))
        dur = (b - a) / 1000.0
        feats["stg"].append(r["stg"][a:b].sum(0) / dur)
        feats["a1"].append(r["a1"][a:b].sum(0) / dur)
        feats["fb"].append(10 * np.log10(bm2[:, a * 16:b * 16].mean(1) + 1e-12))
    if protocol is not None:                             # the redo: the frozen protocol (exp_0131_decode_dev)
        from exp_0131_decode_dev import features
        T = r["stg"].shape[0]
        fbm = bm2[:, :T * 16].reshape(bm2.shape[0], T, 16).mean(2)
        feats = {"stg": features(r["stg"].T, ph, protocol, False), "a1": features(r["a1"].T, ph, protocol, False),
                 "fb": features(fbm, ph, protocol, True)}
    ch = Nu.per_channel(nuc["chopper"], np.arange(nuc["chopper"].shape[0]), nuc["chopper"].shape[0])
    cors = []
    for t, f in zip(times, f0):
        if f > 0:
            a, b = int(t * FS), int((t + 0.04) * FS)
            prof, spec = ch[:, a:b].sum(1), 10 * np.log10(bm2[:, a:b].mean(1) + 1e-12)
            if prof.std() > 0:
                cors.append(float(np.corrcoef(prof, spec)[0, 1]))
    pv = r["pv"].sum(0)
    lat = [int(np.argmax(pv[int(o * 1000):int(o * 1000) + 50])) for o in on if int(o * 1000) + 50 <= len(pv)]
    rep = {"secs": round(secs, 1), "duration": round(len(x) / FS, 2), "voiced_frames": int((f0 > 0).sum()),
           "vs_pitch_under_2k": round(float(np.median(vs["pitch"][cf < 2000])), 3),
           "vs_pitch_over_4k": round(float(np.median(vs["pitch"][cf > 4000])), 3),
           "vs_fine_under_2k": round(float(np.median(vs["fine"][cf < 2000])), 3),
           "vs_fine_over_4k": round(float(np.median(vs["fine"][cf > 4000])), 3),
           "vs_pitch_by_channel": [round(float(v), 3) for v in vs["pitch"]],
           "vs_fine_by_channel": [round(float(v), 3) for v in vs["fine"]],
           "onsets": len(on), "onsets_hit": int(hit), "steady_s": round(st_secs, 3), "steady_spikes": st_spikes,
           "burst_that": at[0], "burst_look": at[look], "burst_other_words": round(float(np.mean([v for i, v in enumerate(at) if i not in (0, look)])), 3),
           "burst_layer_that_look": [at_layer[0], at_layer[look]],
           "stg_share": round(float(r["stg"].mean()), 4), "a1_share": round(float(r["a1"].mean()), 4),
           "chopper_spectrum_r": round(float(np.mean(cors)), 3) if cors else None,
           "pv_onset_latency_ms": round(float(np.median(lat)), 1) if lat else None}
    return rep, {k: np.asarray(v, np.float32) for k, v in feats.items()}


def decode_frozen(F: dict, y: np.ndarray, spk: np.ndarray) -> dict:
    """The redo's decoding: the frozen protocol's features, its C, one speaker held out at a time."""
    from exp_0131_decode_dev import FROZEN, loso
    out = {k: loso(X, y, spk, FROZEN["C"])[0] for k, X in F.items()}
    vals, cnt = np.unique(y, return_counts=True)
    return {**out, "majority": round(float(cnt.max() / len(y)), 4), "chance": round(1.0 / len(vals), 4),
            "protocol": FROZEN}


def decode_held(F: dict, y: np.ndarray, spk: np.ndarray, take: np.ndarray) -> dict:
    """The held read's decoding: the frozen protocol fitted on the ElevenLabs voices only, tested on Nick's takes."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from exp_0131_decode_dev import FROZEN
    tr, te = spk != "nick", spk == "nick"
    out = {}
    for k, X in F.items():
        sc = StandardScaler().fit(X[tr])
        ok = LogisticRegression(C=FROZEN["C"], max_iter=3000).fit(sc.transform(X[tr]), y[tr]).predict(
            sc.transform(X[te])) == y[te]
        out[k] = round(float(ok.mean()), 4)
        out[f"{k}_by_take"] = {t: round(float(ok[take[te] == t].mean()), 4) for t in np.unique(take[te])}
    vals, cnt = np.unique(y[te], return_counts=True)
    return {**out, "majority": round(float(cnt.max() / te.sum()), 4), "chance": round(1.0 / len(np.unique(y)), 4),
            "fitted_on_phones": int(tr.sum()), "tested_on_phones": int(te.sum()), "protocol": FROZEN}


def decode_manner(F: dict, y: np.ndarray, spk: np.ndarray) -> dict:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    out = {}
    for k, X in F.items():
        X = X if k.startswith("fb") else np.log1p(np.maximum(X, 0))     # counts are logged; the filterbank is in dB
        pred = np.empty(len(y), object)
        for s in np.unique(spk):
            tr, te = spk != s, spk == s
            sc = StandardScaler().fit(X[tr])
            m = LogisticRegression(C=0.1, max_iter=3000).fit(sc.transform(X[tr]), y[tr])
            pred[te] = m.predict(sc.transform(X[te]))
        out[k] = round(float((pred == y).mean()), 4)
    vals, cnt = np.unique(y, return_counts=True)
    out["majority"] = round(float(cnt.max() / len(y)), 4)
    out["chance"] = round(1.0 / len(vals), 4)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--redo", action="store_true", help="step 1's redo: words and phones by each reading's character "
                    "times (<file>.chars.json, letter map), and the locking lines against the nearest harmonic (amended)")
    ap.add_argument("--held", action="store_true", help="the held read, once (with --redo): Nick's takes beside the "
                    "development readings; lines on his takes, the decoder fitted on the ElevenLabs voices")
    a = ap.parse_args()
    if a.held and not a.redo:
        ap.error("--held reads under the redo's frozen protocol: give --redo too")
    store = pathlib.Path(a.store)
    held = sorted(store.glob("nick_take*.wav")) if a.held else []
    man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
    fx = json.loads((store / "pangram_phones.json").read_text(encoding="utf-8"))
    reads = [r for r in man["readings"] if r.get("variant") == "original"]
    log = {"order": "0131", "step": "1, redo" if a.redo else 1, "hypothesis": "H-S18", "readings": len(reads),
           "labels": "character times (letter map)" if a.redo else "word times, phones split evenly",
           "locking_against": "the nearest harmonic" if a.redo else "the pitch", "synthetic": synthetic_read()}
    print("synthetic", log["synthetic"], flush=True)
    sheet = Sheet() if a.redo else Sheet(onset=1.0)       # step 1's read: its STG, the one population
    frozen = None
    if a.redo:
        from exp_0131_decode_dev import FROZEN as frozen
    log["rest"] = at_rest(sheet)
    print("rest", log["rest"], flush=True)
    if held:
        import hashlib
        log["step"], log["held"] = "1, redo: the held read", {f.name: hashlib.sha256(
            (store / (f.name + ".chars.json")).read_bytes()).hexdigest() for f in held}
    x0 = M.decode(str(held[0] if held else store / reads[0]["file"]))
    r1, r2 = run(x0, sheet), run(x0, sheet)
    log["deterministic"] = all(np.array_equal(r1[k], r2[k]) for k in ("a1", "stg")) and all(
        np.array_equal(r1["nuc"][k], r2["nuc"][k]) for k in ("bushy", "octopus", "chopper")) and np.array_equal(
        r1["nerve"]["spikes"], r2["nerve"]["spikes"])
    F, y, spk, take, log["files"] = {"stg": [], "a1": [], "fb": []}, [], [], [], {}
    for file, rd in [(rd["file"], rd) for rd in reads] + [(f.name, None) for f in held]:
        x = M.decode(str(store / file))
        if a.redo:
            al = json.loads((store / (file + ".chars.json")).read_text(encoding="utf-8"))
            words, ph = M.words_by_chars(al, fx["words"]), M.phones_by_chars(al, fx["words"], fx["manner"])
        else:
            words = [w for w in rd["words"] if w.get("type", "word") == "word"]
            ph = M.phones(words, fx["words"], fx["manner"])
        rep, feats = reading(x, words, ph, sheet, frozen)
        name = pathlib.Path(file).stem
        log["files"][name] = rep
        print(name, {k: v for k, v in rep.items() if "by_channel" not in k}, flush=True)
        for k in F:
            F[k].append(feats[k])
        y += [p["manner"] for p in ph]
        spk += ["nick" if rd is None else "_".join(name.split("_")[1:-1])] * len(ph)
        take += [name] * len(ph)
    F = {k: np.concatenate(v) for k, v in F.items()}
    if held:
        log["decoding"] = decode_held(F, np.array(y), np.array(spk), np.array(take))
    else:
        log["decoding"] = (decode_frozen if a.redo else decode_manner)(F, np.array(y), np.array(spk))
    fs = [f for n, f in log["files"].items() if not held or n.startswith("nick_take")]   # the lines: his takes alone
    on, hit = sum(f["onsets"] for f in fs), sum(f["onsets_hit"] for f in fs)
    st_s = sum(f["steady_s"] for f in fs)
    st_rate = [round(sum(f["steady_spikes"][k] for f in fs) / max(st_s, 1e-9), 2) for k in range(len(Nu.OCTOPUS))]
    lock = "fine" if a.redo else "pitch"                 # the redo's amended line: against the nearest harmonic
    lines = {"rest": log["rest"]["line"], "deterministic": log["deterministic"],
             "onsets": hit / max(on, 1) >= 0.80, "steady": max(st_rate) <= 10.0,
             "lock_under_2k": all(f[f"vs_{lock}_under_2k"] >= 0.3 for f in fs),
             "lock_over_4k": all(f[f"vs_{lock}_over_4k"] <= 0.1 for f in fs),
             "phrase": all(f["burst_that"] and f["burst_look"] for f in fs),
             "decoding": log["decoding"]["stg"] >= 0.50}
    log["pooled"] = {"onsets": on, "onsets_hit": hit, "onsets_share": round(hit / max(on, 1), 4), "steady_s": round(st_s, 2),
                     "steady_rate_by_cell": st_rate,
                     "burst_other_words": [f["burst_other_words"] for f in fs]}
    log["lines"], log["line"] = lines, all(lines.values())
    print(json.dumps({"pooled": log["pooled"], "decoding": log["decoding"], "lines": lines}), flush=True)
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
