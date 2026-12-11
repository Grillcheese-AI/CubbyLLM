"""Order 0114's small calls, CPU against the card (reported, not gated): a 0053 day (the encoder's calibration over
500 trunk-sized states, then one state a request) and 0097's text turns (20 word rows a call, 100 turns). Synthetic
states and rows of the real sizes; the outputs compared.

    OMP_NUM_THREADS=6 python3 validation/bench_gif_small_0114.py
"""
__wiring__ = "STANDALONE"

import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cubbyllm.selfimprove.fastlearn import Encoder, Settings
from cubbyllm.snn.afferent import Neurons

def arm(card):
    os.environ["CB_GIF_CARD"] = "1" if card else "0"
    rng = np.random.default_rng(53)
    s = Settings()
    # 0053: calibration over a day's states (30 bisection runs), then one state a request
    enc = Encoder(1024, s, seed=0)
    H = rng.normal(size=(500, 1024)).astype(np.float32)
    t0 = time.perf_counter(); enc.calibrate(H); t1 = time.perf_counter()
    acts = [enc(h) for h in H]; t2 = time.perf_counter()
    # 0097: a turn of 20 words (rows), 100 turns, one call each
    nrn = Neurons(s, offset=-0.3)
    turns = [rng.normal(0, 1, (20, 8192)).astype(np.float32) for _ in range(100)]
    t3 = time.perf_counter(); outs = [nrn.run(t) for t in turns]; t4 = time.perf_counter()
    return {"day_calibrate_s": round(t1 - t0, 3), "day_request_ms": round((t2 - t1) * 1000 / len(H), 3),
            "turn_ms": round((t4 - t3) * 1000 / len(turns), 3)}, np.stack(acts), outs

cpu, a, o = arm(False)
card, b, p = arm(True)
rep = {"order": "0114", "threads": os.environ.get("OMP_NUM_THREADS"), "cpu": cpu, "card": card,
       "equal": bool(np.array_equal(a, b) and all(np.array_equal(x, y) for x, y in zip(o, p)))}
print(json.dumps(rep))
json.dump(rep, open("validation/logs/bench_gif_card_0114_small_2026-12-10.json", "w"), indent=1)
