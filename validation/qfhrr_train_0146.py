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
- **The run's count of each item** (the line's "seen", Cowork 2026-12-25): how many times a trained micro-batch's
  marks target it. It is kept on the main thread, so a micro-batch the prefetch built but no step trained isn't counted.
  It rides in every checkpoint (``extra()``, key ``qfhrr_seen``: the items counted and their counts) and a resume
  takes it back (``restored()``), so it is exact across a resume. The read takes it from the checkpoint (``seen_of``).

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
_COUNT: "np.ndarray | None" = None                 # the run's count an item of the pool, with the head on
SEEN_KEY = "qfhrr_seen"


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

    def marked(self, i: int, seq: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(columns in the window's inputs, their targets' bins, their pool items) for the window from token ``i``."""
        q = np.asarray([i, min(i + seq, 2**32 - 1)], dtype=self.pos.dtype)   # the memmap's own dtype: a list would
        lo, hi = (int(v) for v in np.searchsorted(self.pos, q))             # copy the 150M positions a call
        sel = np.arange(lo, hi)[self.keep[self.kind[lo:hi]] & (self.split[lo:hi] == 0)]
        items = np.asarray(self.item[sel], dtype=np.int64)
        return np.asarray(self.pos[sel], dtype=np.int64) - i, np.asarray(self.codes[items], dtype=np.int64), items

    def marks(self, i: int, seq: int) -> tuple[np.ndarray, np.ndarray]:
        return self.marked(i, seq)[:2]


def seen_of(ck: dict) -> "np.ndarray | None":
    """A checkpoint's count an item of the pool (``extra()``'s form), or None when it has none (no head, or older)."""
    q = ck.get(SEEN_KEY)
    if q is None:
        return None
    count = np.zeros(int(q["n"]), dtype=np.uint32)
    count[np.asarray(q["items"], dtype=np.int64)] = np.asarray(q["count"], dtype=np.uint32)
    return count


def extra() -> dict:
    """The checkpoint's part of the count: the items counted and their counts (empty with the head off)."""
    if _COUNT is None:
        return {}
    nz = np.flatnonzero(_COUNT).astype(np.int32)
    return {SEEN_KEY: {"n": int(len(_COUNT)), "items": nz, "count": _COUNT[nz].copy()}}


def restored(ck: dict) -> None:
    """A resume: the count as its checkpoint left it (zeros from a checkpoint that has none)."""
    got = seen_of(ck)
    if _COUNT is not None and got is not None:
        if len(got) != len(_COUNT):
            raise SystemExit(f"the checkpoint counts {len(got)} items, the targets' pool has {len(_COUNT)}")
        _COUNT[:] = got


class Marked:
    """A micro-batch's targets with the marks: ``y`` as before, and (row, column, bins) a mark. Moves like a tensor;
    ``items`` (the marks' pool items, for the count) stays a CPU array."""

    __slots__ = ("y", "rows", "cols", "bins", "items")

    def __init__(self, y, rows, cols, bins, items=None):
        self.y, self.rows, self.cols, self.bins, self.items = y, rows, cols, bins, items

    def to(self, *a, **k):
        return Marked(self.y.to(*a, **k), self.rows.to(*a, **k), self.cols.to(*a, **k), self.bins.to(*a, **k),
                      self.items)

    def pin_memory(self):
        return Marked(self.y.pin_memory(), self.rows.pin_memory(), self.cols.pin_memory(), self.bins.pin_memory(),
                      self.items)

    @property
    def shape(self):
        return self.y.shape


def mark(targets: Targets, xy, windows: list, seq: int):
    """``(x, Marked)`` from the corpus's ``(x, y)`` and its windows ``[(row, shard, first input)]``."""
    import torch
    rows, cols, bins, items = [], [], [], []
    for j, name, i in windows:
        if name == SHARD:
            c, b, it = targets.marked(i, seq)
            rows.append(np.full(len(c), j, dtype=np.int64))
            cols.append(c)
            bins.append(b)
            items.append(it)
    from cubbyllm.model.heads.qfhrr_codes import K
    cat = (lambda v, shape: torch.from_numpy(np.concatenate(v)) if v else torch.zeros(shape, dtype=torch.long))  # noqa: E731
    x, y = xy
    return x, Marked(y, cat(rows, (0,)), cat(cols, (0,)), cat(bins, (0, K)).reshape(-1, K),
                     np.concatenate(items) if items else np.zeros(0, dtype=np.int64))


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
    global _COUNT
    _COUNT = np.zeros(len(targets.codes), dtype=np.uint32)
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
    if _COUNT is not None and marks.items is not None:  # a trained micro-batch: the main thread, not the prefetch's
        np.add.at(_COUNT, marks.items, 1)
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
    if _COUNT is not None:
        out["seen_items"] = int(np.count_nonzero(_COUNT))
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


__all__ = ["Marked", "SEEN_KEY", "Targets", "attach", "combine", "extra", "freeze", "head_loss", "init_trunk", "kinds",
           "mark", "on", "restored", "seen_of", "stats"]
