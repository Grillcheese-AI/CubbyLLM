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

Order 0129 (``CB_EYE_DECODE=vulkan``, `encode_card`): the frames are decoded on the card (`cubbyllm.ops.grilly_video`)
and every feature is computed there, CubeMind's grid statistics (``kind`` "grid", 104 wide) or the ResNet; the result
carries the file's timeline, so the runner opens no file (`eye_runner --timeline`). A file the card's decoder refuses
comes back ``ok`` False with ``refused`` (grilly2's reason), and the caller reads it with OpenCV.

The taste: CubeMind keeps its spiking encoder's weights with the taste (`SceneAnalyzer.save`), shaped by the feature
size, so a watch with the encoder keeps its own taste files (`taste`: the prefix with ``_resnet18``).

Wired: WIRED (`cubbyllm.eye.watch`, `cubbyllm.bridges.eye_client.run`; `encode_card` behind ``CB_EYE_DECODE=vulkan``).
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


def encode_card(path: str, out: str, subsample: int = 0, max_frames: int = 0, cap_frames: int = 6000,
                kind: str = "grid", batch: int = 32, reader=None, encoder=None) -> dict:
    """Order 0129: the read frames decoded on the card, their features computed there -> ``out`` (.npy) and the file's
    ``timeline``; ``refused`` (and ``ok`` False) when the card's decoder does not read the file."""
    import numpy as np
    from ..ops import grilly_video as GV
    if reader is None:
        if not GV.available():                           # a grilly without the decoder (v1, or grilly2 before it)
            return {"ok": False, "refused": "this Python's grilly has no hardware decoder", "error": "no decoder"}
        try:
            reader = GV.Reader(path)
        except RuntimeError as e:                        # grilly2's refusal, by name: the caller reads it with OpenCV
            return {"ok": False, "refused": str(e)[:300], "error": f"the card's decoder refused it: {e}"[:300]}
    got = plan(reader, subsample, max_frames, cap_frames)
    if got is None:
        return {"ok": False, "error": "could not decode"}
    subsample, max_frames = got
    t0 = time.perf_counter()
    if kind == KIND:
        from ..ops.grilly_vision import Encoder, prepare_rgb
        enc = encoder or Encoder("grilly", batch)
    else:                                                # grid statistics: a few whole frames at a time, 64 MB
        enc, step = None, max(1, min(batch, (64 << 20) // max(1, reader.width * reader.height * 12)))
    times = {"load_s": time.perf_counter() - t0, "read_s": 0.0, "encode_s": 0.0, "first_s": None}
    feats, buf, frames = [], [], reader.rgb(subsample, max_frames)
    while True:
        t0 = time.perf_counter()
        f = next(frames, None)
        times["read_s"] += time.perf_counter() - t0
        t0 = time.perf_counter()
        if f is not None:                                # the ResNet keeps each frame at 224 x 224, never whole
            buf.append(prepare_rgb(enc.lib, enc.F, [f]) if enc is not None else f)
        if buf and (f is None or len(buf) == (batch if enc is not None else step)):
            feats.append(enc.encode_prepared(buf) if enc is not None else GV.grid_frames(buf))
            times["first_s"] = time.perf_counter() - t0 if times["first_s"] is None else times["first_s"]
            buf = []
        times["encode_s"] += time.perf_counter() - t0
        if f is None:
            break
    if not feats:
        return {"ok": False, "error": "no frames"}
    arr = np.concatenate(feats).astype(np.float32)
    np.save(out, arr)
    return {"ok": True, "n": int(arr.shape[0]), "dim": int(arr.shape[1]), "subsample": subsample,
            "max_frames": max_frames, "backend": "grilly", "decoder": GV.KIND, "kind": kind,
            "timeline": reader.timeline(), "peak_mb": _peak_mb(),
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
        threads: int = 6, decode: str | None = None, kind: str = KIND) -> dict:
    """`encode_file` (``decode`` "vulkan": `encode_card`, ``kind`` "grid" or "resnet18") in a process of its own ->
    its dict, with ``features`` the .npy's path (the caller deletes it), or ``ok`` False with the error."""
    fd, npy = tempfile.mkstemp(suffix=".npy", prefix="eyef_")
    os.close(fd)
    meta = npy[:-4] + ".json"
    path_ = os.pathsep.join([str(ROOT)] + ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else []))
    env = dict(os.environ, PYTHONPATH=path_, OMP_NUM_THREADS=str(threads), MKL_NUM_THREADS=str(threads),
               OPENBLAS_NUM_THREADS=str(threads), PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, "-m", "cubbyllm.eye.features", str(path), npy, meta, "--subsample", str(subsample),
           "--max-frames", str(max_frames), "--cap-frames", str(cap_frames)]
    if decode:
        cmd += ["--decode", decode, "--kind", kind]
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
    ap = argparse.ArgumentParser(description="orders 0125, 0129: a video's read frames' features, as a .npy")
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("meta")
    ap.add_argument("--subsample", type=int, default=0)
    ap.add_argument("--max-frames", type=int, default=0)
    ap.add_argument("--cap-frames", type=int, default=6000)
    ap.add_argument("--backend", default="auto", choices=("auto", "grilly", "torch"))
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--decode", default=None, choices=("vulkan",), help="order 0129: decode on the card")
    ap.add_argument("--kind", default=KIND, choices=(KIND, "grid"), help="with --decode: the features computed there")
    a = ap.parse_args(argv)
    try:
        if a.decode:
            got = encode_card(a.video, a.out, a.subsample, a.max_frames, a.cap_frames, a.kind, a.batch)
        else:
            got = encode_file(a.video, a.out, a.subsample, a.max_frames, a.cap_frames, a.backend, a.batch)
    except Exception as e:                               # noqa: BLE001 -- the watch says "could not watch", never more
        got = {"ok": False, "error": f"features: {type(e).__name__}: {e}"[:300]}
    Path(a.meta).write_text(json.dumps(got, sort_keys=True), encoding="utf-8")
    return 0 if got.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
