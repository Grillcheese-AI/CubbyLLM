"""cubbyllm/eye/features.py -- order 0125: the frames Cubby's eye reads go through ResNet-18 (`cubbyllm.ops.grilly_vision`)
in place of CubeMind's grid statistics, behind ``CB_EYE_FEATURES=resnet18``. Off by default: unset, nothing here runs,
and the watch, its record and its cache key are byte-identical.

The seam: a process of its own, CubbyLLM's code under this process's Python (`sys.executable`; served, grilly2's),
reads the frames the analyzer will read (`read`: its grab / retrieve loop, every ``subsample``-th frame, up to
``max_frames``), encodes them in batches and writes them as a .npy. CubeMind's runner (`eye_runner --features`) then
hands them to the analyzer in order in place of its extractor, with ``feature_dim`` 512, and checks that the counts
agree. Why not the runner under grilly2's Python: CubeMind's optional ``grilly.nn.snn_neurons`` import would find
grilly2's LIF and move the analyzer's spiking encoder onto the card, changing its numbers. Why not a thread of the
server: the 450M seat runs on grilly2 from the chat's thread, and a watch must not share the card's queue with a
turn. The process ends with its watch, and its memory on the card with it. The cost: the file is decoded twice.

The taste: CubeMind keeps its spiking encoder's weights with the taste (`SceneAnalyzer.save`), shaped by the feature
size, so a watch with the encoder keeps its own taste files (`taste`: the prefix with ``_resnet18``).

Wired: WIRED (`cubbyllm.eye.watch`, `cubbyllm.bridges.eye_client.run`).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

__wiring__ = "WIRED"

KIND = "resnet18"
ROOT = Path(__file__).resolve().parents[2]
_FPS, _HEIGHT, _COUNT = 5, 4, 7                         # cv2.CAP_PROP_FPS, CAP_PROP_FRAME_HEIGHT, CAP_PROP_FRAME_COUNT


def on() -> bool:
    """``CB_EYE_FEATURES=resnet18``: the eye's frames through ResNet-18 (off by default)."""
    return os.environ.get("CB_EYE_FEATURES", "") == KIND


def tag() -> str:
    """The watch's ``features`` setting (part of its cache key): the encoder and where it runs, "resnet18/grilly" when
    this Python has grilly2's conv2d, else "resnet18/torch" (CPU)."""
    from ..ops import grilly_vision
    return f"{KIND}/{'grilly' if grilly_vision.available() else 'torch'}"


def taste(prefix: str | None, settings: dict) -> str | None:
    """CubeMind's taste prefix for these settings: its own files when the encoder is on."""
    return f"{prefix}_{KIND}" if prefix and settings.get("features") else prefix


def plan(cap, subsample: int, max_frames: int, cap_frames: int) -> tuple[int, int] | None:
    """The runner's own choices (`eye_runner.watch`): a frame every ``subsample`` (0: by the frame's height), up to
    ``max_frames`` (0: the whole file, up to ``cap_frames``). None when the file has no rate (it will not decode)."""
    from ..bridges.eye_runner import auto_subsample
    fps = float(cap.get(_FPS) or 0.0) if cap.isOpened() else 0.0
    if not fps:
        return None
    if subsample <= 0:
        subsample = auto_subsample(int(cap.get(_HEIGHT)), fps)
    if max_frames <= 0:
        max_frames = max(1, min(cap_frames, -(-int(cap.get(_COUNT) or 0) // subsample)))
    return subsample, max_frames


def read(cap, subsample: int, max_frames: int):
    """The frames `SceneAnalyzer.analyze_video` reads, in its order: grab every frame, retrieve every
    ``subsample``-th (the 1-based count divisible by it), stop at ``max_frames`` or the first failed read."""
    idx = got = 0
    while got < max_frames:
        if not cap.grab():
            return
        idx += 1
        if idx % subsample:
            continue
        ok, frame = cap.retrieve()
        if not ok:
            return
        got += 1
        yield frame


def encode_file(path: str, out: str, subsample: int = 0, max_frames: int = 0, cap_frames: int = 6000,
                backend: str = "auto", batch: int = 32, cap=None, encoder=None) -> dict:
    """The file's read frames -> ``out`` (.npy, (n, 512) float32) and what it cost: the encoder's load (``load_s``),
    the reading (``read_s``), the encoding (``encode_s``; ``first_s`` the first batch's, shaders and all)."""
    import numpy as np
    from ..ops.grilly_vision import Encoder
    if cap is None:
        import cv2
        cap = cv2.VideoCapture(path)
    got = plan(cap, subsample, max_frames, cap_frames)
    if got is None:
        return {"ok": False, "error": "could not decode"}
    subsample, max_frames = got
    t0 = time.perf_counter()
    enc = encoder or Encoder(backend, batch)
    times = {"load_s": time.perf_counter() - t0, "read_s": 0.0, "encode_s": 0.0, "first_s": None}
    feats, buf, frames = [], [], read(cap, subsample, max_frames)
    while True:
        t0 = time.perf_counter()
        f = next(frames, None)
        times["read_s"] += time.perf_counter() - t0
        if f is not None:
            buf.append(f)
        if buf and (f is None or len(buf) == batch):
            t0 = time.perf_counter()
            feats.append(enc.encode(buf))
            dt = time.perf_counter() - t0
            times["encode_s"] += dt
            times["first_s"] = dt if times["first_s"] is None else times["first_s"]
            buf = []
        if f is None:
            break
    cap.release()
    if not feats:
        return {"ok": False, "error": "no frames"}
    arr = np.concatenate(feats).astype(np.float32)
    np.save(out, arr)
    return {"ok": True, "n": int(arr.shape[0]), "dim": int(arr.shape[1]), "subsample": subsample,
            "max_frames": max_frames, "backend": enc.backend, "peak_mb": _peak_mb(),
            **{k: round(v or 0.0, 3) for k, v in times.items()}}


def _peak_mb() -> float | None:
    """This process's peak memory on the host (MB; psutil's peak working set or max RSS), None without psutil."""
    try:
        import psutil
        m = psutil.Process().memory_info()
        return round(float(getattr(m, "peak_wset", 0) or m.rss) / 2 ** 20, 1)
    except Exception:                                    # noqa: BLE001 -- a measurement only
        return None


def run(path: str, *, subsample: int = 0, max_frames: int = 0, cap_frames: int = 6000, timeout: float = 300.0,
        threads: int = 6) -> dict:
    """`encode_file` in a process of its own -> its dict, with ``features`` the .npy's path (the caller deletes it), or
    ``ok`` False with the error."""
    fd, npy = tempfile.mkstemp(suffix=".npy", prefix="eyef_")
    os.close(fd)
    meta = npy[:-4] + ".json"
    env = dict(os.environ, PYTHONPATH=str(ROOT), OMP_NUM_THREADS=str(threads), MKL_NUM_THREADS=str(threads),
               OPENBLAS_NUM_THREADS=str(threads), PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, "-m", "cubbyllm.eye.features", str(path), npy, meta, "--subsample", str(subsample),
           "--max-frames", str(max_frames), "--cap-frames", str(cap_frames)]
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=timeout)
        try:
            got = json.loads(Path(meta).read_text(encoding="utf-8") or "{}")
        except (OSError, ValueError):
            tail = (proc.stderr or "").strip().splitlines()[-1:] or [f"exit {proc.returncode}"]
            got = {"ok": False, "error": f"features: {tail[0][:200]}"}
    except subprocess.TimeoutExpired:
        got = {"ok": False, "error": f"features: over the time limit ({timeout:.0f} s)"}
    except OSError as e:
        got = {"ok": False, "error": f"features: {e}"[:200]}
    finally:
        Path(meta).unlink(missing_ok=True)
    if not got.get("ok"):
        Path(npy).unlink(missing_ok=True)
        return got
    return {**got, "features": npy}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="order 0125: a video's read frames through ResNet-18, as a .npy")
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("meta")
    ap.add_argument("--subsample", type=int, default=0)
    ap.add_argument("--max-frames", type=int, default=0)
    ap.add_argument("--cap-frames", type=int, default=6000)
    ap.add_argument("--backend", default="auto", choices=("auto", "grilly", "torch"))
    ap.add_argument("--batch", type=int, default=32)
    a = ap.parse_args(argv)
    try:
        got = encode_file(a.video, a.out, a.subsample, a.max_frames, a.cap_frames, a.backend, a.batch)
    except Exception as e:                               # noqa: BLE001 -- the watch says "could not watch", never more
        got = {"ok": False, "error": f"features: {type(e).__name__}: {e}"[:300]}
    Path(a.meta).write_text(json.dumps(got, sort_keys=True), encoding="utf-8")
    return 0 if got.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
