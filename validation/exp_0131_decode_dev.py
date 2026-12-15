"""Order 0131, step 1's redo: the decoding protocol reworked on the development material (Nick, 2026-12-12).

    python validation/exp_0131_decode_dev.py --store <pangram_0131 folder> --out validation/logs/x.json

The grid and the pick are the order's (written before this ran). Each phone (character-timed, ``phones_by_chars``)
becomes its span cut into 1 or 3 equal parts (each part's mean), with or without its context (the mean of the 50 or
100 ms before and after), and its log duration. The decoder is a standardized logistic regression with C in
{0.01, 0.1, 1}, one ElevenLabs voice held out at a time. **The pick** is the protocol with the best STG reading (the
simpler on a tie: fewer parts, then less context, then the C nearest 0.1). Each stage is then read under the pick and
under step 1's protocol (one mean, no context, no duration, C = 0.1). Spike counts are logged (``log1p`` of spikes a
second, as step 1); the filterbank is in dB. Nick's readings are not read.

Wired: STANDALONE (order 0131's development read).
"""
from __future__ import annotations

import argparse
import itertools
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from cubbyllm.ear.cortex import nucleus as Nu                          # noqa: E402
from cubbyllm.ear.cortex.cochlea import Cochlea                        # noqa: E402
from cubbyllm.ear.cortex.sheet import Sheet                            # noqa: E402
import exp_0131_measures as M                                          # noqa: E402
from exp_0131_hearing import at_rest                                   # noqa: E402

__wiring__ = "STANDALONE"
MS = M.FS // 1000
STAGES = ("fb", "nerve", "bushy", "chopper", "octopus", "a1", "stg")
GRID = [{"parts": p, "context_ms": c, "C": C} for p, c, C in itertools.product((1, 3), (0, 50, 100), (0.01, 0.1, 1.0))]
STEP1 = {"parts": 1, "context_ms": 0, "C": 0.1, "duration": False}
FROZEN = {"parts": 3, "context_ms": 50, "C": 0.1}        # the round's protocol pick, frozen 2026-12-14 for the held read


def _per_ms(a: np.ndarray, T: int, how: str = "sum") -> np.ndarray:
    x = a[:, :T * MS].reshape(a.shape[0], T, MS)
    return x.mean(2).astype(np.float32) if how == "mean" else x.sum(2).astype(np.uint16)


def per_ms(x: np.ndarray, sheet: Sheet) -> dict[str, np.ndarray]:
    """Every stage of one reading, (rows, milliseconds)."""
    nerve = Cochlea(seed=131)(x)
    nuc = Nu.nucleus(nerve)
    T = x.shape[0] // MS
    r = sheet(nuc)
    n = nerve["cf"].shape[0]
    out = {"fb": _per_ms(nerve["bm"].astype(np.float32) ** 2, T, "mean"),
           "nerve": _per_ms(Nu.per_channel(nerve["spikes"], nerve["channel"], n), T)}
    for k in ("bushy", "chopper", "octopus"):
        out[k] = _per_ms(nuc[k], T)
    out["a1"], out["stg"] = r["a1"][:T].T.copy(), r["stg"][:T].T.copy()
    return out


def _mean(a: np.ndarray, s: int, e: int, db: bool) -> np.ndarray:
    if e <= s:
        v = np.zeros(a.shape[0], np.float64)
        return v if not db else np.full(a.shape[0], -120.0)
    m = a[:, s:e].astype(np.float64).mean(1)
    return 10 * np.log10(m + 1e-12) if db else np.log1p(1000.0 * m)          # counts: spikes a second, as step 1


def features(a: np.ndarray, ph: list[dict], prot: dict, db: bool) -> np.ndarray:
    T, rows = a.shape[1], []
    for p in ph:
        s = min(int(p["start"] * 1000), T - 1)
        e = min(max(s + 1, int(p["end"] * 1000)), T)
        cuts = np.linspace(s, e, prot["parts"] + 1).round().astype(int)
        v = [_mean(a, cuts[i], max(cuts[i] + 1, cuts[i + 1]), db) for i in range(prot["parts"])]
        if prot["context_ms"]:
            c = prot["context_ms"]
            v += [_mean(a, max(0, s - c), s, db), _mean(a, e, min(T, e + c), db)]
        if prot.get("duration", True):
            v.append(np.array([np.log((e - s) / 1000.0)]))
        rows.append(np.concatenate(v))
    return np.stack(rows)


def loso(X: np.ndarray, y: np.ndarray, spk: np.ndarray, C: float) -> tuple[float, dict]:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    pred = np.empty(len(y), object)
    for s in np.unique(spk):
        tr, te = spk != s, spk == s
        sc = StandardScaler().fit(X[tr])
        pred[te] = LogisticRegression(C=C, max_iter=3000).fit(sc.transform(X[tr]), y[tr]).predict(sc.transform(X[te]))
    ok = pred == y
    return round(float(ok.mean()), 4), {s: round(float(ok[spk == s].mean()), 4) for s in np.unique(spk)}


def _rank(prot: dict) -> tuple:
    return (prot["parts"], prot["context_ms"], abs(np.log10(prot["C"]) + 1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    store = pathlib.Path(a.store)
    man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
    fx = json.loads((store / "pangram_phones.json").read_text(encoding="utf-8"))
    sheet = Sheet(onset=1.0)                             # as it ran: step 1's layer (the defaults then)
    at_rest(sheet)
    reads, y, spk = [], [], []
    for rd in (r for r in man["readings"] if r.get("variant") == "original"):
        al = json.loads((store / (rd["file"] + ".chars.json")).read_text(encoding="utf-8"))
        ph = M.phones_by_chars(al, fx["words"], fx["manner"])
        reads.append((per_ms(M.decode(str(store / rd["file"])), sheet), ph))
        y += [p["manner"] for p in ph]
        spk += ["_".join(pathlib.Path(rd["file"]).stem.split("_")[1:-1])] * len(ph)
        print(rd["file"], flush=True)
    y, spk = np.array(y), np.array(spk)

    def X(stage, prot):
        return np.concatenate([features(r[stage], ph, prot, stage == "fb") for r, ph in reads])
    grid = []
    for prot in GRID:
        acc, _ = loso(X("stg", prot), y, spk, prot["C"])
        grid.append({**prot, "stg": acc})
        print(json.dumps(grid[-1]), flush=True)
    best = max(r["stg"] for r in grid)
    pick = min((r for r in grid if r["stg"] == best), key=_rank)
    prot = {k: pick[k] for k in ("parts", "context_ms", "C")}
    under_pick, under_step1, per_voice = {}, {}, None
    for st in STAGES:
        under_pick[st], pv = loso(X(st, prot), y, spk, prot["C"])
        if st == "stg":
            per_voice = pv
        under_step1[st], _ = loso(X(st, STEP1), y, spk, STEP1["C"])
        print(st, under_pick[st], under_step1[st], flush=True)
    vals, cnt = np.unique(y, return_counts=True)
    log = {"order": "0131", "step": "1, redo: the decoding protocol (development material)", "phones": int(len(y)),
           "voices": sorted(set(spk.tolist())), "grid_on_stg": grid, "pick": prot,
           "under_the_pick": under_pick, "stg_by_voice_under_the_pick": per_voice, "under_step1_protocol": under_step1,
           "majority": round(float(cnt.max() / len(y)), 4), "chance": round(1.0 / len(vals), 4),
           "line_on_development": under_pick["stg"] >= 0.50}
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k not in ("grid_on_stg",)}), flush=True)


if __name__ == "__main__":
    main()
