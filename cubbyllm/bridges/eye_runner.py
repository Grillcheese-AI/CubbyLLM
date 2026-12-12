"""eye_runner -- run in CubeMind's own Python, never imported by CubbyLLM (order 0096): CubeMind's scene analyzer
(`cubemind.perception.scene.SceneAnalyzer`, as its `scripts/video_critique.py` builds it) on one local video file, its
result written as JSON to the path given. `eye_client` starts it in a process of its own with a time limit.

What it changes around the analyzer, none of it inside CubeMind:
- the same file and settings give the same result: the analyzer draws unseeded noise into its spiking encoder's input
  each frame (`np.random.default_rng()` in `SceneAnalyzer.analyze_video`, CubeMind commit 1bd3d06's
  `cubemind/perception/scene.py`, line 238); here an unseeded `default_rng()` gets the seed `--seed` and a counter;
- no GPU: grilly is kept from loading, so the analyzer's optional GPU paths fall back to numpy (the home card is shared);
- no face: the analyzer's face module is archived in CubeMind (its optional import finds nothing) and `face` is set to
  None here as well;
- its progress prints go to stderr; stdout stays empty.

The taste: `--taste <prefix>` loads CubeMind's taste files (`<prefix>_taste.npz` ...) when they exist, and `--save`
writes them back after the watch (`SceneAnalyzer.save`). Without `--save` a watch leaves the taste as it found it.

`--frames` (order 0110, the SNN timeline): the result also carries `frames`, one entry a read frame: its time (`t`,
the frame's index times the frame step over the rate, as CubeMind times its segments), its `change` (the mean absolute
difference of its features from the last frame's, the analyzer's own `frame_delta`, 0 on the first), the analyzer's
spiking encoder's `spike_rate` on it, and the `valence` and `arousal` its neurochemistry held after it (the analyzer's
per-frame snapshot). All of it is computed by the analyzer as it runs; here it is only read, by wrapping its feature
extractor and its encoder's step and reading the snapshot list it keeps. Without `--frames` the result is unchanged.

`--features <.npy>` (order 0125, `cubbyllm.eye.features`): each read frame's features come from the file, in the order
the analyzer reads its frames, in place of its extractor (the grid statistics), and its ``feature_dim`` is the file's
width (512 for ResNet-18). A count that differs from the frames read is an error, never a record. Without it the
analyzer is built and run as before.

`--timeline <json>` (order 0129, with `--features`; the frames decoded on the card by `cubbyllm.eye.features`): the
file's ``fps``, ``frames``, ``width`` and ``height`` come from it, and the analyzer's OpenCV is swapped for a capture
that steps through that many frames without decoding any (`_no_file`): the analyzer only hands each frame to its
extractor, which the features replace, so it opens no file. Without it nothing changes.

Wired: STANDALONE -- a subprocess script for `cubbyllm.bridges.eye_client` (`auto_subsample` is also read by
`cubbyllm.eye.features`, so both pick the same frames).
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys

__wiring__ = "STANDALONE"


def _seed_numpy(seed: int) -> None:
    import numpy as np
    orig, count = np.random.default_rng, [0]

    def default_rng(s=None):
        if s is None:
            count[0] += 1
            s = np.random.SeedSequence([seed, count[0]])
        return orig(s)
    np.random.default_rng = default_rng


def auto_subsample(height: int, fps: float) -> int:
    """A frame read every N, by size: CubeMind's per-frame grey conversion costs ~21 ms at 720p on the home machine
    (order 0096's bench), so taller frames are read further apart. At 30 fps: every 3rd up to 480 lines (0.1 s apart),
    5th up to 720 (0.17 s), 8th up to 1080 (0.27 s), 12th above; twice as far apart at 60 fps."""
    base = 3 if height <= 480 else 5 if height <= 720 else 8 if height <= 1080 else 12
    return base * max(1, round((fps or 30.0) / 30.0))


def _fingerprint(segments, d_vsa: int) -> str:
    """The watch's scenes bundled into one binary vector (a bit set where most scenes set it), for the nearest watch."""
    import numpy as np
    if not segments:
        return ""
    bits = np.stack([np.unpackbits(np.asarray(s.scene_vector, dtype=np.uint32).view(np.uint8)) for s in segments])
    major = (bits.sum(0) * 2 > len(segments)).astype(np.uint8)
    return np.packbits(major).tobytes().hex()[: d_vsa // 4]


def _tap(an) -> tuple[list, list]:
    """Wrap the analyzer's feature extractor and its encoder's step so each frame's features and spike rate are kept;
    what they return is passed on unchanged."""
    import numpy as np
    feats, rates = [], []
    extract, step = an._extract_frame_features, an.snn.step

    def extract_kept(frame):
        out = extract(frame)
        feats.append(np.array(out[0], dtype=np.float32, copy=True))
        return out

    def step_kept(x):
        s = step(x)
        rates.append(float(np.mean(s)))
        return s
    an._extract_frame_features, an.snn.step = extract_kept, step_kept
    return feats, rates


def _fed(an, feats) -> list:
    """The analyzer's extractor replaced by `feats`' rows, one a read frame; -> [rows handed out]."""
    import numpy as np
    k = [0]

    def extract(frame):
        if k[0] >= len(feats):
            raise RuntimeError(f"features for {len(feats)} frames, more read")
        k[0] += 1
        return np.asarray(feats[k[0] - 1], dtype=np.float32), None
    an._extract_frame_features = extract
    return k


class _Timeline:
    """The analyzer's OpenCV with a file's timeline and no pixels: ``frames`` frames at ``fps``, each retrieved as None."""
    CAP_PROP_FPS, CAP_PROP_FRAME_COUNT = 5, 7

    def __init__(self, t: dict) -> None:
        self.t = t

    def VideoCapture(self, _path):                       # noqa: N802 -- OpenCV's name
        t, i = self.t, [0]

        class Cap:
            def isOpened(self):                          # noqa: N802
                return True

            def get(self, prop):
                return {5: float(t["fps"]), 7: int(t["frames"])}.get(prop, 0)

            def grab(self):
                i[0] += 1
                return i[0] <= int(t["frames"])

            def retrieve(self):
                return True, None

            def release(self):
                pass
        return Cap()


def _no_file(t: dict) -> None:
    """CubeMind's scene module reads its frames through ``_CV2``: here, a timeline that decodes nothing."""
    from cubemind.perception import scene
    scene._CV2 = _Timeline(t)


def frames(feats: list, rates: list, chem: list, subsample: int, rate: float) -> list[dict]:
    """One entry a read frame: t, change (the analyzer's frame_delta), spike_rate, valence, arousal."""
    import numpy as np
    out = []
    for k, f in enumerate(feats):
        change = float(np.mean(np.abs(f - feats[k - 1]))) if k else 0.0
        nc = chem[k] if k < len(chem) else {}
        out.append({"t": round(k * subsample / rate, 4), "change": round(change, 6),
                    "spike_rate": round(rates[k], 6) if k < len(rates) else 0.0,
                    "valence": round(float(nc.get("valence", 0.0)), 6), "arousal": round(float(nc.get("arousal", 0.0)), 6)})
    return out


def watch(path: str, subsample: int, max_frames: int, seed: int, taste: str | None, save: bool,
          cap_frames: int = 6000, keep_frames: bool = False, features: str | None = None,
          timeline: dict | None = None) -> dict:
    sys.modules["grilly"] = None                         # no GPU: CubeMind's optional grilly import fails, numpy runs
    _seed_numpy(seed)
    from cubemind.perception.scene import SceneAnalyzer
    if timeline is not None:                             # order 0129: decoded on the card; the file is not opened here
        if not features:
            return {"ok": False, "error": "a timeline without features"}
        fps, width, height = float(timeline["fps"]), int(timeline["width"]), int(timeline["height"])
        total = int(timeline["frames"])
        _no_file(timeline)
    else:
        import cv2
        cap = cv2.VideoCapture(path)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0) if cap.isOpened() else 0.0
        width, height = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))) if fps else (0, 0)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0) if fps else 0
        cap.release()
    if not fps:
        return {"ok": False, "error": "could not decode"}
    if subsample <= 0:                                   # by the frame's height: the analyzer's grey conversion is the cost
        subsample = auto_subsample(height, fps)
    if max_frames <= 0:                                  # the whole file, up to `cap_frames` (a frame read every `subsample`)
        max_frames = max(1, min(cap_frames, -(-total // subsample)))
    import numpy as np
    feats = np.load(features) if features else None
    an = SceneAnalyzer(feature_dim=104 if feats is None else int(feats.shape[1]), snn_neurons=256, d_vsa=2048, seed=seed)
    an.face = None
    if taste and os.path.exists(f"{taste}_taste.npz"):
        an.load(taste)
    prior = int(an.taste.total_scenes)
    fed = _fed(an, feats) if feats is not None else None
    tapped = _tap(an) if keep_frames else None
    with contextlib.redirect_stdout(sys.stderr):
        res = an.analyze_video(path, subsample=subsample, max_frames=max_frames)
    if fed is not None and fed[0] != len(feats):
        return {"ok": False, "error": f"features for {len(feats)} frames, {fed[0]} read"}
    segs = res.get("segments") or []
    if not segs:
        return {"ok": False, "error": "no frames"}
    if save and taste:
        an.save(taste)
    rate = fps or 30.0
    extra = {"frames": frames(*tapped, getattr(an, "_frame_neurochemistry", []), subsample, rate)} if tapped else {}
    return {**extra,
        "ok": True, "fps": round(fps, 3), "width": width, "height": height,
        "duration_s": round(float(res["duration_s"]), 3), "frames_read": int(res["frames_processed"]),
        "subsample": subsample, "max_frames": max_frames, "seed": seed,
        "covered_s": round(min(float(res["duration_s"]), int(res["frames_processed"]) * subsample / rate), 3),
        "segments": [{"start_s": round(s.start_frame / rate, 3), "end_s": round(s.end_frame / rate, 3),
                      "reason": s.change_reason, "change": round(float(s.change_magnitude), 4),
                      "valence": round(float(s.valence), 4), "arousal": round(float(s.arousal), 4),
                      "emotion": s.dominant_emotion, "taste": round(float(s.taste_score), 4)} for s in segs],
        "taste_score": round(float(res["taste_score"]), 4),
        "neurochemistry": {k: round(float(v), 4) for k, v in sorted(res["neurochemistry"].items())
                           if isinstance(v, (int, float))},
        "taste_scenes_before": prior, "fingerprint": _fingerprint(segs, 2048),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video")
    ap.add_argument("out")
    ap.add_argument("--subsample", type=int, default=0, help="0: by the frame's height (auto_subsample)")
    ap.add_argument("--max-frames", type=int, default=0, help="0: the whole file, up to --cap-frames")
    ap.add_argument("--cap-frames", type=int, default=6000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--taste", default=None)
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--frames", action="store_true", help="also return each read frame's signal (order 0110)")
    ap.add_argument("--features", default=None, help="a .npy of each read frame's features (order 0125)")
    ap.add_argument("--timeline", default=None, help="the file's fps, frames, width, height as JSON (order 0129)")
    a = ap.parse_args(argv)
    try:
        out = watch(a.video, a.subsample, a.max_frames, a.seed, a.taste, a.save, a.cap_frames, a.frames, a.features,
                    json.loads(a.timeline) if a.timeline else None)
    except Exception as e:                               # the client says "could not watch", never a made-up record
        out = {"ok": False, "error": f"{type(e).__name__}: {e}"[:300]}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, sort_keys=True)
    return 0 if out.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
