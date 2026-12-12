"""cubbyllm/ops/grilly_vision.py -- order 0125: ResNet-18 (torchvision's ImageNet weights) as Cubby's eye's encoder,
on the home card through grilly2's torch-style API. The forward pass is written once (`forward`) against a torch-like
namespace, so the same code runs on torch (the 1:1 rule): ``Encoder(backend="grilly")`` or ``"torch"``.

- The weights: ``resnet18-f37072fd.pth`` in the torch hub cache (no download; ``CUBBY_RESNET18`` names another file).
  Each BatchNorm is folded into its conv when they load (`fold`): w * g / sqrt(var + eps), b = beta - mean * g / sqrt(..).
- The network: the stem's 7x7 conv (stride 2) and ReLU; its 3x3 max pool (stride 2, padding 1) composed from nine
  strided slices and an elementwise maximum (grilly2 has no max-pool kernel; it follows a ReLU, so zero padding is the
  same as -inf padding); four stages of two basic blocks (64, 128, 256, 512 channels; a 1x1 conv on the shortcut where
  the shape changes); a global average pool; the 512 numbers scaled to unit length.
- The input (`prepare`): frames as OpenCV gives them (H x W x 3, uint8, BGR), turned RGB, scaled to [0, 1], resized to
  224 x 224 (bilinear, the backend's ``interpolate``), then ImageNet's mean and spread. Frames go in batches. Frames
  decoded on the card (order 0129, ``CB_EYE_DECODE=vulkan``) are already RGB in [0, 1]: `prepare_rgb`, then
  `Encoder.encode_prepared`.

Wired: WIRED (`cubbyllm/bridges/eye_features.py`, behind ``CB_EYE_FEATURES=resnet18``). Only ``ops/`` imports grilly.
"""
from __future__ import annotations

import os

import numpy as np

__wiring__ = "WIRED"

WEIGHTS = "resnet18-f37072fd.pth"
SIZE = 224
DIM = 512
MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)
STAGES = (1, 2, 2, 2)                # the first block's stride in each of the four stages
PREP_BYTES = 64 << 20               # float32 frames uploaded and resized at a time (5 frames of 720p)


def weights_path() -> str:
    named = os.environ.get("CUBBY_RESNET18")
    if named:
        return named
    import torch
    return os.path.join(torch.hub.get_dir(), "checkpoints", WEIGHTS)


def fold(state: dict, eps: float = 1e-5) -> dict[str, np.ndarray]:
    """Every conv with its BatchNorm folded in: {"<conv>.w": (o, i, kh, kw), "<conv>.b": (o,)} as float32."""
    def arr(k):
        v = state[k]
        return np.asarray(v.detach().cpu().numpy() if hasattr(v, "detach") else v, dtype=np.float64)
    pairs = [("conv1", "bn1")]
    for s in range(1, 5):
        for b in range(2):
            p = f"layer{s}.{b}"
            pairs += [(f"{p}.conv1", f"{p}.bn1"), (f"{p}.conv2", f"{p}.bn2")]
            if f"{p}.downsample.0.weight" in state:
                pairs.append((f"{p}.downsample.0", f"{p}.downsample.1"))
    out = {}
    for conv, bn in pairs:
        scale = arr(f"{bn}.weight") / np.sqrt(arr(f"{bn}.running_var") + eps)
        name = conv.replace(".downsample.0", ".down")
        out[f"{name}.w"] = (arr(f"{conv}.weight") * scale[:, None, None, None]).astype(np.float32)
        out[f"{name}.b"] = (arr(f"{bn}.bias") - arr(f"{bn}.running_mean") * scale).astype(np.float32)
    return out


def load(path: str | None = None) -> dict[str, np.ndarray]:
    import torch
    return fold(torch.load(path or weights_path(), map_location="cpu", weights_only=True))


def max_pool(lib, x):
    """3x3, stride 2, padding 1, on a ReLU's output (>= 0, so zeros pad as -inf would)."""
    n, c, h, w = x.shape
    ho, wo = (h - 1) // 2 + 1, (w - 1) // 2 + 1
    x = lib.cat([lib.zeros(n, c, 1, w), x, lib.zeros(n, c, 1, w)], dim=2)
    x = lib.cat([lib.zeros(n, c, h + 2, 1), x, lib.zeros(n, c, h + 2, 1)], dim=3)
    out = None
    for dy in range(3):
        for dx in range(3):
            s = x[:, :, dy:dy + 2 * ho - 1:2, dx:dx + 2 * wo - 1:2]
            out = s if out is None else lib.maximum(out, s)
    return out


def forward(lib, F, W: dict, x):
    """(N, 3, 224, 224), normalized -> (N, 512) of unit length. ``W``: `fold`'s weights as ``lib`` tensors."""
    def conv(name, t, stride=1, padding=0):
        return F.conv2d(t, W[f"{name}.w"], W[f"{name}.b"], stride=stride, padding=padding)
    x = max_pool(lib, F.relu(conv("conv1", x, 2, 3)))
    for s, first in enumerate(STAGES, 1):
        for b in range(2):
            p, stride = f"layer{s}.{b}", (first if b == 0 else 1)
            y = conv(f"{p}.conv2", F.relu(conv(f"{p}.conv1", x, stride, 1)), 1, 1)
            short = conv(f"{p}.down", x, stride) if f"{p}.down.w" in W else x
            x = F.relu(y + short)
    v = x.mean(dim=(2, 3))
    return v / lib.sqrt((v * v).sum(dim=1, keepdim=True))


def prepare(lib, F, frames: list) -> object:
    """OpenCV frames (H x W x 3, uint8, BGR; one size) -> (N, 3, 224, 224) normalized, on ``lib``. The host turns each
    frame RGB and channel-first as float32 in one copy (0..255); the backend resizes, then subtracts 255 x the mean and
    divides by 255 x the spread (the same as /255 first: the resize is linear)."""
    h, w = frames[0].shape[:2]
    a = np.empty((len(frames), 3, h, w), np.float32)
    for k, f in enumerate(frames):
        a[k] = f.transpose(2, 0, 1)[::-1]
    x = F.interpolate(_put(lib, a), size=(SIZE, SIZE), mode="bilinear", align_corners=False)
    mean = _put(lib, (255.0 * np.asarray(MEAN, np.float64)).astype(np.float32).reshape(1, 3, 1, 1))
    std = _put(lib, (255.0 * np.asarray(STD, np.float64)).astype(np.float32).reshape(1, 3, 1, 1))
    return (x - mean) / std


def prepare_rgb(lib, F, frames: list) -> object:
    """Order 0129: frames already on the card ((3, H, W) float32 RGB in [0, 1], one size; `ops.grilly_video`) ->
    (N, 3, 224, 224) normalized, as `prepare` makes them from OpenCV's (the resize is linear, so [0, 1] takes the mean
    and spread as they are)."""
    x = F.interpolate(lib.stack(list(frames)), size=(SIZE, SIZE), mode="bilinear", align_corners=False)
    mean = _put(lib, np.asarray(MEAN, np.float32).reshape(1, 3, 1, 1))
    std = _put(lib, np.asarray(STD, np.float32).reshape(1, 3, 1, 1))
    return (x - mean) / std


def _put(lib, a: np.ndarray):
    return lib.from_numpy(np.ascontiguousarray(a, dtype=np.float32))


def _host(t) -> np.ndarray:
    return np.asarray(t.detach().cpu().numpy() if hasattr(t, "detach") else t.numpy(), dtype=np.float32)


class Encoder:
    """``encode(frames) -> (N, 512)`` float32 rows of unit length. ``backend``: "grilly" (grilly2 on the card), "torch"
    (CPU), or "auto" (grilly2 when it has conv2d here, else torch)."""

    def __init__(self, backend: str = "auto", batch: int = 32, weights: dict | None = None) -> None:
        if backend == "auto":
            backend = "grilly" if available() else "torch"
        self.backend, self.batch = backend, max(1, int(batch))
        if backend == "grilly":
            import grilly
            import grilly.nn.functional as F
        else:
            import torch as grilly                        # noqa: N813 -- the same namespace, torch's
            import torch.nn.functional as F
        self.lib, self.F = grilly, F
        self.W = {k: _put(self.lib, v) for k, v in (weights or load()).items()}

    def encode(self, frames: list) -> np.ndarray:
        """Frames (one size) -> (N, 512). A batch of ``batch`` frames goes through the network at once; its frames are
        uploaded and resized ``PREP_BYTES`` of float32 at a time, so a 720p batch never sits whole on the card."""
        out = []
        with self._no_grad():
            for i in range(0, len(frames), self.batch):
                chunk = frames[i:i + self.batch]
                h, w = chunk[0].shape[:2]
                step = max(1, PREP_BYTES // (h * w * 12))
                xs = [prepare(self.lib, self.F, chunk[j:j + step]) for j in range(0, len(chunk), step)]
                x = xs[0] if len(xs) == 1 else self.lib.cat(xs, dim=0)
                out.append(_host(forward(self.lib, self.F, self.W, x)))
        return np.concatenate(out) if out else np.zeros((0, DIM), np.float32)

    def encode_prepared(self, xs: list) -> np.ndarray:
        """Pieces from `prepare_rgb` (together at most ``batch`` frames) -> (N, 512)."""
        with self._no_grad():
            x = xs[0] if len(xs) == 1 else self.lib.cat(xs, dim=0)
            return _host(forward(self.lib, self.F, self.W, x))

    def _no_grad(self):
        ng = getattr(self.lib, "no_grad", None)
        if ng is not None:
            return ng()
        import contextlib
        return contextlib.nullcontext()


def available() -> bool:
    """grilly2 (its torch-style conv2d and interpolate) in this Python, found by its files: importing a grilly opens
    the card, and grilly v1 must not be opened to learn that it is not grilly2."""
    import importlib.util
    try:
        spec = importlib.util.find_spec("grilly")
    except (ImportError, ValueError):
        return False
    for root in (spec.submodule_search_locations or []) if spec else []:
        f = os.path.join(root, "nn", "functional.py")
        if os.path.exists(os.path.join(root, "torch_alias.py")) and os.path.exists(f):
            src = open(f, encoding="utf-8").read()
            return "def conv2d(" in src and "def interpolate(" in src
    return False


__all__ = ["DIM", "Encoder", "available", "fold", "forward", "load", "max_pool", "prepare", "prepare_rgb",
           "weights_path"]
