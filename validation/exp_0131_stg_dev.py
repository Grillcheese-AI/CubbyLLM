"""Order 0131, step 1's redo: the STG reworked on the development material (Nick, 2026-12-12, "rework the stg").

    python validation/exp_0131_stg_dev.py --store <pangram_0131 folder> --out validation/logs/x.json

The design, the grid and the pick are the order's (written before this ran). A1 is calibrated once, as the read does
(2 s of silence), and its spikes kept for every reading; it is the same whatever the STG. For each of the 16 settings
(onset share, ``band``, ``surround``, ``tau_sus``) the STG's offsets are calibrated on that silence, then:
- **the rest line** on another 2 s of silence (the nerve's next seed): the layer's share in 1% to 4%, none saturated;
- **the phrase line** as the read computes it: a burst within -50 ms to +150 ms of "That" and of "Look", every reading;
- **the decoding** of each phone's manner under the frozen protocol (``exp_0131_decode_dev.FROZEN``), one ElevenLabs
  voice held out at a time.
The pick is the best decoding among the settings meeting both lines (the simpler on a tie). Under it, the onset and
the sustained populations are also decoded alone. Nick's readings are not read.

``--pass2`` (the order's second pass): on the first pass's best, axonal delays (none or up to 40 ms) and recurrence
(``g`` 0, 0.5 or 1), 6 settings, the simpler being fewer delays then less recurrence; the phrase line is also read
on each population alone and reported.

``--phrase`` (after the grid, a diagnostic, no pick): the phrase line on each population alone and on the layer, with
the share of the other words that get a burst too, and the pause before "Look" in each reading.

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
from cubbyllm.ear.cortex.sheet import REST, Sheet, _neurons            # noqa: E402
import exp_0131_measures as M                                          # noqa: E402
from exp_0131_decode_dev import FROZEN, features, loso                 # noqa: E402

__wiring__ = "STANDALONE"
GRID = [{"onset": o, "band": w, "surround": s, "tau_sus": t}
        for o, w, s, t in itertools.product((0.25, 0.5), (1, 3), (0.0, 0.5), (5.0, 20.0))]


GRID2 = [{"onset": 0.5, "band": 1, "surround": 0.5, "tau_sus": 20.0, "delays": d, "recur": g}
         for d in (0, 40) for g in (0.0, 0.5, 1.0)]


def _simpler(g: dict) -> tuple:
    if "delays" in g:
        return (g["delays"], g["recur"])
    return (g["surround"] > 0, g["tau_sus"], g["band"], -g["onset"])


def phrase(stg: np.ndarray, words: list[dict]) -> tuple[bool, bool]:
    """(ms, STG) spikes -> a burst at "That", a burst at "Look" (the read's own computation)."""
    T = stg.shape[0] // 10
    share = stg[:T * 10].reshape(T, 10, -1).mean((1, 2))
    bb = np.array(M.bursts(share, REST)) / 100.0
    at = [bool(np.any((bb >= w["start"] - 0.05) & (bb <= w["start"] + 0.15))) for w in words]
    look = [i for i, w in enumerate(words) if w["text"].strip(",.").lower() == "look"][0]
    return at[0], at[look]


def bursts_at(stg: np.ndarray, words: list[dict]) -> list[bool]:
    T = stg.shape[0] // 10
    bb = np.array(M.bursts(stg[:T * 10].reshape(T, 10, -1).mean((1, 2)), REST)) / 100.0
    return [bool(np.any((bb >= w["start"] - 0.05) & (bb <= w["start"] + 0.15))) for w in words]


def phrase_diag(reads: list, a1_cal: np.ndarray) -> dict:
    out = {"pause_before_look_ms": []}
    for g in GRID:
        sh = Sheet(**g)
        sh.calibrate_stg(a1_cal)
        name = "onset {onset} band {band} surround {surround} tau {tau_sus}".format(**g)
        for part, cut in (("layer", slice(None)), ("onset", slice(0, sh.n_on)), ("sustained", slice(sh.n_on, None))):
            that = look = 0
            other = []
            for a1, _, words in reads:
                at = bursts_at(sh.stg_layer(a1)[:, cut], words)
                k = [i for i, w in enumerate(words) if w["text"].strip(",.").lower() == "look"][0]
                that, look = that + at[0], look + at[k]
                other.append(np.mean([v for i, v in enumerate(at) if i not in (0, k)]))
            out.setdefault(name, {})[part] = {"that": that, "look": look, "other_words": round(float(np.mean(other)), 3)}
        print(name, out[name], flush=True)
    for _, _, words in reads:
        k = [i for i, w in enumerate(words) if w["text"].strip(",.").lower() == "look"][0]
        out["pause_before_look_ms"].append(round(1000 * (words[k]["start"] - words[k - 1]["end"])))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--phrase", action="store_true")
    ap.add_argument("--pass2", action="store_true")
    a = ap.parse_args()
    store = pathlib.Path(a.store)
    man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
    fx = json.loads((store / "pangram_phones.json").read_text(encoding="utf-8"))
    base = Sheet()
    sil = np.zeros(2 * M.FS)
    base.calibrate(Nu.nucleus(Cochlea()(sil)))
    a1_of = lambda nuc: _neurons(base.a1_currents(base.drive(nuc)) + np.float32(base.a1_offset)).astype(np.uint8)
    a1_cal, a1_rest = a1_of(Nu.nucleus(Cochlea()(sil))), a1_of(Nu.nucleus(Cochlea(seed=132)(sil)))
    reads, y, spk = [], [], []
    for rd in (r for r in man["readings"] if r.get("variant") == "original"):
        al = json.loads((store / (rd["file"] + ".chars.json")).read_text(encoding="utf-8"))
        ph = M.phones_by_chars(al, fx["words"], fx["manner"])
        reads.append((a1_of(Nu.nucleus(Cochlea(seed=131)(M.decode(str(store / rd["file"]))))), ph,
                      M.words_by_chars(al, fx["words"])))
        y += [p["manner"] for p in ph]
        spk += ["_".join(pathlib.Path(rd["file"]).stem.split("_")[1:-1])] * len(ph)
        print(rd["file"], flush=True)
    y, spk = np.array(y), np.array(spk)
    if a.phrase:
        log = {"order": "0131", "step": "1, redo: the STG's phrase line by population (diagnostic)", **phrase_diag(reads, a1_cal)}
        pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
        return
    rows, keep = [], None                                # keep: the pick so far (its index, onset count, layers)
    for g in (GRID2 if a.pass2 else GRID):
        sh = Sheet(**g)
        sh.calibrate_stg(a1_cal)
        rest = sh.stg_layer(a1_rest)
        stg = [sh.stg_layer(a1).astype(np.uint8) for a1, _, _ in reads]
        ph_at = [phrase(s, w) for s, (_, _, w) in zip(stg, reads)]
        X = np.concatenate([features(s.T, ph, FROZEN, False) for s, (_, ph, _) in zip(stg, reads)])
        acc, by_voice = loso(X, y, spk, FROZEN["C"])
        r = {**g, "stg": acc, "rest_share": round(float(rest.mean()), 4), "saturated": int((rest.mean(0) > 0.5).sum()),
             "phrase_that": sum(t for t, _ in ph_at), "phrase_look": sum(k for _, k in ph_at), "by_voice": by_voice,
             "sus_share_speech": round(float(np.mean([s[:, sh.n_on:].mean() for s in stg])), 4)}
        r["lines"] = (0.01 <= r["rest_share"] <= 0.04 and not r["saturated"]
                      and r["phrase_that"] == r["phrase_look"] == len(reads))
        if a.pass2:                                      # the phrase line on each population alone, reported
            for part, cut in (("onset", slice(0, sh.n_on)), ("sustained", slice(sh.n_on, None))):
                at = [phrase(s[:, cut], w) for s, (_, _, w) in zip(stg, reads)]
                r[f"phrase_{part}"] = [sum(t for t, _ in at), sum(k for _, k in at)]
        rows.append(r)
        if r["lines"] and (keep is None or (r["stg"], tuple(-v for v in _simpler(r))) >
                           (rows[keep[0]]["stg"], tuple(-v for v in _simpler(rows[keep[0]])))):
            keep = (len(rows) - 1, sh.n_on, stg)
        print(json.dumps({k: v for k, v in r.items() if k != "by_voice"}), flush=True)
    log = {"order": "0131", "step": "1, redo: the STG reworked, " + ("second pass" if a.pass2 else "first pass"),
           "phones": int(len(y)),
           "protocol": FROZEN, "grid": rows}
    if keep is not None:
        i, n_on, stg = keep
        best = rows[i]["stg"]
        alone = {}
        for name, cut in (("onset", slice(0, n_on)), ("sustained", slice(n_on, None))):
            X = np.concatenate([features(s[:, cut].T, ph, FROZEN, False) for s, (_, ph, _) in zip(stg, reads)])
            alone[name] = loso(X, y, spk, FROZEN["C"])[0]
        log.update({"pick": {k: rows[i][k] for k in (GRID2 if a.pass2 else GRID)[0]}, "pick_stg": best,
                    "pick_by_voice": rows[i]["by_voice"], "pick_alone": alone, "line_on_development": best >= 0.50})
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "grid"}), flush=True)


if __name__ == "__main__":
    main()
