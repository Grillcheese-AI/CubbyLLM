"""Order 0129's speed gate: one watch through the eye bridge (`cubbyllm.bridges.eye_client.run`), timed end to end,
with the frames decoded on the card (``decode="vulkan"``) or by OpenCV (``--arm opencv``, 0096/0125's path), the
ResNet on or off. 0096's budget: a 5-minute 720p clip within 60 s.

    python3 validation/eye_gate_0129.py <clip> --arm vulkan --features resnet18 [--frames] [--cap-frames N] --out x.json

Writes the wall time, the pre-pass's costs (``encoder``), the decoder that read the file, the frames read and the
scenes. ``--keep <json>``: also the bridge result itself (with ``--frames``, 0110's input). No taste is read or kept.
Run with grilly2's ``vdecode`` on PYTHONPATH and the card held (``cubbyllm.card_lock``). Wired: STANDALONE.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cubbyllm.bridges import eye_client  # noqa: E402
from cubbyllm.eye import record as R  # noqa: E402

__wiring__ = "STANDALONE"


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("clip")
    ap.add_argument("--arm", choices=("vulkan", "opencv"), default="vulkan")
    ap.add_argument("--features", choices=("resnet18", "grid"), default="resnet18")
    ap.add_argument("--frames", action="store_true")
    ap.add_argument("--cap-frames", type=int, default=6000)
    ap.add_argument("--timeout", type=float, default=7200.0)
    ap.add_argument("--keep")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    features = "resnet18/grilly" if a.features == "resnet18" else None
    t0 = time.perf_counter()
    got = eye_client.run(a.clip, cap_frames=a.cap_frames, frames=a.frames, features=features, timeout=a.timeout,
                         decode="vulkan" if a.arm == "vulkan" else None)
    wall = time.perf_counter() - t0
    scenes = R.scenes(got.get("segments") or []) if got.get("ok") else []
    out = {"order": "0129", "date": time.strftime("%Y-%m-%d"), "clip": Path(a.clip).name, "arm": a.arm,
           "features": a.features, "ok": got.get("ok"), "error": got.get("error"), "wall_s": round(wall, 2),
           "within_60s": wall <= 60.0, "decoder": got.get("decoder"), "encoder": got.get("encoder"),
           "duration_s": got.get("duration_s"), "frames_read": got.get("frames_read"), "subsample": got.get("subsample"),
           "scenes": len(scenes), "scene_starts": [s["start_s"] for s in scenes],
           "note": "the other sessions ran nothing on the card meanwhile (card_lock)"}
    print(json.dumps({k: v for k, v in out.items() if k != "scene_starts"}, indent=1))
    if a.keep and got.get("ok"):
        Path(a.keep).write_text(json.dumps(got, sort_keys=True), encoding="utf-8")
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    main()
