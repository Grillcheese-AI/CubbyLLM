"""Order 0130, step 3's read (H-S17): the brake on 0110's clips, the offset calibrated on another clip and frozen.

    python validation/exp_0130_balance.py --calibrate cal0.json --read held0.json ... --hour bear2.json --out x.json

Inputs are 0110's bridge results with frames (`eye_client.run(..., frames=True)` dumped as json; a synthetic clip's
carries ``true_cuts``). The eye's currents are 0110's (`timeline.Eye`, gain 10, seed 110). The offset is 0097's rule
(2% of the (frame, neuron) pairs fire) on the ``--calibrate`` files, then frozen. Each ``--read`` file is read three
ways:
- **frozen:** the frozen offset alone (the comparison the order asks for);
- **brake:** the frozen offset with ``CB_SNN_HOMEOSTASIS=1``, a fresh brake each clip (no per-clip anything);
- **per-file:** 0110's own reading, the offset calibrated on each clip's frames (reported beside, the reference).

Per clip: the rest share (the share of (frame, neuron) pairs that fire; line 1% to 4%) and the cut read: 0110's
floored burst rule against the true cuts (line: at least 90% of cuts found, at most 20% of bursts away), pooled over
the files. The brake's state (its lowest and highest ``b``, its gain at the end).

``--hour``: one long file (bear2, an hour at 10 frames a second), streamed in chunks with the membrane carried, read
frozen, braked, and braked with ``CB_UNIT_SURVIVAL=1``: the share each minute (how many minutes in 1% to 4%), the units
that never fired, that were ever silent for ``Survival.silent`` frames in a row or saturated for ``Survival.sat``, and
the units retired, revived and latent at the end. Its cuts are 0096's (cubemind's), reported beside: no true cuts.

Wired: STANDALONE (order 0130's read).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from cubbyllm.eye import record as R                                   # noqa: E402
from cubbyllm.selfimprove.fastlearn import Settings                    # noqa: E402
from cubbyllm.selfimprove.gif import GIF                               # noqa: E402
from cubbyllm.snn import homeostasis as H                              # noqa: E402
from cubbyllm.snn import timeline as TL                                # noqa: E402
from cubbyllm.snn.afferent import Neurons                              # noqa: E402
from exp_0110_read import against, bursts                              # noqa: E402

__wiring__ = "STANDALONE"
LO, HI, FOUND, AWAY = 0.01, 0.04, 0.90, 0.20


def load(p: str) -> dict:
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def flags(brake: bool, survival: bool = False) -> None:
    os.environ["CB_SNN_HOMEOSTASIS"] = "1" if brake else "0"
    os.environ["CB_UNIT_SURVIVAL"] = "1" if survival else "0"


def read_clip(res: dict, eye: TL.Eye, s: Settings, frozen: float) -> dict:
    fr = res["frames"]
    cur = eye.current(fr)
    times = np.array(cur.times)
    cuts = list(res.get("true_cuts") or [])
    out = {"frames": len(fr)}
    for arm in ("frozen", "brake", "per_file"):
        flags(arm == "brake")
        n = Neurons(s, offset=frozen if arm != "per_file" else 0.0)
        if arm == "per_file":
            TL.calibrated(fr, eye, n)
        act = n.run(cur.rows)
        share = (act > 0).mean(1)
        got = {"offset": round(n.offset, 6), "share": round(float(share.mean()), 5)}
        got["in_line"] = LO <= got["share"] <= HI
        if cuts:
            got["true"] = against(times, bursts(share, s.rest), cuts)
        if arm == "brake":
            br = n.homeo.brakes[0]
            got["brake"] = {"b_min": min(br.trace), "b_max": max(br.trace), "gain_end": round(br.gain, 4)}
        out[arm] = got
    flags(False)
    return out


def pool(files: dict) -> dict:
    out = {}
    for arm in ("frozen", "brake", "per_file"):
        rows = [f[arm] for f in files.values()]
        tr = [r["true"] for r in rows if "true" in r]
        c, fd, b, aw = (sum(t[k] for t in tr) for k in ("cuts", "found", "bursts", "away"))
        p = {"clips": len(rows), "in_line": sum(r["in_line"] for r in rows),
             "share_min": min(r["share"] for r in rows), "share_max": max(r["share"] for r in rows)}
        if tr:
            p.update(cuts=c, found=fd, bursts=b, away=aw, found_share=round(fd / max(1, c), 4),
                     away_share=round(aw / max(1, b), 4))
            p["cut_line"] = p["found_share"] >= FOUND and p["away_share"] <= AWAY
        out[arm] = p
    return out


def stream(rows: np.ndarray, s: Settings, offset: float, homeo: H.Homeostasis | None, chunk: int = 2048):
    """One timeline over `rows`, a chunk at a time, the membrane carried -> per-row share and counts' summaries,
    never the whole activity at once."""
    gif, carry = GIF(L=s.L, tau=s.gif_tau, threshold=1.0, alpha=s.alpha), [None]
    full = s.L * s.T

    def step(blk, state):
        spikes, st = gif.run(np.repeat(blk, s.T, axis=0)[None], state if state is not None else carry[0])
        carry[0] = st
        return spikes[0].reshape(len(blk), s.T, -1).sum(1), st

    n = rows.shape[1]
    share = np.zeros(len(rows), np.float32)
    ever = np.zeros(n, bool)
    sil_run, sat_run = np.zeros(n, np.int32), np.zeros(n, np.int32)
    sil_long, sat_long = np.zeros(n, bool), np.zeros(n, bool)
    sv = H.Survival(n, s.L, s.T)                       # only its thresholds: the run lengths counted here
    for a in range(0, len(rows), chunk):
        blk = rows[a:a + chunk]
        act = homeo.run(step, blk, offset) if homeo is not None else step(blk + np.float32(offset), None)[0]
        fired = act > 0
        share[a:a + len(blk)] = fired.mean(1)
        ever |= fired.any(0)
        for r, f in zip(act, fired):
            sil_run = np.where(f, 0, sil_run + 1)
            sat_run = np.where(r >= full, sat_run + 1, 0)
            sil_long |= sil_run >= sv.silent
            sat_long |= sat_run >= sv.sat
    return share, {"never_fired": round(float((~ever).mean()), 4), "silent_long": round(float(sil_long.mean()), 4),
                   "saturated_long": round(float(sat_long.mean()), 4)}


def read_hour(res: dict, eye: TL.Eye, s: Settings, frozen: float) -> dict:
    fr = res["frames"]
    cur = eye.current(fr)
    times = np.array(cur.times)
    cuts = [x["start_s"] for x in R.scenes(res["segments"])[1:]]
    minute = np.floor((times - times[0]) / 60.0).astype(int)
    out = {"frames": len(fr), "minutes": int(minute.max()) + 1}
    for arm in ("frozen", "brake", "brake_survival"):
        t0 = time.perf_counter()
        homeo = None if arm == "frozen" else H.Homeostasis(s.neurons, s.L, s.T, s.rest, brake=True,
                                                           survival=arm == "brake_survival")
        share, units = stream(cur.rows, s, frozen, homeo)
        per_min = np.array([share[minute == m].mean() for m in range(out["minutes"])])
        got = {"share": round(float(share.mean()), 5), "minute_min": round(float(per_min.min()), 5),
               "minute_max": round(float(per_min.max()), 5),
               "minutes_in_line": int(((per_min >= LO) & (per_min <= HI)).sum()), **units,
               "cubemind": against(times, bursts(share, s.rest), cuts), "s": round(time.perf_counter() - t0, 1)}
        if homeo is not None:
            got.update(homeo.report())
        out[arm] = got
        print(arm, json.dumps({k: v for k, v in got.items() if k != "cubemind"}), flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibrate", nargs="+", required=True)
    ap.add_argument("--read", nargs="*", default=[])
    ap.add_argument("--hour", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    s = Settings()
    eye = TL.Eye(s.neurons, TL.GAIN)
    flags(False)
    cal = Neurons(s)
    cal.calibrate([eye.current(load(p)["frames"]).rows for p in a.calibrate])
    frozen = cal.offset
    log = {"order": "0130", "step": 3, "hypothesis": "H-S17", "rest": s.rest, "line_share": [LO, HI],
           "line_cuts": {"found": FOUND, "away": AWAY}, "rule": "0110's floored burst rule (floor = rest)",
           "calibrated": {"files": [pathlib.Path(p).stem for p in a.calibrate], "offset": round(frozen, 6)},
           "brake": {k: getattr(H.Brake(), k) for k in ("lo", "hi", "tau", "up", "down", "b_min", "b_max")},
           "survival": {k: getattr(H.Survival(1), k) for k in ("sat", "silent", "loss", "floor", "revive", "revived")},
           "files": {}}
    for p in a.read:
        log["files"][pathlib.Path(p).stem] = got = read_clip(load(p), eye, s, frozen)
        print(pathlib.Path(p).stem, {k: (v["share"], v.get("true")) for k, v in got.items() if isinstance(v, dict)}, flush=True)
    if a.read:
        log["pooled"] = pool(log["files"])
        b = log["pooled"]["brake"]
        log["line"] = b["in_line"] == b["clips"] and b.get("cut_line", False)
        log["kill"] = not log["line"]
        print(json.dumps(log["pooled"]), "line", log["line"], flush=True)
    if a.hour:
        log["hour"] = {pathlib.Path(a.hour).stem: read_hour(load(a.hour), eye, s, frozen)}
    pathlib.Path(a.out).write_text(json.dumps(log, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
