"""Order 0131, step 1: why the read missed three lines (diagnostics, after the read; no line is re-read here).

    python validation/exp_0131_diagnose.py --store <pangram_0131 folder> --out validation/logs/x.json

- **Onsets:** each acoustic onset's gap to the onset before it and to the last octopus spike before it, and the pooled
  rise (fast rate over slow, the whole span) at its best within 10 ms; the hit rate by gap.
- **Word times:** each word's start (ElevenLabs' alignment) against the nearest acoustic onset; the first onset against
  the first word.
- **Decoding:** the manner again on the filterbank and A1 with only the middle half of each phone's span, and the
  voicing (two classes), to see whether the evenly split phones are what holds it near the majority class.

Wired: STANDALONE (order 0131's diagnostics).
"""
from __future__ import annotations

import argparse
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
from exp_0131_hearing import at_rest, decode_manner                    # noqa: E402

__wiring__ = "STANDALONE"
FS = M.FS


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    store = pathlib.Path(a.store)
    man = json.loads((store / "manifest_elevenlabs.json").read_text(encoding="utf-8"))
    fx = json.loads((store / "pangram_phones.json").read_text(encoding="utf-8"))
    reads = [r for r in man["readings"] if r.get("variant") == "original"]
    sheet = Sheet(onset=1.0)                             # as it ran: step 1's layer (the defaults then)
    at_rest(sheet)
    rows, align, first = [], [], []
    F = {"fb_mid": [], "a1_mid": []}
    y, yv, spk = [], [], []
    for rd in reads:
        x = M.decode(str(store / rd["file"]))
        nerve = Cochlea()(x)
        nuc = Nu.nucleus(nerve)
        out = sheet(nuc)
        on = M.onsets(x)
        oc = np.flatnonzero(nuc["octopus"].any(0)) / FS
        pool = nuc["counts"].sum(0, keepdims=True)
        rest = np.array([[nuc["counts"].shape[0] * Nu.spont_rate() / FS]])
        ratio = (Nu._smooth(pool, 2.0, FS, rest) / np.maximum(Nu._smooth(pool, 20.0, FS, rest), 1e-6))[0]
        for i, o in enumerate(on):
            prev_spk = oc[oc < o - 0.010]
            rows.append({"gap_onset": o - on[i - 1] if i else None, "gap_spike": float(o - prev_spk[-1]) if len(prev_spk) else None,
                         "hit": bool(np.any(np.abs(oc - o) <= 0.010)),
                         "rise": float(ratio[max(0, int((o - 0.01) * FS)):int((o + 0.01) * FS)].max())})
        words = [w for w in rd["words"] if w.get("type", "word") == "word"]
        onn = np.array(on)
        align += [float(w["start"] - onn[np.argmin(np.abs(onn - w["start"]))]) for w in words] if len(onn) else []
        first.append(float(on[0] - words[0]["start"]) if on else None)
        ph = M.phones(words, fx["words"], fx["manner"])
        bm2 = nerve["bm"].astype(np.float64) ** 2
        for p in ph:
            q = (p["end"] - p["start"]) / 4
            s, e = int((p["start"] + q) * 1000), max(int((p["start"] + q) * 1000) + 1, int((p["end"] - q) * 1000))
            F["fb_mid"].append(10 * np.log10(bm2[:, s * 16:e * 16].mean(1) + 1e-12))
            F["a1_mid"].append(out["a1"][s:e].sum(0) / ((e - s) / 1000.0))
        y += [p["manner"] for p in ph]
        yv += ["voiced" if p["voiced"] else "voiceless" for p in ph]
        spk += ["_".join(pathlib.Path(rd["file"]).stem.split("_")[1:-1])] * len(ph)
        print(rd["file"], len(on), flush=True)
    F = {k: np.array(v, np.float32) for k, v in F.items()}
    hit = np.array([r["hit"] for r in rows])
    gap = np.array([r["gap_spike"] if r["gap_spike"] is not None else 9.0 for r in rows])
    rise = np.array([r["rise"] for r in rows])
    bins = [(0, 0.1), (0.1, 0.2), (0.2, 0.5), (0.5, 99)]
    log = {"order": "0131", "step": 1, "what": "diagnostics after the read",
           "onsets": {"n": len(rows), "hit": int(hit.sum()),
                      "by_gap_since_last_octopus_spike": {f"{a}-{b}s": {"n": int(((gap >= a) & (gap < b)).sum()),
                                                                         "hit": int(hit[(gap >= a) & (gap < b)].sum())} for a, b in bins},
                      "rise_at_hits_median": round(float(np.median(rise[hit])), 3) if hit.any() else None,
                      "rise_at_misses_median": round(float(np.median(rise[~hit])), 3) if (~hit).any() else None,
                      "misses_rise_under_1.5": int(((rise < 1.5) & ~hit).sum())},
           "word_times": {"start_minus_nearest_onset_median_s": round(float(np.median(align)), 4),
                          "abs_median_s": round(float(np.median(np.abs(align))), 4),
                          "first_onset_minus_first_word_s": [round(f, 3) for f in first if f is not None]},
           "decoding_mid": decode_manner(F, np.array(y), np.array(spk)),
           "decoding_voicing_mid": decode_manner(F, np.array(yv), np.array(spk))}
    print(json.dumps(log, indent=1), flush=True)
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
