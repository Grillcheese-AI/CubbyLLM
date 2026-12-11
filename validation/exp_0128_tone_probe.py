"""validation/exp_0128_tone_probe.py -- order 0128: does the talk seat's state carry the user's tone?

    python3 validation/exp_0128_tone_probe.py --states [--chunks 10]   (the card, resumable, again until none is left)
    python3 validation/exp_0128_tone_probe.py --read                    (the CPU)

Rows (0113's, seed 0): GoEmotions' draw 2 (1,000 test comments, seed 1132, none of draw 1's); train's held fifth; the
single-label comments of the other four fifths with neutral capped at a ninth (the choice's fit); all single-label train
comments capped at a ninth (the refit's 26,421). ``--states``: the talk seat (the base export and talk_v3a, 0097's
trunk) on grilly2, ``hidden`` over each comment's last 256 tokens, mean and last-token pooling, ``CHUNK`` comments a
file, off the repo. ``--read``: a multinomial logistic regression over the 28 labels on standardised states; pooling and
C chosen on the held fifth by 0113's petal agreement, then refit and read once on draw 2 with 0113's ``score``.
Logs numbers only (``validation/logs/exp_0128_<tag>_<date>.json``).

Wired: STANDALONE (order 0128).
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import random
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
POOLS = ("mean", "last")
CS = (0.01, 0.1, 1.0)
CHUNK = 500
LINE = 0.597            # talk_curve_H's petal agreement on draw 2 (0113)


def plan() -> dict:
    """0113's rows, as ids ``train:<i>`` / ``test:<i>``, and the order the states are taken in."""
    import exp_0113_they_seem as E13
    from tone_data_0112 import _ge
    tr, names = _ge("train")
    te, _ = _ge("test")
    neutral = names.index("neutral")
    perm = np.random.default_rng(0).permutation(len(tr))
    held = [int(i) for i in perm[:len(tr) // 5]]
    one_rest = [int(i) for i in perm[len(tr) // 5:] if len(tr[i]["labels"]) == 1]
    yr = np.array([tr[i]["labels"][0] for i in one_rest])
    choose = [one_rest[k] for k in E13._capped(range(len(one_rest)), yr, neutral, 1 / 9, 0)]
    allone = [i for i in range(len(tr)) if len(tr[i]["labels"]) == 1]
    ya = np.array([tr[i]["labels"][0] for i in allone])
    fit = [allone[k] for k in E13._capped(range(len(allone)), ya, neutral, 1 / 9, 0)]
    first = set(random.Random(113).sample(range(len(te)), 1000))
    draw2 = sorted(random.Random(1132).sample([i for i in range(len(te)) if i not in first], 1000))
    order = [f"test:{i}" for i in draw2] + [f"train:{i}" for i in sorted(set(held) | set(choose) | set(fit))]
    return {"names": names, "tr": tr, "te": te, "held": held, "choose": choose, "fit": fit, "draw2": draw2,
            "order": order}


def text_of(p: dict, rid: str) -> str:
    split, i = rid.split(":")
    return (p["te"] if split == "test" else p["tr"])[int(i)]["text"]


def states_dir() -> pathlib.Path:
    from cubbyllm.local_paths import data_dir
    d = pathlib.Path(data_dir("probe_0128"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def states(a) -> dict:
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.local_paths import expand
    p, out_dir = plan(), states_dir()
    m = expand("$CUBBY_MODELS")
    trunk = Cubby450mTrunk(f"{m}/base450m_cont/grilly", f"{m}/base450m_cont/grilly/tokenizer.json",
                           {"talk": f"{m}/base450m_cont/talk_v3a"})
    tok, made, ms, rows = trunk.tokenizer, 0, [], p["order"]
    for c in range(0, len(rows), CHUNK):
        f = out_dir / f"chunk_{c // CHUNK:03d}.npz"
        if f.exists():
            continue
        if made >= a.chunks:
            break
        mean, last = [], []
        for rid in rows[c:c + CHUNK]:
            ids = tok.encode(text_of(p, rid) or "").ids[-256:] or tok.encode(" ").ids
            t0 = time.perf_counter()
            H = np.asarray(trunk.hidden("talk", ids), np.float32).reshape(len(ids), -1)
            ms.append(1000 * (time.perf_counter() - t0))
            mean.append(H.mean(0))
            last.append(H[-1])
        np.savez(f, mean=np.stack(mean), last=np.stack(last), ids=np.array(rows[c:c + CHUNK]))
        made += 1
        print(f.name, flush=True)
    left = sum(not (out_dir / f"chunk_{c // CHUNK:03d}.npz").exists() for c in range(0, len(rows), CHUNK))
    return {"rows": len(rows), "chunks_made": made, "chunks_left": left,
            "hidden_ms_per_comment_median": round(float(np.median(ms)), 2) if ms else None}


def fit(X, y, C):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=2000)).fit(X, y)


def reads(model, X, names) -> list:
    import exp_0113_they_seem as E13
    return [(names[j], E13._petal(names[j])) for j in model.predict(X)]


def read(a) -> dict:
    import exp_0113_they_seem as E13
    p, d = plan(), states_dir()
    files = sorted(d.glob("chunk_*.npz"))
    Z = {k: np.concatenate([np.load(f)[k] for f in files]) for k in POOLS}
    ids = [str(x) for f in files for x in np.load(f)["ids"]]
    if ids != p["order"][:len(ids)] or len(ids) < len(p["order"]):
        sys.exit(f"states: {len(ids)} of {len(p['order'])}; run --states")
    at = {rid: k for k, rid in enumerate(ids)}
    names, tr, te = p["names"], p["tr"], p["te"]

    def X(pool, rids):
        return Z[pool][[at[r] for r in rids]]

    ch = [f"train:{i}" for i in p["choose"]]
    yc = np.array([tr[i]["labels"][0] for i in p["choose"]])
    hd = [f"train:{i}" for i in p["held"]]
    hg = [[names[j] for j in tr[i]["labels"]] for i in p["held"]]
    grid = []
    for pool in POOLS:
        for C in CS:
            sc = E13.score(reads(fit(X(pool, ch), yc, C), X(pool, hd), names), hg)
            grid.append({"pool": pool, "C": C, "petal": sc["petal"], "label": sc["label"]})
            print("held", pool, C, sc["petal"], sc["label"], flush=True)
    best = max(grid, key=lambda g: (g["petal"], g["label"]))
    fr = [f"train:{i}" for i in p["fit"]]
    yf = np.array([tr[i]["labels"][0] for i in p["fit"]])
    model = fit(X(best["pool"], fr), yf, best["C"])
    dr = [f"test:{i}" for i in p["draw2"]]
    gold = [[names[j] for j in te[i]["labels"]] for i in p["draw2"]]
    t0 = time.perf_counter()
    rd = reads(model, X(best["pool"], dr), names)
    probe_ms = 1000 * (time.perf_counter() - t0) / len(dr)
    sc = E13.score(rd, gold)
    res = {"order": "0128", "date": datetime.date.today().isoformat(), "n_fit": len(fr), "n_choose": len(ch),
           "n_held": len(hd), "n_draw2": len(dr), "grid": grid, "chosen": {"pool": best["pool"], "C": best["C"]},
           "draw2": sc, "says_neutral": sum(lab == "neutral" for lab, _ in rd), "probe_ms_a_comment": round(probe_ms, 4),
           "lines": {"line": LINE, "met": sc["petal"] >= LINE, "kill": sc["petal"] < LINE}}
    print(json.dumps({k: res[k] for k in ("chosen", "lines", "says_neutral")}, indent=1), sc["petal"], sc["label"],
          flush=True)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--states", action="store_true")
    ap.add_argument("--chunks", type=int, default=10)
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args()
    if a.states == a.read:
        ap.error("one of --states or --read")
    rep = states(a) if a.states else read(a)
    LOGS.mkdir(parents=True, exist_ok=True)
    tag = "states" if a.states else "read"
    path = LOGS / f"exp_0128_{tag}_{datetime.date.today().isoformat()}.json"
    if a.states:
        log = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"order": "0128", "calls": []}
        log["calls"].append(rep)
        rep = log
        print(json.dumps(rep["calls"][-1]), flush=True)
    path.write_text(json.dumps(rep, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
