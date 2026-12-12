"""Order 0129's measurements: the card's H.264 decoder (grilly2's ``grilly.video.HardwareDecoder``, branch ``vdecode``).

    python3 validation/bench_decode_0129.py speed  <clip>... --out x.json
    python3 validation/bench_decode_0129.py frames <clip>... --out x.json [--every 30] [--luma 120]

- **speed:** every frame decoded and its planes copied out on the card (nothing comes to the host), then again with
  each frame turned into RGB there: frames a second, the CPU's share (this process's CPU time over the wall time, one
  core = 1.0), and the card's memory (Windows' ``GPU Process Memory`` counter for this process, dedicated: after the
  device opens, and the most seen while decoding, sampled about once a second).
- **frames:** the count against OpenCV's (its grab loop to the end); on every ``--every``-th frame, three RGBs two by
  two (mean and largest absolute difference, in levels of 255): ours (the card's planes through grilly2's kernel, the
  eye's BT.601 limited, which is what OpenCV uses), the exact BT.601 formula in float64 on the same planes, and
  OpenCV's; the first ``--luma`` frames' planes against ffmpeg's raw yuv420p (samples that differ).
- A file the decoder refuses: its reason, nothing else.

Run with grilly2's ``vdecode`` on PYTHONPATH and the card held (``cubbyllm.card_lock``). Wired: STANDALONE.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

__wiring__ = "STANDALONE"


def probe(path: str) -> dict:
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,profile,width,height,nb_frames,bit_rate,color_range,color_space,pix_fmt",
                        "-of", "json", path], capture_output=True, text=True)
    try:
        return (json.loads(o.stdout).get("streams") or [{}])[0]
    except ValueError:
        return {}


class CardMemory:
    """This process's dedicated memory on the card (MB), sampled in a thread through Windows' performance counter."""

    def __init__(self) -> None:
        self.samples: list[float] = []
        self._stop = threading.Event()
        self._t: threading.Thread | None = None

    def now(self) -> float | None:
        q = (f"(Get-Counter '\\GPU Process Memory(pid_{os.getpid()}_*)\\Dedicated Usage' -ErrorAction SilentlyContinue)"
             ".CounterSamples | Measure-Object -Property CookedValue -Sum | ForEach-Object Sum")
        o = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True)
        try:
            return round(float(o.stdout.strip()) / 2 ** 20, 1)
        except ValueError:
            return None

    def __enter__(self):
        def loop():
            while not self._stop.is_set():
                v = self.now()
                if v is not None:
                    self.samples.append(v)
        self._t = threading.Thread(target=loop, daemon=True)
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        if self._t:
            self._t.join()

    @property
    def peak(self) -> float | None:
        return max(self.samples) if self.samples else None


def timed(fn) -> dict:
    w0, c0 = time.perf_counter(), time.process_time()
    n = fn()
    wall, cpu = time.perf_counter() - w0, time.process_time() - c0
    return {"frames": n, "wall_s": round(wall, 3), "fps": round(n / wall, 1) if wall else None,
            "cpu_share": round(cpu / wall, 3) if wall else None}


def speed(path: str, video, C) -> dict:
    out = {"clip": Path(path).name, "probe": probe(path)}
    mem = CardMemory()
    base = mem.now()
    try:
        d = video.HardwareDecoder(path)
    except RuntimeError as e:
        return {**out, "refused": str(e)}
    out["size"], out["frames_in_file"] = list(d.size), d.frames

    def planes():
        n = 0
        while d._d.next_planes() is not None:
            n += 1
        C.synchronize()
        return n

    def rgb():
        n = 0
        for _ in video.HardwareDecoder(path):
            n += 1
        C.synchronize()
        return n
    with mem:
        out["planes"] = timed(planes)
        out["rgb"] = timed(rgb)
    out["card_mb"] = {"after_open": base, "peak_decoding": mem.peak,
                      "decoder_and_frames": round(mem.peak - base, 1) if mem.peak and base else None}
    return out


def bt601(y: np.ndarray, uv: np.ndarray) -> np.ndarray:
    """The exact BT.601 limited-range conversion in float64, chroma repeated over its 2x2 block (as the kernel and
    swscale at the same size take it): (H, W, 3) RGB in levels of 255, unclipped."""
    u = np.repeat(np.repeat(uv[:, 0::2], 2, 0), 2, 1).astype(np.float64) - 128.0
    v = np.repeat(np.repeat(uv[:, 1::2], 2, 0), 2, 1).astype(np.float64) - 128.0
    yy, cb, cr = (y.astype(np.float64) - 16.0) * 255 / 219, u * 255 / 224, v * 255 / 224
    kr, kb = 0.299, 0.114
    kg = 1 - kr - kb
    return np.stack([yy + 2 * (1 - kr) * cr, yy - 2 * kb * (1 - kb) / kg * cb - 2 * kr * (1 - kr) / kg * cr,
                     yy + 2 * (1 - kb) * cb], -1)


def frames(path: str, video, every: int, luma: int) -> dict:
    import cv2
    out = {"clip": Path(path).name, "probe": probe(path)}
    try:
        d = video.HardwareDecoder(path, matrix="bt601", full_range=False)
    except RuntimeError as e:
        return {**out, "refused": str(e)}
    w, h = d.size
    n = 0
    while d._d.next_planes() is not None:
        n += 1
    cap = cv2.VideoCapture(path)
    n_cv = 0
    while cap.grab():
        n_cv += 1
    out.update({"frames": n, "opencv_frames": n_cv, "count_equal": n == n_cv})
    cap = cv2.VideoCapture(path)
    mine = video.HardwareDecoder(path, every=every).planes()
    pairs = {"ours_vs_opencv": ([], []), "exact_vs_opencv": ([], []), "ours_vs_exact": ([], [])}
    i = 0
    while True:
        if i % every:                                    # OpenCV only steps past the frames not compared
            if not cap.grab():
                break
            i += 1
            continue
        ok, bgr = cap.read()
        if not ok:
            break
        if True:
            y, uv, _, index = next(mine)
            assert index == i
            rgb = video.nv12_to_rgb(y, uv, matrix="bt601", full_range=False)
            ours = np.rint(np.clip(rgb.numpy(), 0, 1).transpose(1, 2, 0) * 255).astype(np.int16)
            exact = np.rint(np.clip(bt601(y, uv), 0, 255)).astype(np.int16)
            ref = bgr[:, :, ::-1].astype(np.int16)
            for k, (p, q) in {"ours_vs_opencv": (ours, ref), "exact_vs_opencv": (exact, ref),
                              "ours_vs_exact": (ours, exact)}.items():
                d = np.abs(p - q)
                pairs[k][0].append(float(d.mean()))
                pairs[k][1].append(int(d.max()))
        i += 1
    for k, (means, maxes) in pairs.items():
        out[k] = {"frames_compared": len(means), "worst_mean": round(max(means), 3),
                  "mean_of_means": round(float(np.mean(means)), 3), "worst_max": max(maxes),
                  "frames_max_over_4": int(sum(m > 4 for m in maxes))}
    out["ours_vs_opencv"]["within"] = out["ours_vs_opencv"]["worst_mean"] <= 1.0 and out["ours_vs_opencv"][
        "worst_max"] <= 4
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-frames:v", str(luma), "-f", "rawvideo", "-pix_fmt",
                          "yuv420p", "-"], capture_output=True).stdout
    size = w * h * 3 // 2
    ref = [np.frombuffer(raw[k:k + size], np.uint8) for k in range(0, len(raw) - size + 1, size)]
    off_y = off_c = k = 0
    for y, uv, _, index in video.HardwareDecoder(path).planes():
        if index >= len(ref):
            break
        r = ref[index]
        off_y += int((y.reshape(-1) != r[:w * h]).sum())
        u, v = r[w * h:w * h * 5 // 4], r[w * h * 5 // 4:]
        c = uv.reshape(-1)
        off_c += int((c[0::2] != u).sum() + (c[1::2] != v).sum())
        k += 1
    out["planes_vs_ffmpeg"] = {"frames": k, "luma_samples_off": off_y, "chroma_samples_off": off_c}
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("speed", "frames"))
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--every", type=int, default=30)
    ap.add_argument("--luma", type=int, default=120)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    import grilly
    from grilly import _C as C, video
    rows = []
    for clip in a.clips:
        t0 = time.perf_counter()
        row = speed(clip, video, C) if a.what == "speed" else frames(clip, video, a.every, a.luma)
        row["took_s"] = round(time.perf_counter() - t0, 1)
        print(json.dumps(row), flush=True)
        rows.append(row)
    res = {"order": "0129", "what": a.what, "date": time.strftime("%Y-%m-%d"), "grilly": str(Path(grilly.__file__)
           .parents[2].name), "device": C.device_name() if hasattr(C, "device_name") else None,
           "machine": platform.processor(), "note": "the other sessions ran nothing on the card meanwhile (card_lock)",
           "rows": rows}
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return res


if __name__ == "__main__":
    main()
    sys.exit(0)
