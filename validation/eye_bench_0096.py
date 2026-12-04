"""Order 0096's measured lines, with CubeMind's own analyzer through the bridge (CPU, 6 threads): cut recall and
precision within 0.5 s on N block clips with random cuts (tests/eye/make_clip.py), the same file twice, and the speed
on a 5-minute 720p clip (frames read a second, wall time). Writes the clips to a temporary folder and deletes them.

    python validation/eye_bench_0096.py --clips 20 --out validation/logs/eye_bench_0096_<date>.json

Wired: STANDALONE -- a measurement script.
"""
from __future__ import annotations

import argparse
import json
import platform
import random
import subprocess
import tempfile
import time
from pathlib import Path

from cubbyllm.bridges import eye_client
from cubbyllm.eye import record as R

__wiring__ = "STANDALONE"
MAKE = Path(__file__).resolve().parents[1] / "tests" / "eye" / "make_clip.py"


def make(out: Path, spec: dict) -> None:
    subprocess.run([str(eye_client.python()), str(MAKE), str(out), json.dumps(spec)], check=True,
                   capture_output=True, timeout=1800)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", type=int, default=20)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = random.Random(96)
    rows, hit, found, truth = [], 0, 0, 0
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(a.clips):
            secs = rng.randint(10, 40)
            cuts, t = [], 0.0
            while True:
                t += rng.uniform(1.2, 8.0)
                if t >= secs - 0.5:
                    break
                cuts.append(round(t, 2))
            clip = Path(tmp) / f"c{i}.mp4"
            make(clip, {"secs": secs, "cuts": cuts, "seed": i})
            res = eye_client.run(str(clip))
            got = [s["start_s"] for s in R.scenes(res.get("segments") or [])[1:]]
            h = sum(any(abs(g - c) <= 0.5 for g in got) for c in cuts)
            hit, found, truth = hit + h, found + len(got), truth + len(cuts)
            rows.append({"secs": secs, "cuts": len(cuts), "found": len(got), "hit": h})
        still = Path(tmp) / "still.mp4"
        make(still, {"secs": 20, "cuts": []})
        still_scenes = len(R.scenes(eye_client.run(str(still))["segments"]))
        twice = R.dumps(eye_client.run(str(still))) == R.dumps(eye_client.run(str(still)))
        long = Path(tmp) / "long720.mp4"
        make(long, {"secs": 300, "cuts": [round(10.0 * k + 3.3, 1) for k in range(29)], "seed": 7, "w": 1280,
                    "h": 720})
        t0 = time.perf_counter()
        res = eye_client.run(str(long))
        wall = time.perf_counter() - t0
    out = {"order": "0096", "date": time.strftime("%Y-%m-%d"), "cubemind": eye_client.commit(),
           "machine": platform.processor() or platform.machine(), "threads": 6, "gpu": "none (grilly kept out)",
           "settings": R.SETTINGS, "clips": rows, "recall": round(hit / truth, 4),
           "precision": round(hit / max(found, 1), 4), "cuts_true": truth, "cuts_found": found, "hits": hit,
           "still_clip_scenes": still_scenes, "same_twice": twice,
           "long_720p": {"ok": res.get("ok"), "duration_s": res.get("duration_s"), "covered_s": res.get("covered_s"),
                         "frames_read": res.get("frames_read"), "wall_s": round(wall, 2),
                         "frames_read_per_s": round((res.get("frames_read") or 0) / wall, 1),
                         "scenes": len(R.scenes(res.get("segments") or [])), "cuts_true": 29}}
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "clips"}, indent=1))


if __name__ == "__main__":
    main()
