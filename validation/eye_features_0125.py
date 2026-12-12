"""Order 0125's measured lines: ResNet-18 as the eye's encoder (`cubbyllm.ops.grilly_vision`, `cubbyllm.eye.features`).
Run under grilly2's Python (it has grilly2, torch, torchvision and OpenCV), from the repo's root; the card is shared,
so say so in both inboxes first. Each step writes its JSON; counts and times only.

    equality  64 frames spread over `bear2` (0110's hour, from the CubeMind checkout's data folder unless --video):
              each embedding against torchvision's resnet18 with the same weights on CPU torch (line: within 1e-3
              relative L2), grilly2's composed path against its torch run; the time a frame on each, the first call,
              the process's peak host memory and the card memory the process holds (Windows' GPU counters).
    speed     0096's 5-minute 720p clip (its spec: 29 cuts, seed 7), watched through the bridge with the encoder in
              (the gate: at most 60 s) and without it (today's arm, measured beside it); cuts found within 0.5 s.
    held      0110's held read with the encoder (reported, not gated): Code B's clips (`$CUBBY_EYE_STORE/clips_0110`,
              seeds 2001-2006 held, 1000-1007 calibration) watched with frames at step 1's own settings (subsample,
              max frames, seed from its dumps in `frames_0110`), the dumps kept in `frames_0125`; then
              `exp_0110_read.py` on both arms as step 1 read it (per-file offsets, floor 0.02): cuts found and
              bursts away against the true cuts. Step 1's gain (10) was fixed on the grid statistics' scale, so the
              encoder arm's gain is also chosen on the calibration clips alone (the most cuts found with at most 20%
              of bursts away, from 10, 30, 100, 300, 1000) and the held clips read once at it. `--no-watch` reads
              the dumps already in `frames_0125` (no card).

    python validation/eye_features_0125.py equality --out validation/logs/eye_features_0125_equality_<date>.json
    python validation/eye_features_0125.py speed --out validation/logs/eye_features_0125_speed_<date>.json
    python validation/eye_features_0125.py held --out validation/logs/eye_features_0125_held_<date>.json

Wired: STANDALONE -- a measurement script.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import platform
import subprocess
import sys
import tempfile
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from cubbyllm.bridges import eye_client                                # noqa: E402
from cubbyllm.eye import features as FE, record as R                   # noqa: E402
from cubbyllm.ops import grilly_vision as V                            # noqa: E402

__wiring__ = "STANDALONE"
MAKE = pathlib.Path(__file__).resolve().parents[1] / "tests" / "eye" / "make_clip.py"
LONG = {"secs": 300, "cuts": [round(10.0 * k + 3.3, 1) for k in range(29)], "seed": 7, "w": 1280, "h": 720}


def card_mb(pid: int | None = None) -> float | None:
    """The card memory (dedicated, MB) a process holds now, from Windows' GPU process counters; None elsewhere."""
    if os.name != "nt":
        return None
    cmd = (f"(Get-Counter '\\GPU Process Memory(pid_{pid or os.getpid()}_*)\\Dedicated Usage' -ErrorAction Stop)"
           ".CounterSamples | Measure-Object CookedValue -Sum | ForEach-Object Sum")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=60)
        return round(float(out.stdout.strip()) / 2 ** 20, 1)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _rel(a, b) -> np.ndarray:
    return np.linalg.norm(a - b, axis=1) / np.linalg.norm(b, axis=1)


def _timed(enc, frames, batch) -> tuple[np.ndarray, float, float]:
    """-> (rows, the first batch's seconds, the seconds a frame over the rest)."""
    t0 = time.perf_counter()
    first = enc.encode(frames[:batch])
    t1 = time.perf_counter()
    rest = enc.encode(frames[batch:])
    t2 = time.perf_counter()
    return np.concatenate([first, rest]), t1 - t0, (t2 - t1) / max(1, len(frames) - batch)


def equality(a) -> dict:
    import cv2
    import torch
    import torchvision
    torch.set_num_threads(6)
    video = a.video or str(pathlib.Path(eye_client.checkout() or ".", "data", "bear2.mp4"))
    cap = cv2.VideoCapture(video)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    frames = list(FE.read(cap, max(1, total // a.frames), a.frames))
    cap.release()
    h, w = frames[0].shape[:2]
    m = torchvision.models.resnet18()
    m.load_state_dict(torch.load(V.weights_path(), map_location="cpu", weights_only=True))
    m.fc = torch.nn.Identity()
    m.eval()
    with torch.no_grad():
        ref = np.concatenate([m(V.prepare(torch, torch.nn.functional, frames[i:i + 8])).numpy()
                              for i in range(0, len(frames), 8)])
    ref /= np.linalg.norm(ref, axis=1, keepdims=True)
    W = V.load()
    t0 = time.perf_counter()
    cpu = V.Encoder("torch", a.batch, W)
    cpu_load = time.perf_counter() - t0
    cpu_rows, cpu_first, cpu_frame = _timed(cpu, frames, a.batch)
    out = {"order": "0125", "step": "equality", "date": time.strftime("%Y-%m-%d"), "frames": len(frames),
           "size": [w, h], "file_frames": total, "every": max(1, total // a.frames), "batch": a.batch,
           "torch": {"version": torch.__version__, "load_s": round(cpu_load, 3), "first_batch_s": round(cpu_first, 3), "s_a_frame": round(cpu_frame, 4),
                     "vs_torchvision": {"max": float(_rel(cpu_rows, ref).max()), "mean": float(_rel(cpu_rows, ref).mean())}},
           "grilly": None}
    if V.available() and not a.cpu_only:
        t0 = time.perf_counter()
        gpu = V.Encoder("grilly", a.batch, W)
        load = time.perf_counter() - t0
        held_after_load = card_mb()
        rows, first, frame = _timed(gpu, frames, a.batch)
        out["grilly"] = {"load_s": round(load, 3), "first_batch_s": round(first, 3), "s_a_frame": round(frame, 4),
                         "vs_torchvision": {"max": float(_rel(rows, ref).max()), "mean": float(_rel(rows, ref).mean())},
                         "vs_torch": {"max": float(_rel(rows, cpu_rows).max()), "mean": float(_rel(rows, cpu_rows).mean())},
                         "card_mb_after_load": held_after_load, "card_mb_after_run": card_mb()}
    out["line"] = {"within_1e-3": out["torch"]["vs_torchvision"]["max"] < 1e-3 and (
        out["grilly"] is None or out["grilly"]["vs_torchvision"]["max"] < 1e-3)}
    out["peak_host_mb"] = FE._peak_mb()
    return out


def _cuts_found(res: dict, cuts: list) -> int:
    got = [s["start_s"] for s in R.scenes(res.get("segments") or [])[1:]]
    return sum(any(abs(g - c) <= 0.5 for g in got) for c in cuts)


def speed(a) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        long = pathlib.Path(tmp) / "long720.mp4"
        subprocess.run([str(eye_client.python()), str(MAKE), str(long), json.dumps(LONG)], check=True,
                       capture_output=True, timeout=1800)
        arms = {}
        for name, feats in (("encoder", FE.tag()), ("today", None)):
            t0 = time.perf_counter()
            res = eye_client.run(str(long), features=feats)
            wall = time.perf_counter() - t0
            arms[name] = {"ok": res.get("ok"), "error": res.get("error"), "wall_s": round(wall, 2),
                          "frames_read": res.get("frames_read"), "covered_s": res.get("covered_s"),
                          "scenes": len(R.scenes(res.get("segments") or [])),
                          "cuts_found": _cuts_found(res, LONG["cuts"]), "encoder": res.get("encoder")}
    enc = arms["encoder"]
    return {"order": "0125", "step": "speed", "date": time.strftime("%Y-%m-%d"), "features": FE.tag(),
            "machine": platform.processor() or platform.machine(), "threads": 6, "cubemind": eye_client.commit(),
            "clip": {k: v for k, v in LONG.items() if k != "cuts"} | {"cuts": len(LONG["cuts"])}, "arms": arms,
            "gate": {"line_s": 60.0, "met": bool(enc["ok"] and enc["wall_s"] <= 60.0)}}


NAMES = [f"cal{i}" for i in range(8)] + [f"held{i}" for i in range(6)]


def held(a) -> dict:
    from cubbyllm.local_paths import value
    import exp_0110_read as E
    store = pathlib.Path(value("CUBBY_EYE_STORE"))
    clips, before, after = store / "clips_0110", store / "frames_0110", store / "frames_0125"
    after.mkdir(exist_ok=True)
    old = pathlib.Path(a.out)                                        # --no-watch keeps the card run's timings
    enc = json.loads(old.read_text(encoding="utf-8")).get("watched", {}) if a.no_watch and old.exists() else {}
    for name in ([] if a.no_watch else NAMES):
        ref = json.loads((before / f"{name}.json").read_text(encoding="utf-8"))
        t0 = time.perf_counter()
        res = eye_client.run(str(clips / f"{name}.mp4"), frames=True, subsample=ref["subsample"],
                             max_frames=ref["max_frames"], seed=ref["seed"], features=FE.tag())
        if not res.get("ok"):
            raise SystemExit(f"{name}: {res.get('error')}")
        res["true_cuts"] = json.loads((clips / f"{name}.cuts.json").read_text(encoding="utf-8"))
        (after / f"{name}.json").write_text(json.dumps(res), encoding="utf-8")
        enc[name] = {"wall_s": round(time.perf_counter() - t0, 2), "frames": len(res["frames"]),
                     "same_frames": len(res["frames"]) == len(ref["frames"]), "encode_s": res["encoder"]["encode_s"]}
    import contextlib
    import io

    def read(d, names, gain=10.0):
        with contextlib.redirect_stdout(io.StringIO()):
            return E.main(["--per-file", "--floor", "0.02", "--gain", str(gain),
                           "--calibrate", *[str(d / f"{n}.json") for n in NAMES[:8]],
                           "--read", *[str(d / f"{n}.json") for n in names]])

    arms = {}
    for arm, d in (("today", before), ("encoder", after)):
        got = read(d, NAMES[8:])
        arms[arm] = {"true": got["pooled"]["true"], "files": {k: v.get("true") for k, v in got["files"].items()}}
    sweep = {}
    for g in (10.0, 30.0, 100.0, 300.0, 1000.0):                 # the calibration clips only
        v = read(after, NAMES[:8], g)["pooled"]["true"]["snn_floored"]
        sweep[g] = {"found": f"{v['found']}/{v['cuts']}", "away": f"{v['away']}/{v['bursts']}", "line": bool(v["line"]),
                    "_f": v["found"], "_ok": v["away"] <= 0.2 * max(1, v["bursts"]) and v["bursts"] > 0}
    gain = max((g for g in sweep if sweep[g]["_ok"]), key=lambda g: sweep[g]["_f"], default=10.0)
    refit = read(after, NAMES[8:], gain)["pooled"]["true"]
    arms["encoder, gain refit on calibration"] = {"gain": gain, "true": refit}
    sweep = {g: {k: v for k, v in r.items() if not k.startswith("_")} for g, r in sweep.items()}
    t = {arm: arms[arm]["true"]["snn_floored"] for arm in arms}
    return {"order": "0125", "step": "held", "date": time.strftime("%Y-%m-%d"), "features": FE.tag(),
            "cubemind": eye_client.commit(), "read": "exp_0110_read --per-file --floor 0.02, true cuts of held0-5",
            "watched": enc, "encoder gain on the calibration clips": sweep, "arms": arms,
            "line (0110's, reported)": {arm: {"found": f"{v['found']}/{v['cuts']}", "away": f"{v['away']}/{v['bursts']}",
                                              "pass": bool(v["line"])} for arm, v in t.items()}}


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("equality", "speed", "held"))
    ap.add_argument("--video", default=None)
    ap.add_argument("--frames", type=int, default=64)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--cpu-only", action="store_true", help="equality: no grilly2 arm (a dry run off the card)")
    ap.add_argument("--no-watch", action="store_true", help="held: read the dumps already in frames_0125 (no card)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = {"equality": equality, "speed": speed, "held": held}[a.step](a)
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main()
