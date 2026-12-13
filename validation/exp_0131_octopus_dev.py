"""Order 0131, step 1's redo: the octopus cells chosen on ElevenLabs' readings (development material, Nick 2026-12-12).

    python validation/exp_0131_octopus_dev.py --store <the ear store's pangram_0131 folder> --out validation/logs/x.json

Not a read: it sets the octopus cells' parameters, and Nick's own readings stay the held set. In order:
1. Each original reading (the "cat" variants wait for step 2) and the synthetic sounds through the cochlea (seed 131);
   the nerve's spikes summed per channel and fibre class.
2. **The grid:** every fibre, the pooled rate over ``fast`` ms against the same rate ``lag`` ms earlier plus a floor
   (spikes a second a fibre); the cell fires at ``rise``, its threshold then up by ``jump``, relaxing over ``adapt``
   ms. **The rule:** the most onsets hit (within 10 ms, as the line) with the steady vowels at no more than 5 spikes
   a second a cell (half the line), the synthetic sounds' 4 onsets hit, no spike in their silence, and at most 1.25
   spikes a cell per onset it fires at (-10 to +30 ms: "fire once at transients", the Build). The module's
   constants must be the rule's pick.
   - A first pass (jump 0.5 only, no burst limit) picked a cell firing 2.7 spikes an onset; the limit came after it.
   - **One voice held out:** the rule run on six voices, the pick read on the seventh, for each voice.
3. **Beside it:** step 1's cells on the same readings (a check: step 1's read gave 176 of 410), and the pick's
   detector over only the low-, or the low- and mid-spontaneous fibres.
4. **The pick, through ``nucleus.octopus`` itself:** each reading's onsets hit and steady-vowel rate.
The log holds numbers only; nothing of the audio is kept.

Wired: STANDALONE (order 0131's development).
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
from cubbyllm.ear.cortex.cochlea import CLASSES, FIBRES, Cochlea       # noqa: E402
import exp_0131_measures as M                                          # noqa: E402

__wiring__ = "STANDALONE"
FS = M.FS
POOLS = {"all": (0, 1, 2), "lowmid": (0, 1), "low": (0,)}
GRID_SIG = [("all", "lag", f, lag, fl) for f in (5.0, 8.0) for lag in (15.0, 20.0, 30.0) for fl in (5.0, 10.0)]
GRID_TH = [(r, a, j) for r in (1.08, 1.12, 1.16) for a in (10.0, 20.0) for j in (0.5, 2.0, 4.0, 8.0)]
BURST = 1.25
STEP1 = (("all", "ratio", 2.0, 20.0, 0.0), (1.5, 100.0, 1.0))


def material(store: pathlib.Path) -> list[dict]:
    man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
    out = []
    x, on, st = M.synthetic()
    out.append({"name": "synthetic", "x": x, "onsets": on, "steady": st})
    for r in (r for r in man["readings"] if r.get("variant") == "original"):
        x = M.decode(str(store / r["file"]))
        times, f0 = M.pitch(x)
        out.append({"name": pathlib.Path(r["file"]).stem, "x": x, "onsets": M.onsets(x), "steady": M.steady(x, times, f0)})
    return out


def by_class(x: np.ndarray) -> np.ndarray:
    nerve = Cochlea(seed=131)(x)
    cls, n = np.array(nerve["classes"]), len(nerve["cf"])
    return np.stack([Nu.per_channel(nerve["spikes"][cls == c.name], nerve["channel"][cls == c.name], n) for c in CLASSES])


def signal(counts: np.ndarray, spec: tuple) -> np.ndarray:
    pool_name, kind, fast_ms, second, floor = spec
    ks = list(POOLS[pool_name])
    n = counts.shape[1]
    cut = [(int(a * n), max(int(a * n) + 1, int(b * n))) for a, b in Nu.OCTOPUS]
    spont = sum(CLASSES[k].spont * FIBRES[k] for k in ks)
    pool = np.stack([counts[ks, a:b].sum((0, 1)) for a, b in cut]).astype(np.float64)
    rest = np.array([[(b - a) * spont / FS] for a, b in cut])
    fast = Nu._smooth(pool, fast_ms, FS, rest)
    if kind == "ratio":                                      # step 1's form: fast against slow
        return (fast / np.maximum(Nu._smooth(pool, second, FS, rest), 1e-6)).astype(np.float32)
    least = np.array([[(b - a) * sum(FIBRES[k] for k in ks) * floor / FS] for a, b in cut])
    lag = int(second * FS / 1000.0)
    before = np.concatenate([np.repeat(rest, lag, 1), fast[:, :-lag]], 1)
    return (fast / (before + least)).astype(np.float32)


def spikes(R: np.ndarray, th: np.ndarray) -> tuple:
    """(combos, cells, T) ratios, (combos, 3) rise / adapt / jump -> the spikes' (combo, cell, seconds)."""
    C, K, T = R.shape
    rise, jump = th[:, :1], th[:, 2:3]
    dec = np.exp(-1000.0 / (th[:, 1:2] * FS))
    ref = 5.0 * FS / 1000.0
    extra, since = np.zeros((C, K)), np.full((C, K), 1e9)
    cs, ks, ts = [], [], []
    for t in range(T):
        extra *= dec
        s = (R[:, :, t] >= rise + extra) & (since >= ref)
        if s.any():
            c, k = np.nonzero(s)
            cs.append(c), ks.append(k), ts.append(np.full(len(c), t))
            extra += np.where(s, jump, 0.0)
        since = np.where(s, 0.0, since + 1.0)
    if not cs:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    return np.concatenate(cs), np.concatenate(ks), np.concatenate(ts) / FS


def score(c, k, t, onsets, steady, C: int) -> dict:
    hit, burst, fired = np.zeros(C), np.zeros(C), np.zeros(C)
    for o in onsets:
        hit[np.unique(c[np.abs(t - o) <= 0.010])] += 1
        m = (t >= o - 0.010) & (t <= o + 0.030)
        n = np.zeros((C, len(Nu.OCTOPUS)))
        np.add.at(n, (c[m], k[m]), 1)
        burst += n.sum(1)
        fired += (n > 0).sum(1)
    st = np.zeros((C, len(Nu.OCTOPUS)))
    for a, b in steady:
        m = (t >= a) & (t < b)
        np.add.at(st, (c[m], k[m]), 1)
    first = onsets[0] - 0.010 if len(onsets) else np.inf
    silence = np.bincount(c[t < first], minlength=C)
    return {"hit": hit, "steady": st, "silence": silence, "burst": burst, "fired": fired}


def raw(mat: list[dict], combos: list[tuple]) -> dict:
    """Each reading's scores for every combination: {name: score + onsets + steady seconds}."""
    sigs = sorted({s for s, _ in combos})
    th = np.array([t for _, t in combos], np.float64)
    out = {}
    for m in mat:
        R = {s: signal(m["counts"], s) for s in sigs}
        c, k, t = spikes(np.stack([R[s] for s, _ in combos]), th)
        out[m["name"]] = {**score(c, k, t, m["onsets"], m["steady"], len(combos)), "on": len(m["onsets"]),
                          "steady_s": sum(b - a for a, b in m["steady"])}
    return out


def rows(r: dict, combos: list[tuple], names: list[str]) -> list[dict]:
    tot = {k: sum(r[n][k] for n in names) for k in ("hit", "on", "steady", "steady_s", "burst", "fired")}
    syn = r["synthetic"]
    return [{"i": i, "signal": list(s), "rise": t[0], "adapt_ms": t[1], "jump": t[2],
             "onsets_share": round(tot["hit"][i] / tot["on"], 4), "onsets_hit": int(tot["hit"][i]), "onsets": tot["on"],
             "steady_max_per_s": round(float(tot["steady"][i].max() / tot["steady_s"]), 2),
             "spikes_per_onset": round(float(tot["burst"][i] / max(tot["fired"][i], 1)), 2),
             "synthetic_hit": int(syn["hit"][i]), "synthetic_onsets": syn["on"],
             "synthetic_steady_per_s": round(float(syn["steady"][i].max() / syn["steady_s"]), 2),
             "synthetic_silence_spikes": int(syn["silence"][i])} for i, (s, t) in enumerate(combos)]


def pick(rs: list[dict], burst: float | None = BURST) -> dict:
    ok = [r for r in rs if r["steady_max_per_s"] <= 5.0 and r["synthetic_hit"] == r["synthetic_onsets"]
          and r["synthetic_silence_spikes"] == 0 and (burst is None or r["spikes_per_onset"] <= burst)]
    return max(ok, key=lambda r: (r["onsets_share"], -r["steady_max_per_s"]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    mat = material(pathlib.Path(a.store))
    for m in mat:
        m["counts"] = by_class(m.pop("x")).astype(np.float32)
        print(m["name"], len(m["onsets"]), flush=True)
    combos = list(itertools.product(GRID_SIG, GRID_TH))
    r = raw(mat, combos)
    dev = sorted(n for n in r if n != "synthetic")
    table = rows(r, combos, dev)
    best, first = pick(table), pick([t for t in table if t["jump"] == 0.5], burst=None)
    voices = sorted({n.rsplit("_take", 1)[0] for n in dev})
    held = []
    for v in voices:
        p = pick(rows(r, combos, [n for n in dev if not n.startswith(v + "_take")]))
        on = rows(r, combos, [n for n in dev if n.startswith(v + "_take")])[p["i"]]
        held.append({"voice": v, "same_pick": p["i"] == best["i"], "pick": [*p["signal"][2:], p["rise"], p["adapt_ms"], p["jump"]], "onsets_share": on["onsets_share"],
                     "steady_max_per_s": on["steady_max_per_s"], "spikes_per_onset": on["spikes_per_onset"]})
    _, _, fast, lag, floor = best["signal"]
    module = (Nu.FAST_MS, Nu.LAG_MS, Nu.FLOOR, Nu.RISE, Nu.ADAPT_MS, Nu.JUMP)
    chosen = (fast, lag, floor, best["rise"], best["adapt_ms"], best["jump"])
    side = [STEP1, *[((p, "lag", fast, lag, floor), (best["rise"], best["adapt_ms"], best["jump"])) for p in ("low", "lowmid")]]
    beside = rows(raw(mat, side), side, dev)
    per = []
    for m in mat:
        oc = Nu.octopus(m["counts"].sum(0))
        ts = [np.flatnonzero(oc[j]) / FS for j in range(oc.shape[0])]
        hit = sum(any(np.any(np.abs(x - o) <= 0.010) for x in ts) for o in m["onsets"])
        st_s = sum(b - e for e, b in m["steady"])
        st = [int(sum(((x >= e) & (x < b)).sum() for e, b in m["steady"])) for x in ts]
        per.append({"reading": m["name"], "onsets": len(m["onsets"]), "onsets_hit": int(hit),
                    "steady_s": round(st_s, 3), "steady_spikes": st, "spikes": [len(x) for x in ts]})
    dev = [p for p in per if p["reading"] != "synthetic"]
    on, hit = sum(p["onsets"] for p in dev), sum(p["onsets_hit"] for p in dev)
    st_s = sum(p["steady_s"] for p in dev)
    log = {"order": "0131", "step": "1, redo", "what": "the octopus cells set on development material (ElevenLabs' readings)",
           "rule": "most onsets hit with steady vowels <= 5/s a cell, the synthetic onsets all hit, none in their silence",
           "grid": {"signals": len(GRID_SIG), "thresholds": len(GRID_TH)}, "pick": best, "first_pass_pick": first,
           "one_voice_held_out": held,
           "module_is_the_pick": bool(np.allclose(module, chosen)), "module": dict(zip(
               ("fast_ms", "lag_ms", "floor", "rise", "adapt_ms", "jump"), module)),
           "top": sorted(table, key=lambda r: -r["onsets_share"])[:10],
           "beside": {"step1_cells": beside[0], "low_only": beside[1], "low_and_mid": beside[2]},
           "through_the_module": {"per_reading": per, "onsets": on, "onsets_hit": hit,
                                  "onsets_share": round(hit / max(on, 1), 4),
                                  "steady_per_s_by_cell": [round(sum(p["steady_spikes"][j] for p in dev) / st_s, 2)
                                                           for j in range(len(Nu.OCTOPUS))]}}
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps({k: log[k] for k in ("pick", "module_is_the_pick", "first_pass_pick")}, indent=1))
    for h in held:
        print(h)
    print("step 1's cells:", beside[0]["onsets_share"], "low:", beside[1]["onsets_share"], "low+mid:", beside[2]["onsets_share"])
    print("module:", log["through_the_module"]["onsets_share"], log["through_the_module"]["steady_per_s_by_cell"])


if __name__ == "__main__":
    main()
