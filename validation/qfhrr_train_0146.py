"""qfhrr_train_0146 -- order 0146's hook in the trainer (``validation/train_base.py``), behind ``CB_QFHRR_HEAD``.

**Off** (unset or 0): the trainer calls only ``on()``, so it is unchanged: no head, no targets, the same batches.

**On** (``P`` or ``C``; ``cubbyllm/model/heads/qfhrr_phase.py``):
- **The head** is attached as ``model.qfhrr``. ``CubbyModel.parameters`` lists it last, so the optimizer, the clip and
  the checkpoint take it. The meta gains ``qfhrr`` (the arm, its weights, the targets' build), so a resume checks it.
- **The targets** (``CB_QFHRR_TARGETS``, item 3's output folder) mark each window drawn from the ``entities`` shard:
  every mention whose predicting token is among the window's inputs, of the train split, of a kind in
  ``CB_QFHRR_KINDS``.
  - The default is every kind but ``head_en``: at a doc's first token the state has read nothing of the entity, so
    its target can't be predicted.
- **The loss** is token CE plus λ times the head's loss on the marked positions' hidden states. This is on the fused
  path (``CB_FUSED_CE=1``), where the trainer holds the hidden state. A micro-batch with no mark adds 0. The loss
  isn't compiled: the marks' count changes from batch to batch.
- **Arm F** (``CB_QFHRR_FREEZE=1``): the trunk is frozen and only the head trains, so the loss is the head's alone.
  With ``CB_INIT_FROM``, the control's checkpoint loads into the trunk and the head keeps its init.
- **Logged:** the head's loss parts, averaged over each log window (``stats()``).

Wired: STANDALONE (``validation/train_base.py`` imports it).
"""
from __future__ import annotations

import json
import os
import pathlib

import numpy as np

__wiring__ = "STANDALONE"
SHARD = "entities"
_STATS: dict = {}


def on() -> bool:
    from cubbyllm.model.heads.qfhrr_phase import arm
    return bool(arm())


def freeze() -> bool:
    return (os.environ.get("CB_QFHRR_FREEZE") or "0") == "1"


def kinds() -> list[int]:
    from cubbyllm.model.heads.qfhrr_codes import KINDS
    names = [k.strip() for k in (os.environ.get("CB_QFHRR_KINDS") or ",".join(KINDS[1:])).split(",") if k.strip()]
    bad = [k for k in names if k not in KINDS]
    if bad:
        raise SystemExit(f"CB_QFHRR_KINDS: {bad} are not kinds; they are {KINDS}")
    return [KINDS.index(k) for k in names]


class Targets:
    """Item 3's files, memmapped: one row a mention by position, and the pool's codes."""

    def __init__(self, folder):
        from cubbyllm.model.heads.qfhrr_codes import K
        f = pathlib.Path(folder)
        self.pos = np.memmap(f / "entities.qfhrr.pos.u32", dtype=np.uint32, mode="r")
        self.item = np.memmap(f / "entities.qfhrr.item.i32", dtype=np.int32, mode="r")
        self.kind = np.memmap(f / "entities.qfhrr.kind.u8", dtype=np.uint8, mode="r")
        self.split = np.memmap(f / "entities.qfhrr.split.u8", dtype=np.uint8, mode="r")
        self.codes = np.memmap(f / "pool.codes.u8", dtype=np.uint8, mode="r").reshape(-1, K)
        self.meta = json.load(open(f / "meta.json", encoding="utf-8"))
        self.keep = np.zeros(256, dtype=bool)
        self.keep[kinds()] = True

    def marks(self, i: int, seq: int) -> tuple[np.ndarray, np.ndarray]:
        """(columns in the window's inputs, their targets' bins) for the window whose first input is token ``i``."""
        q = np.asarray([i, min(i + seq, 2**32 - 1)], dtype=self.pos.dtype)   # the memmap's own dtype: a list would
        lo, hi = (int(v) for v in np.searchsorted(self.pos, q))             # copy the 150M positions a call
        sel = np.arange(lo, hi)[self.keep[self.kind[lo:hi]] & (self.split[lo:hi] == 0)]
        return np.asarray(self.pos[sel], dtype=np.int64) - i, np.asarray(self.codes[self.item[sel]], dtype=np.int64)


class Marked:
    """A micro-batch's targets with the marks: ``y`` as before, and (row, column, bins) a mark. Moves like a tensor."""

    __slots__ = ("y", "rows", "cols", "bins")

    def __init__(self, y, rows, cols, bins):
        self.y, self.rows, self.cols, self.bins = y, rows, cols, bins

    def to(self, *a, **k):
        return Marked(self.y.to(*a, **k), self.rows.to(*a, **k), self.cols.to(*a, **k), self.bins.to(*a, **k))

    def pin_memory(self):
        return Marked(self.y.pin_memory(), self.rows.pin_memory(), self.cols.pin_memory(), self.bins.pin_memory())

    @property
    def shape(self):
        return self.y.shape


def mark(targets: Targets, xy, windows: list, seq: int):
    """``(x, Marked)`` from the corpus's ``(x, y)`` and its windows ``[(row, shard, first input)]``."""
    import torch
    rows, cols, bins = [], [], []
    for j, name, i in windows:
        if name == SHARD:
            c, b = targets.marks(i, seq)
            rows.append(np.full(len(c), j, dtype=np.int64))
            cols.append(c)
            bins.append(b)
    from cubbyllm.model.heads.qfhrr_codes import K
    cat = (lambda v, shape: torch.from_numpy(np.concatenate(v)) if v else torch.zeros(shape, dtype=torch.long))  # noqa: E731
    x, y = xy
    return x, Marked(y, cat(rows, (0,)), cat(cols, (0,)), cat(bins, (0, K)).reshape(-1, K))


def attach(model, meta: dict, dev, folder: str | None = None) -> Targets:
    """The head on ``model`` (``model.qfhrr``), the meta's ``qfhrr``; arm F's freeze. Returns the targets."""
    from cubbyllm.model.heads.qfhrr_phase import arm, head_from_env
    folder = folder or os.environ.get("CB_QFHRR_TARGETS")
    if not folder:
        raise SystemExit("CB_QFHRR_HEAD is on: CB_QFHRR_TARGETS names item 3's output folder")
    targets = Targets(folder)
    head, lam, loss = head_from_env(int(meta["D"]))
    model.qfhrr, model.qfhrr_lambda, model.qfhrr_loss = head.to(dev), lam, loss
    meta["qfhrr"] = {"arm": arm(), "lambda": lam, "kinds": kinds(), "freeze": freeze(),
                     "unif": getattr(loss, "uniformity_weight", None), "conf": getattr(loss, "conf_weight", None),
                     "targets": {k: targets.meta.get(k) for k in ("date", "pool", "kept", "target")}}
    if freeze():
        model.full_params = list(model.parameters())
        own = {id(p) for p in head.parameters()}
        for p in model.full_params:
            p.requires_grad_(id(p) in own)
    return targets


def head_loss(model, h, marks: Marked):
    """The head's loss on the marked states (a 0 with no mark), its parts added to the log window's sums."""
    if marks.rows.numel() == 0:                 # 0 with the head's graph, so arm F's backward always has one
        return 0.0 * sum(p.sum() for p in model.qfhrr.parameters())
    hm = h[marks.rows, marks.cols].float()
    head = model.qfhrr
    if model.qfhrr_loss is None:
        total, parts = head.loss(head(hm), marks.bins)
    else:
        phasor, _, mag = head(hm)
        total, parts = model.qfhrr_loss(phasor, marks.bins, mag)
    n = int(marks.rows.numel())
    for k, v in parts.items():
        _STATS[k] = _STATS.get(k, 0.0) + float(v) * n
    _STATS["_n"] = _STATS.get("_n", 0) + n
    return total


def combine(model, ce, h, marks: Marked):
    """The micro-batch's loss: the head's alone on arm F, else CE + λ x the head's."""
    q = head_loss(model, h, marks)
    return q if freeze() else ce + model.qfhrr_lambda * q


def stats() -> dict:
    """The log window's means (and its mark count), then a fresh window."""
    n = _STATS.pop("_n", 0)
    out = {k: v / max(n, 1) for k, v in _STATS.items()} | {"marks": n}
    _STATS.clear()
    return out


def init_trunk(path: str, ck: dict, model, meta: dict) -> dict:
    """``CB_INIT_FROM`` a checkpoint without the head: its trunk loads, the head keeps its init (arm F's start)."""
    import torch
    if ck["meta"] != {k: v for k, v in meta.items() if k != "qfhrr"}:
        raise SystemExit(f"checkpoint {path}: its model is not this one without the head")
    own = {id(p) for p in model.qfhrr.parameters()}
    trunk = [p for p in (getattr(model, "full_params", None) or list(model.parameters())) if id(p) not in own]
    if len(ck["params"]) != len(trunk) or any(p.shape != s.shape for p, s in zip(trunk, ck["params"])):
        raise SystemExit(f"checkpoint {path}: its trunk is not this model's ({len(ck['params'])} vs {len(trunk)})")
    with torch.no_grad():
        for p, s in zip(trunk, ck["params"]):
            p.copy_(s.to(p.device))
        for p, s in zip(model.context_source.parameters(), ck["router"]):
            p.copy_(s.to(p.device))
    ck["head_added"] = True
    return ck


__all__ = ["Marked", "Targets", "attach", "combine", "freeze", "head_loss", "init_trunk", "kinds", "mark", "on",
           "stats"]
