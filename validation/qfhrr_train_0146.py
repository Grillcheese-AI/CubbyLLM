"""qfhrr_train_0146 -- order 0146's hook in the trainer (``validation/train_base.py``), behind ``CB_QFHRR_HEAD``.

**Off** (unset or 0): the trainer calls only ``on()``, so it is unchanged: no head, no targets, the same batches.

**On** (``P``, ``C``, ``B`` or ``BD``; ``cubbyllm/model/heads/qfhrr_phase.py``):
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
- **Arms B and B-D** (``validation/qfhrr_facts_0146.py``): the marks are the fact mentions, the target the whole fact.
  The count is kept a role: the object's as above, the subject's beside it (key ``qfhrr_seen_subj``).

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
_SUBJ: "np.ndarray | None" = None                  # the same, as a fact's subject (arms B and B-D)
SEEN_KEY, SUBJ_KEY = "qfhrr_seen", "qfhrr_seen_subj"


def fact_arm() -> bool:
    from cubbyllm.model.heads.qfhrr_phase import FACT_ARMS, arm
    return arm() in FACT_ARMS


def on() -> bool:
    from cubbyllm.model.heads.qfhrr_phase import arm
    return bool(arm())


def freeze() -> bool:
    return (os.environ.get("CB_QFHRR_FREEZE") or "0") == "1"


def kinds() -> list[int]:
    """``CB_QFHRR_KINDS``: by default every kind but ``head_en``; a fact arm's, the fact kinds (and only those)."""
    from cubbyllm.model.heads.qfhrr_codes import KINDS
    import qfhrr_facts_0146 as QF
    default = [KINDS[k] for k in QF.FACT_KINDS] if fact_arm() else KINDS[1:]
    names = [k.strip() for k in (os.environ.get("CB_QFHRR_KINDS") or ",".join(default)).split(",") if k.strip()]
    bad = [k for k in names if k not in KINDS]
    if bad:
        raise SystemExit(f"CB_QFHRR_KINDS: {bad} are not kinds; they are {KINDS}")
    got = [KINDS.index(k) for k in names]
    return QF.keep_kinds(got) if fact_arm() else got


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
        from cubbyllm.model.heads.qfhrr_phase import arm
        self.arm = arm()
        if fact_arm():
            import qfhrr_facts_0146 as QF
            QF.load(self, f)

    def marked(self, i: int, seq: int):
        """(columns in the window's inputs, their targets' bins, their pool items) for the window from token ``i``; a
        fact arm's also gives the angle (arm B) and its items are (subject, object) a mark."""
        q = np.asarray([i, min(i + seq, 2**32 - 1)], dtype=self.pos.dtype)   # the memmap's own dtype: a list would
        lo, hi = (int(v) for v in np.searchsorted(self.pos, q))             # copy the 150M positions a call
        sel = np.arange(lo, hi)[self.keep[self.kind[lo:hi]] & (self.split[lo:hi] == 0)]
        cols = lambda rows: np.asarray(self.pos[rows], dtype=np.int64) - i  # noqa: E731
        if fact_arm():
            import qfhrr_facts_0146 as QF
            sel = QF.rows(self, sel)
            bins, angle, items = QF.target(self, sel, self.arm)
            return cols(sel), bins, items, angle
        items = np.asarray(self.item[sel], dtype=np.int64)
        return cols(sel), np.asarray(self.codes[items], dtype=np.int64), items

    def marks(self, i: int, seq: int) -> tuple[np.ndarray, np.ndarray]:
        return self.marked(i, seq)[:2]


def seen_of(ck: dict, key: str = SEEN_KEY) -> "np.ndarray | None":
    """A checkpoint's count an item of the pool (``extra()``'s form), or None when it has none (no head, or older);
    ``key=SUBJ_KEY`` the count as a subject."""
    q = ck.get(key)
    if q is None:
        return None
    count = np.zeros(int(q["n"]), dtype=np.uint32)
    count[np.asarray(q["items"], dtype=np.int64)] = np.asarray(q["count"], dtype=np.uint32)
    return count


def _packed(count: np.ndarray) -> dict:
    nz = np.flatnonzero(count).astype(np.int32)
    return {"n": int(len(count)), "items": nz, "count": count[nz].copy()}


def extra() -> dict:
    """The checkpoint's part of the count: the items counted and their counts (empty with the head off)."""
    out = {} if _COUNT is None else {SEEN_KEY: _packed(_COUNT)}
    return out if _SUBJ is None else out | {SUBJ_KEY: _packed(_SUBJ)}


def restored(ck: dict) -> None:
    """A resume: the counts as its checkpoint left them (zeros from a checkpoint that has none)."""
    for key, mine in ((SEEN_KEY, _COUNT), (SUBJ_KEY, _SUBJ)):
        got = seen_of(ck, key)
        if mine is not None and got is not None:
            if len(got) != len(mine):
                raise SystemExit(f"the checkpoint counts {len(got)} items, the targets' pool has {len(mine)}")
            mine[:] = got


class Marked:
    """A micro-batch's targets with the marks: ``y`` as before, and (row, column, bins) a mark, with arm B's angle.
    Moves like a tensor; ``items`` (the marks' pool items, for the count) stays a CPU array."""

    __slots__ = ("y", "rows", "cols", "bins", "items", "angle")

    def __init__(self, y, rows, cols, bins, items=None, angle=None):
        self.y, self.rows, self.cols, self.bins, self.items, self.angle = y, rows, cols, bins, items, angle

    def _map(self, f):
        return Marked(f(self.y), f(self.rows), f(self.cols), f(self.bins), self.items,
                      None if self.angle is None else f(self.angle))

    def to(self, *a, **k):
        return self._map(lambda t: t.to(*a, **k))

    def pin_memory(self):
        return self._map(lambda t: t.pin_memory())

    @property
    def shape(self):
        return self.y.shape


def mark(targets: Targets, xy, windows: list, seq: int):
    """``(x, Marked)`` from the corpus's ``(x, y)`` and its windows ``[(row, shard, first input)]``."""
    import torch
    rows, cols, bins, items, angles = [], [], [], [], []
    for j, name, i in windows:
        if name == SHARD:
            c, b, it, *ang = targets.marked(i, seq)
            rows.append(np.full(len(c), j, dtype=np.int64))
            cols.append(c)
            bins.append(b)
            items.append(it)
            angles += [a for a in ang if a is not None]
    from cubbyllm.model.heads.qfhrr_codes import K
    cat = (lambda v, shape: torch.from_numpy(np.concatenate(v)) if v else torch.zeros(shape, dtype=torch.long))  # noqa: E731
    x, y = xy
    tail = (K, 3) if getattr(targets, "arm", "") == "BD" else (K,)           # arm B-D: three bound bins a block
    it_shape = (0, 2) if fact_arm() else (0,)
    angle = None
    if getattr(targets, "arm", "") == "B":                                    # arm B's angles, none without a window
        angle = torch.from_numpy(np.concatenate(angles)).reshape(-1, K) if angles else torch.zeros((0, K))
    return x, Marked(y, cat(rows, (0,)), cat(cols, (0,)), cat(bins, (0, *tail)).reshape(-1, *tail),
                     np.concatenate(items) if items else np.zeros(it_shape, dtype=np.int64), angle)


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
    global _COUNT, _SUBJ
    _COUNT = np.zeros(len(targets.codes), dtype=np.uint32)
    _SUBJ = np.zeros(len(targets.codes), dtype=np.uint32) if fact_arm() else None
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
        if marks.items.ndim == 2:                       # a fact arm: (subject, object) a mark
            np.add.at(_SUBJ, marks.items[:, 0], 1)
            np.add.at(_COUNT, marks.items[:, 1], 1)
        else:
            np.add.at(_COUNT, marks.items, 1)
    hm = h[marks.rows, marks.cols].float()
    head = model.qfhrr
    if model.qfhrr_loss is None:
        total, parts = head.loss(head(hm), marks.bins)
    else:
        phasor, _, mag = head(hm)
        total, parts = model.qfhrr_loss(phasor, marks.bins, mag, target_angle=marks.angle)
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
    if _SUBJ is not None:
        out["seen_subjects"] = int(np.count_nonzero(_SUBJ))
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


__all__ = ["Marked", "SEEN_KEY", "SUBJ_KEY", "Targets", "attach", "combine", "extra", "fact_arm", "freeze", "head_loss",
           "init_trunk", "kinds", "mark", "on", "restored", "seen_of", "stats"]
