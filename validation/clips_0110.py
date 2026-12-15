"""Order 0110's synthetic clips, made again from their specs: the six held clips (seeds 2001-2006, 60 s each; never used
to set anything) and the eight calibration clips (seeds 1000-1007, 40 s each), all 640 x 360 at 30 fps, through
``tests/eye/make_clip.py``. The true cut times are drawn from the seed: ``n`` uniform times in [1, secs - 1], rounded
to 0.01 s, sorted, and a cut within 0.6 s of the one before it dropped.

    python validation/clips_0110.py <out dir> [--held] [--cal] [--specs]

``--specs`` prints the specs (cut times and drift) as JSON without making a clip. Each clip's true cuts are also
written beside it as ``<name>.cuts.json``.

Wired: STANDALONE (order 0110's read; order 0125 reads the same clips).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys

import numpy as np

__wiring__ = "STANDALONE"
HELD = [(3, 1), (8, 3), (15, 2), (25, 4), (40, 1), (60, 3)]                     # cuts a minute, drift px a frame
CAL = [(4, 0), (12, 1), (30, 2), (60, 3), (8, 4), (20, 6), (2, 2), (45, 1)]


def cuts(seed: int, per_min: int, secs: float) -> list:
    rng = np.random.default_rng(seed)
    c = sorted(float(round(x, 2)) for x in rng.uniform(1.0, secs - 1.0, max(1, int(per_min * secs / 60))))
    return [x for k, x in enumerate(c) if k == 0 or x - c[k - 1] > 0.6]


def specs(held: bool = True, cal: bool = True) -> dict:
    out = {}
    for on, name, table, seed0, secs in ((held, "held", HELD, 2001, 60.0), (cal, "cal", CAL, 1000, 40.0)):
        if on:
            for i, (per_min, drift) in enumerate(table):
                out[f"{name}{i}"] = {"secs": secs, "fps": 30, "cuts": cuts(seed0 + i, per_min, secs), "seed": seed0 + i,
                                     "w": 640, "h": 360, "drift": drift, "per_min": per_min}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?")
    ap.add_argument("--held", action="store_true")
    ap.add_argument("--cal", action="store_true")
    ap.add_argument("--specs", action="store_true")
    a = ap.parse_args(argv)
    both = not (a.held or a.cal)
    sp = specs(a.held or both, a.cal or both)
    if a.specs:
        print(json.dumps(sp, indent=1))
        return
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    root = pathlib.Path(__file__).resolve().parents[1]
    make = root / "tests" / "eye" / "make_clip.py"
    sys.path.insert(0, str(root))
    from cubbyllm.bridges import eye_client                   # the eye's own Python has cv2 (the main venv has not)
    py = str(eye_client.python())
    for name, s in sp.items():
        clip = {k: v for k, v in s.items() if k != "per_min"}
        subprocess.run([py, str(make), str(out / f"{name}.mp4"), json.dumps(clip)], check=True)
        (out / f"{name}.cuts.json").write_text(json.dumps(s["cuts"]), encoding="utf-8")
        print(f"{name}: {s['per_min']} a minute, drift {s['drift']}, {len(s['cuts'])} cuts", flush=True)


if __name__ == "__main__":
    main()
