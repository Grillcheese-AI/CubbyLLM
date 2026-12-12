"""Order 0129's end-to-end line: 0110's timeline on the ``bear2`` hour (0114's setup: the frames' offset calibrated by
24 bisection runs on the frames' own rows, the words merged in by time on that offset), with the spikes on the card
(``CB_GIF_CARD=1``), from two eye bridge results: the frames read by OpenCV (0110's dump) and by the card's decoder
(``CB_EYE_DECODE=vulkan``, `validation/eye_gate_0129.py --frames --keep`).

    python3 validation/held_0129.py --opencv bear2.json --vulkan bear2_vulkan.json --words rec.json --out x.json

Reads:
- **the frames:** rows read, times equal, the largest difference in each frame's change, spike rate, arousal and
  valence (the eye's per-frame values, from the features);
- **the spikes:** the offset each calibration finds, the firing share, the total count, the share of (row, neuron)
  counts equal, the per-row firing shares' correlation and largest difference, and 0110's bursts (a row whose share
  is over 3 times the running median of the last 30 rows, the median floored at the rest share): how many, and how
  many are the same rows;
- **the time:** each arm's calibration and run (s) against 0114's 53.8 s.

Run with a grilly that has ``GIFNode`` (grilly2's ``grilly-gif`` worktree) on PYTHONPATH and the card held. The
decode itself runs in `eye_gate_0129.py` (grilly2's ``vdecode``): its time is in that log. Wired: STANDALONE.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bench_gif_card_0114 import timed  # noqa: E402
from cubbyllm.ops import grilly_gif as G  # noqa: E402
from cubbyllm.selfimprove.fastlearn import Settings  # noqa: E402
from cubbyllm.snn import timeline as TL  # noqa: E402

__wiring__ = "STANDALONE"
KEYS = ("change", "spike_rate", "arousal", "valence")


def rows_of(frames: list, words: str | None):
    eye = TL.Eye(Settings().neurons, TL.GAIN).current(frames)
    if not words:
        return eye.rows, eye.rows, 0
    from cubbyllm.worlds.fact_pool import V4_TABLE
    from cubbyllm.worlds.fast_words import FastWordEncoder
    cues = json.load(open(words, encoding="utf-8")).get("cues") or []
    ear = TL.Ear(FastWordEncoder.from_npz(str(V4_TABLE)), Settings().neurons).current(cues)
    merged, senses = TL.merge(eye, ear)
    return merged.rows, eye.rows, sum(s == "ear" for s in senses)


def bursts(share: np.ndarray, win: int = 30, floor: float = 0.02) -> np.ndarray:
    out = np.zeros(len(share), bool)
    for i in range(len(share)):
        med = max(float(np.median(share[max(0, i - win):i])) if i else 0.0, floor)
        out[i] = share[i] > 3 * med
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--opencv", required=True)
    ap.add_argument("--vulkan", required=True)
    ap.add_argument("--words")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if not G.available():
        raise SystemExit("no GIFNode in this grilly: the card arm cannot run")
    G.CardGIF().run_held(np.zeros((1, 8), np.float32), 1)               # the pipeline builds, the device opens
    fa = json.load(open(a.opencv, encoding="utf-8"))["frames"]
    fb = json.load(open(a.vulkan, encoding="utf-8"))["frames"]
    rep = {"order": "0129", "date": time.strftime("%Y-%m-%d"), "threads": os.environ.get("OMP_NUM_THREADS"),
           "frames": {"opencv": len(fa), "vulkan": len(fb), "times_equal": [f["t"] for f in fa] == [f["t"] for f in fb]}}
    if len(fa) == len(fb):
        for k in KEYS:
            d = np.abs(np.array([f[k] for f in fa], float) - np.array([f[k] for f in fb], float))
            rep["frames"][k] = {"max_diff": float(d.max()), "mean_diff": float(d.mean()), "equal_share": float((d == 0).mean())}
    acts, arms = {}, {}
    for name, frames in (("opencv", fa), ("vulkan", fb)):
        rows, cal, words = rows_of(frames, a.words)
        acts[name], arms[name] = timed(rows, card=True, cal=cal)
        arms[name].update({"rows": int(len(rows)), "words": words, "spikes": int(acts[name].sum())})
        print(name, arms[name], flush=True)
    rep["arms"] = arms
    x, y = acts["opencv"], acts["vulkan"]
    if x.shape == y.shape:
        sx, sy = (x > 0).mean(1), (y > 0).mean(1)
        bx, by = bursts(sx), bursts(sy)
        rep["spikes"] = {"same_offset": arms["opencv"]["offset"] == arms["vulkan"]["offset"],
                         "offset_diff": abs(arms["opencv"]["offset"] - arms["vulkan"]["offset"]),
                         "counts_equal_share": float((x == y).mean()), "activity_equal": bool(np.array_equal(x, y)),
                         "total_rel_diff": abs(float(x.sum()) - float(y.sum())) / max(float(x.sum()), 1.0),
                         "row_share_corr": float(np.corrcoef(sx, sy)[0, 1]),
                         "row_share_max_diff": float(np.abs(sx - sy).max()),
                         "bursts": {"opencv": int(bx.sum()), "vulkan": int(by.sum()), "same_rows": int((bx & by).sum())}}
    rep["time_vs_0114"] = {"0114_card_total_s": 53.808, "vulkan_total_s": arms["vulkan"]["total_s"]}
    print(json.dumps(rep.get("spikes"), indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return rep


if __name__ == "__main__":
    main()
