"""cubbyllm/ops/grilly_video.py -- order 0129: the eye's frames decoded on the card (grilly2's Vulkan Video decoder,
``grilly.video.HardwareDecoder``), behind ``CB_EYE_DECODE=vulkan``. Off by default: unset, nothing here runs.

- ``Reader(path)``: an H.264 MP4 opened on the card's decode engine; its timeline (``fps``, ``frames``, ``width``,
  ``height``) and the frames the analyzer reads (``rgb``: the 1-based count divisible by ``subsample``, up to
  ``max_frames``, as `cubbyllm.eye.features.read` takes them from OpenCV) as (3, H, W) float32 RGB tensors in [0, 1]
  that never leave the card. Opening raises ``RuntimeError`` with grilly2's reason for a file it does not read (another
  container or codec, a profile past High, 10-bit, interlaced); the caller falls back to OpenCV and says so. The colour
  conversion is OpenCV's (BT.601, limited range, whatever the frame's size: what swscale does by default), so the
  frames are within OpenCV's by a few levels (order 0129's acceptance) and the eye's features keep their meaning.
- ``grid(lib, x, dim)``: CubeMind's grid statistics (`SceneAnalyzer._extract_frame_features` without a face) on a
  (N, 3, H, W) batch on ``lib``: grey by its weights, a ``g x g`` grid (``g = max(2, int(sqrt(dim / 4)))``), each cell's
  mean, spread, maximum and minimum, row by row, zero-padded to ``dim`` (``grid_frames``: on a list of frames).

Wired: WIRED (`cubbyllm.eye.features` behind ``CB_EYE_DECODE=vulkan``). Only ``ops/`` imports grilly.
"""
from __future__ import annotations

import os

import numpy as np

__wiring__ = "WIRED"

KIND = "vulkan"
GREY = (0.299, 0.587, 0.114)                 # R, G, B: CubeMind's np.dot(BGR frame, [0.114, 0.587, 0.299])


def on() -> bool:
    """``CB_EYE_DECODE=vulkan``: the eye decodes on the card (off by default)."""
    return os.environ.get("CB_EYE_DECODE", "") == KIND


def available() -> bool:
    """grilly2 with its hardware decoder in this Python, found by its files (importing a grilly opens the card)."""
    import importlib.util
    try:
        spec = importlib.util.find_spec("grilly")
    except (ImportError, ValueError):
        return False
    for root in (spec.submodule_search_locations or []) if spec else []:
        f = os.path.join(root, "video", "__init__.py")
        if os.path.exists(f) and "class HardwareDecoder" in open(f, encoding="utf-8").read():
            return True
    return False


class Reader:
    """One file on the card's decoder: ``fps``, ``frames``, ``width``, ``height``, and ``rgb(subsample, max_frames)``.
    ``get``/``isOpened`` answer as an OpenCV capture does for `cubbyllm.eye.features.plan`."""

    def __init__(self, path: str) -> None:
        from grilly import video
        self.path, self._video = str(path), video
        d = video.HardwareDecoder(self.path, matrix="bt601", full_range=False)
        self.fps, self.frames = float(d.fps), int(d.frames)
        self.width, self.height = (int(v) for v in d.size)
        del d

    def isOpened(self) -> bool:                                 # noqa: N802 -- OpenCV's name
        return self.frames > 0

    def get(self, prop: int) -> float:
        return {5: self.fps, 3: self.width, 4: self.height, 7: self.frames}.get(prop, 0.0)

    def release(self) -> None:
        pass

    def timeline(self) -> dict:
        return {"fps": self.fps, "frames": self.frames, "width": self.width, "height": self.height}

    def rgb(self, subsample: int, max_frames: int):
        """The read frames, in order: display indices subsample-1, 2*subsample-1, ..., at most ``max_frames``."""
        if max_frames <= 0:
            return
        d = self._video.HardwareDecoder(self.path, matrix="bt601", full_range=False, every=subsample,
                                        first=subsample - 1)
        got = 0
        for rgb, _, _ in d:
            yield rgb
            got += 1
            if got >= max_frames:
                return


def grid(lib, x, dim: int = 104) -> np.ndarray:
    """(N, 3, H, W) RGB in [0, 1] on ``lib`` -> (N, dim) float32 on the host: CubeMind's grid statistics."""
    n, _, h, w = (int(s) for s in x.shape)
    g = max(2, int(np.sqrt(dim / 4)))
    ch, cw = max(1, h // g), max(1, w // g)
    grey = x[:, 0] * GREY[0] + x[:, 1] * GREY[1] + x[:, 2] * GREY[2]           # (N, H, W)
    cells = grey[:, :g * ch, :g * cw].contiguous().reshape(n, g, ch, g, cw).permute(0, 1, 3, 2, 4)
    cells = cells.contiguous().reshape(n, g * g, ch * cw)
    mean = cells.mean(dim=2)
    spread = ((cells - mean.reshape(n, g * g, 1)) ** 2).mean(dim=2).sqrt()
    stats = lib.stack([mean, spread, cells.amax(dim=2), cells.amin(dim=2)], dim=2).reshape(n, g * g * 4)
    out = np.zeros((n, dim), np.float32)
    k = min(dim, g * g * 4)
    out[:, :k] = np.asarray(stats.numpy() if not hasattr(stats, "detach") else stats.detach().cpu().numpy(),
                            np.float32)[:, :k]
    return out


def grid_frames(frames: list, dim: int = 104) -> np.ndarray:
    """`grid` on a list of `Reader.rgb`'s frames (one size), on grilly2."""
    import grilly
    return grid(grilly, grilly.stack(list(frames)), dim)


__all__ = ["GREY", "KIND", "Reader", "available", "grid", "grid_frames", "on"]
