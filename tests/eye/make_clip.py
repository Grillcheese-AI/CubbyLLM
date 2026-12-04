"""Writes a test clip (order 0096) in CubeMind's Python, which has OpenCV: flat-coloured blocks on a dark ground, a new
layout at each cut. Run by tests/eye/test_eye_cubemind_0096.py; no video file is kept in the repo.

    python make_clip.py <out.mp4> '{"secs": 20, "fps": 30, "cuts": [3.0, 7.5], "seed": 0, "w": 320, "h": 240}'

Plain coloured frames (one colour a frame) are not used: CubeMind's analyzer codes a frame by the signs of a fixed
projection of its grid statistics, which do not change when the whole frame only gets brighter or darker, so a cut
between two flat frames is invisible to it (order 0096's report, "Found on the way").
"""
import json
import sys

import cv2
import numpy as np

__wiring__ = "STANDALONE"

out, spec = sys.argv[1], json.loads(sys.argv[2])
fps, secs, cuts = int(spec.get("fps", 30)), float(spec["secs"]), sorted(spec.get("cuts", []))
w, h = int(spec.get("w", 320)), int(spec.get("h", 240))
rng = np.random.default_rng(int(spec.get("seed", 0)))
looks = []
for _ in range(len(cuts) + 1):
    img = np.full((h, w, 3), 30, np.uint8)
    for _ in range(3):
        bw, bh = w // 4, h // 4
        x, y = int(rng.integers(0, w - bw)), int(rng.integers(0, h - bh))
        img[y:y + bh, x:x + bw] = rng.integers(60, 255, 3)
    looks.append(img)
vw = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
for f in range(int(fps * secs)):
    vw.write(looks[sum(f / fps >= c for c in cuts)])
vw.release()
