"""Order 0114's measurements: the card's GIF (grilly2's ``GIFNode``, ``CB_GIF_CARD=1``) against numpy on the CPU.

1. **Equality at 0110's size:** seeded currents, 4,096 pieces held 8 steps, 8,192 neurons, a range that reaches L:
   the share of (piece, neuron) counts equal, the largest difference, v and theta.
2. **The speed gate:** a timeline through ``afferent.Neurons`` as 0110's watch runs it: the offset calibrated on the
   file's own rows (24 bisection runs), then the run; numpy (the thread count is the caller's: set OMP_NUM_THREADS
   and friends to 6) against the card, the activity compared. The rows are an eye bridge result's frames
   (``--frames``, json with ``frames``) through ``timeline.Eye``, or ``--synthetic N`` rows of the same shape. With
   ``--words`` (an ear store record), its cues through ``timeline.Ear`` (``TextW``, the V4 table) are merged in by
   time, as 0110's watch does; the offset is calibrated on the frames alone (0110 step 1's setup, Code B's 25.3 s).

    python3 validation/bench_gif_card_0114.py [--frames bear2.json [--words rec.json] | --synthetic 36364] --out x.json

Run with a grilly that has ``GIFNode`` (the card arm is skipped otherwise, and says so).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cubbyllm.ops import grilly_gif as G  # noqa: E402
from cubbyllm.selfimprove.fastlearn import Settings  # noqa: E402
from cubbyllm.selfimprove.gif import GIF  # noqa: E402
from cubbyllm.snn import timeline as TL  # noqa: E402
from cubbyllm.snn.afferent import Neurons  # noqa: E402

__wiring__ = "STANDALONE"


def equality(pieces: int = 4096, n: int = 8192, T: int = 8, seed: int = 114) -> dict:
    c = np.random.default_rng(seed).uniform(-4.0, 24.0, (pieces, n)).astype(np.float32)
    t0 = time.perf_counter()
    gif, st, want = GIF(L=16, tau=10.0, threshold=1.0, alpha=0.01), None, []
    for a in range(0, pieces, 256):
        sp, st = gif.run(np.repeat(c[a:a + 256], T, axis=0)[None], st)
        want.append(sp[0].reshape(-1, T, n).sum(1))
    want, cpu_s = np.concatenate(want), time.perf_counter() - t0
    t0 = time.perf_counter()
    got, (v, th) = G.CardGIF(L=16, tau=10.0, threshold=1.0, alpha=0.01).run_held(c, T)
    card_s = time.perf_counter() - t0
    d = np.abs(got - want)
    rel = lambda a, b: float(np.max(np.abs(a - b) / np.maximum(np.abs(b), 1e-30)))
    return {"pieces": pieces, "neurons": n, "hold": T, "top_count": float(want.max()), "reaches_L_share":
            float((want >= 16).mean()), "equal_share": float((d == 0).mean()), "max_diff": float(d.max()),
            "pairs_differing": int((d > 0).sum()), "v_rel": rel(v, st[0][0]), "theta_rel": rel(th, st[1][0]),
            "cpu_s": round(cpu_s, 2), "card_s": round(card_s, 3)}


def timed(rows: np.ndarray, card: bool, cal: np.ndarray | None = None) -> tuple[np.ndarray, dict]:
    """Calibrate on ``cal`` (default: the rows), then run the rows."""
    os.environ["CB_GIF_CARD"] = "1" if card else "0"
    nrn = Neurons(Settings())
    t0 = time.perf_counter()
    share = nrn.calibrate([rows if cal is None else cal])
    t1 = time.perf_counter()
    act = nrn.run(rows)
    t2 = time.perf_counter()
    return act, {"calibrate_s": round(t1 - t0, 3), "run_s": round(t2 - t1, 3), "total_s": round(t2 - t0, 3),
                 "offset": nrn.offset, "share": round(share, 5)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", help="an eye bridge result (json with 'frames')")
    ap.add_argument("--words", help="an ear store record (cues) to merge in, with --frames")
    ap.add_argument("--synthetic", type=int, default=0, help="this many synthetic rows instead")
    ap.add_argument("--skip-equality", action="store_true")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    rep = {"order": "0114", "threads": os.environ.get("OMP_NUM_THREADS"), "card": G.available()}
    if not rep["card"]:
        print("no GIFNode here: only the CPU arm runs", file=sys.stderr)
    if rep["card"]:
        t0 = time.perf_counter()
        G.CardGIF().run_held(np.zeros((1, 8), np.float32), 1)
        rep["first_call_s"] = round(time.perf_counter() - t0, 3)          # the pipeline builds, the device opens
    if rep["card"] and not a.skip_equality:
        rep["equality"] = equality()
        print(json.dumps(rep["equality"]), flush=True)
    cal = None
    if a.frames:
        frames = json.load(open(a.frames, encoding="utf-8"))["frames"]
        eye = TL.Eye(Settings().neurons, TL.GAIN).current(frames)
        rows, src = eye.rows, os.path.basename(a.frames)
        if a.words:
            from cubbyllm.worlds.fact_pool import V4_TABLE
            from cubbyllm.worlds.fast_words import FastWordEncoder
            cues = json.load(open(a.words, encoding="utf-8")).get("cues") or []
            ear = TL.Ear(FastWordEncoder.from_npz(str(V4_TABLE)), Settings().neurons).current(cues)
            merged, senses = TL.merge(eye, ear)
            cal, rows = eye.rows, merged.rows
            src += f" + {sum(s == 'ear' for s in senses)} words"
    else:
        rng = np.random.default_rng(110)
        rows, src = rng.normal(0.0, 1.0, (a.synthetic, Settings().neurons)).astype(np.float32), f"synthetic {a.synthetic}"
    rep["timeline"] = {"rows": int(len(rows)), "source": src}
    cpu, rep["cpu"] = timed(rows, card=False, cal=cal)
    print("cpu", rep["cpu"], flush=True)
    if rep["card"]:
        got, rep["card_arm"] = timed(rows, card=True, cal=cal)
        rep["speedup"] = round(rep["cpu"]["total_s"] / rep["card_arm"]["total_s"], 2)
        rep["same_offset"] = rep["card_arm"]["offset"] == rep["cpu"]["offset"]
        rep["activity_equal"] = bool(np.array_equal(got, cpu))
        print("card", rep["card_arm"], "speedup", rep["speedup"], "equal", rep["activity_equal"], flush=True)
    if a.out:
        json.dump(rep, open(a.out, "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
