"""Writes a test clip (order 0096) in CubeMind's Python, which has OpenCV: flat-coloured blocks on a dark ground, a new
layout at each cut. Run by tests/eye/test_eye_cubemind_0096.py; no video file is kept in the repo.

    python make_clip.py <out.mp4> '{"secs": 20, "fps": 30, "cuts": [3.0, 7.5], "seed": 0, "w": 320, "h": 240}'

``"drift": px`` (order 0110; default 0, the clips above unchanged): the blocks move ``px`` pixels a frame, each on a
direction of its own, bouncing off the edges, so a scene has motion between its cuts and no jump.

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
drift = float(spec.get("drift", 0))
looks = []
for _ in range(len(cuts) + 1):
    blocks = []
    for _ in range(3):
        bw, bh = w // 4, h // 4
        x, y = int(rng.integers(0, w - bw)), int(rng.integers(0, h - bh))
        a = float(rng.uniform(0, 2 * np.pi)) if drift else 0.0      # no draw without drift: the old clips exactly
        blocks.append((x, y, bw, bh, rng.integers(60, 255, 3), np.cos(a) * drift, np.sin(a) * drift))
    looks.append(blocks)


def bounce(p, span):
    """A position moving on a line folded at both ends: no jump, unlike a wrap (a wrap is a change of its own)."""
    q = p % (2 * span)
    return int(round(q if q <= span else 2 * span - q))


def frame(blocks, k):
    img = np.full((h, w, 3), 30, np.uint8)
    for x, y, bw, bh, col, dx, dy in blocks:
        x0, y0 = bounce(x + dx * k, w - bw - 1), bounce(y + dy * k, h - bh - 1)
        img[y0:y0 + bh, x0:x0 + bw] = col
    return img


vw = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
for f in range(int(fps * secs)):
    i = sum(f / fps >= c for c in cuts)
    vw.write(frame(looks[i], f - (int(np.ceil(cuts[i - 1] * fps)) if i else 0)))
vw.release()
