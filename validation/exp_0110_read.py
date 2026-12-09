"""Order 0110, step 1's read: the timeline (`cubbyllm.snn.timeline`) on watched files, against the lines fixed in the
order, the dense control beside it.

Input: bridge results with frames (`eye_client.run(..., frames=True)` dumped as json; a synthetic clip's also carries
``true_cuts``). The neurons' offset follows 0097's rule (2% of the (row, neuron) pairs fire): calibrated on the
``--calibrate`` files and held fixed for the ``--read`` files, or with ``--per-file`` on each read file's own frames,
as the served watch does (`timeline.attach`).

    python validation/exp_0110_read.py --calibrate a.json b.json --read c.json d.json --out validation/logs/x.json

Reads, per file and pooled:
- **bursts against cuts:** a burst is a row whose firing share is over 3 times the running median of the last ``win``
  rows (the order's rule; with ``--floor`` the median floored, reported beside the literal rule). A cut is found when
  a burst lies within 0.5 s of it; a burst is away when no cut lies within 0.5 s. Against the watch record's cuts
  (0096's), and against the true cuts where a file has them.
- **event-driven:** the file cut into 1 s stretches ranked by their frames' mean change; spikes a second in the 20%
  stillest against the 20% busiest. Line: at most a quarter.
- **the dense control:** the same currents, no neurons; its "share" is the mean positive current.
- **the share of neurons firing, the cost a minute of video (ms), the hormones at three states** (rest, stressed:
  cortisol 0.9, alert: noradrenaline 0.9 and dopamine 0.8): spikes and share against rest.

Wired: STANDALONE (order 0110's read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from cubbyllm.eye import record as R                                   # noqa: E402
from cubbyllm.selfimprove.fastlearn import Settings                    # noqa: E402
from cubbyllm.snn import timeline as TL                                # noqa: E402
from cubbyllm.snn.afferent import Neurons                              # noqa: E402

__wiring__ = "STANDALONE"
NEAR, K, WIN = 0.5, 3.0, 10


def bursts(share: np.ndarray, floor: float = 0.0, win: int = WIN, k: float = K) -> list[int]:
    return [i for i in range(1, len(share))
            if share[i] > k * max(float(np.median(share[max(0, i - win):i])), floor) and share[i] > 0]


def against(times: np.ndarray, rows: list[int], cuts: list[float]) -> dict:
    bt = times[rows] if rows else np.zeros(0)
    found = sum(bool(np.any(np.abs(bt - c) <= NEAR)) for c in cuts)
    away = sum(not any(abs(b - c) <= NEAR for c in cuts) for b in bt)
    return {"cuts": len(cuts), "found": found, "bursts": len(bt), "away": int(away)}


def stillness(frames: list[dict], act_rate: np.ndarray, times: np.ndarray) -> dict:
    """Spikes (or activity) a second in the 20% stillest 1 s stretches against the 20% busiest."""
    t = np.array([f["t"] for f in frames])
    ch = np.array([f["change"] for f in frames])
    secs = np.floor(t).astype(int)
    keys = np.unique(secs)
    if len(keys) < 5:
        return {"stretches": int(len(keys))}
    change = np.array([ch[secs == s].mean() for s in keys])
    rsec = np.floor(times).astype(int)
    per = np.array([act_rate[rsec == s].sum() for s in keys])
    q = max(1, len(keys) // 5)
    order = np.argsort(change, kind="stable")
    still, busy = float(per[order[:q]].mean()), float(per[order[-q:]].mean())
    return {"stretches": int(len(keys)), "still": round(still, 3), "busy": round(busy, 3),
            "ratio": round(still / busy, 4) if busy else None}


def chems():
    from cubbyllm.affect.neurochem import Neurochemistry
    rest, stressed, alert = Neurochemistry(), Neurochemistry(), Neurochemistry()
    stressed.cortisol = 0.9
    alert.noradrenaline, alert.dopamine = 0.9, 0.8
    return {"rest": rest, "stressed": stressed, "alert": alert}


def one(res: dict, nrn: Neurons, eye: TL.Eye, floor: float, hormones: bool, per_file: bool = False) -> dict:
    fr = res["frames"]
    cur = eye.current(fr)
    if per_file:
        nrn = Neurons(nrn.s)
        TL.calibrated(fr, eye, nrn)
    times = np.array(cur.times)
    t0 = time.perf_counter()
    act = nrn.run(cur.rows)
    ms = (time.perf_counter() - t0) * 1000.0
    dense = Neurons(nrn.s, dense=True).run(cur.rows)
    minutes = max(1e-9, (times[-1] - times[0] + (times[1] - times[0] if len(times) > 1 else 0)) / 60.0)
    share = (act > 0).mean(1)
    dshare = np.maximum(dense, 0).mean(1)
    refs = {"cubemind": [s["start_s"] for s in R.scenes(res["segments"])[1:]]}
    if "true_cuts" in res:
        refs["true"] = list(res["true_cuts"])
    out = {"offset": round(nrn.offset, 6), "frames": len(fr), "minutes": round(minutes, 3), "ms": round(ms, 1), "ms_a_minute": round(ms / minutes, 1),
           "share": round(float(share.mean()), 4), "spikes": int(act.sum())}
    for ref, cuts in refs.items():
        out[ref] = {"snn": against(times, bursts(share), cuts), "snn_floored": against(times, bursts(share, floor), cuts),
                    "dense": against(times, bursts(dshare), cuts)}
    out["event"] = {"snn": stillness(fr, act.sum(1), times), "dense": stillness(fr, np.maximum(dense, 0).sum(1), times)}
    if hormones:
        base = act.sum()
        out["hormones"] = {k: {"spikes_vs_rest": round(float(nrn.run(cur.rows, c).sum() / max(base, 1)), 4),
                               "modulation": [round(x, 4) for x in nrn.modulation(c)]} for k, c in chems().items()}
    return out


def pool(rows: list[dict], ref: str, arm: str) -> dict:
    got = [r[ref][arm] for r in rows if ref in r]
    c, f, b, a = (sum(g[k] for g in got) for k in ("cuts", "found", "bursts", "away"))
    return {"files": len(got), "cuts": c, "found": f, "bursts": b, "away": a,
            "found_share": round(f / c, 4) if c else None, "away_share": round(a / b, 4) if b else None,
            "line": bool(c and b and f / c >= 0.9 and a / b <= 0.2), "kill": bool(c and f / c < 0.7)}


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibrate", nargs="+", required=True)
    ap.add_argument("--read", nargs="+", required=True)
    ap.add_argument("--gain", type=float, default=TL.GAIN)
    ap.add_argument("--floor", type=float, default=Settings().rest)
    ap.add_argument("--neurons", type=int, default=Settings().neurons)
    ap.add_argument("--hormones", action="store_true")
    ap.add_argument("--per-file", action="store_true", help="calibrate the offset on each read file's own frames")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    load = lambda p: json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    nrn, eye = Neurons(Settings(neurons=a.neurons)), TL.Eye(a.neurons, a.gain)
    share = nrn.calibrate([eye.current(load(p)["frames"]).rows for p in a.calibrate])
    files = {pathlib.Path(p).stem: one(load(p), nrn, eye, a.floor, a.hormones, a.per_file) for p in a.read}
    rows = list(files.values())
    rep = {"order": "0110", "step": 1, "gain": a.gain, "floor": a.floor, "neurons": a.neurons, "rule": [K, WIN, NEAR], "per_file": a.per_file,
           "calibrated": {"files": [pathlib.Path(p).stem for p in a.calibrate], "offset": round(nrn.offset, 6),
                          "share": round(share, 4)},
           "pooled": {ref: {arm: pool(rows, ref, arm) for arm in ("snn", "snn_floored", "dense")}
                      for ref in ("cubemind", "true") if any(ref in r for r in rows)},
           "event": {arm: [r["event"][arm].get("ratio") for r in rows] for arm in ("snn", "dense")},
           "files": files}
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({"calibrated": rep["calibrated"], "pooled": rep["pooled"], "event": rep["event"]}, indent=1))
    return rep


if __name__ == "__main__":
    main()
