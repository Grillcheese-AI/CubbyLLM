"""qfhrr_facts_0146 -- order 0146's arm B and arm B-D in the trainer's hook: a fact mention's target is its whole fact.

Cowork, 2026-12-25 07:35:
- **The mark:** each fact mention's predicting token (the kinds ``fact_en`` and ``fact_fr``, train split). There the
  state has read the doc's own entity and the property's name, and the value comes next.
- **The fact:** the subject is the doc's entity (item 3's ``subj``), the relation the mention's property (``prop``,
  its index in 0109's order, ``meta.json``'s ``props``), the object the mention's item. Each value is its own fact.
- **The targets** (``cubbyllm/model/heads/qfhrr_codes.py``):
  - arm B: each block's angle of the sum of the three bound phasors, with its nearest bin for the calibration;
  - arm B-D: the three bound bins, 1/3 on each.
- A row whose subject has no pool index, or that is off a fact, is no mark.
- **The count is kept a role:** the object's in the hook's count, the subject's beside it (``SUBJ_KEY``).

Wired: STANDALONE (``validation/qfhrr_train_0146.py`` calls it for the fact arms).
"""
from __future__ import annotations

import pathlib

import numpy as np

__wiring__ = "STANDALONE"
FACT_KINDS = (4, 5)                    # fact_en, fact_fr (qfhrr_codes.KINDS)
NO_PROP = 255


def load(targets, folder) -> None:
    """Item 3's two fact files on ``targets``, and the relations' codes in 0109's order."""
    from cubbyllm.model.heads.qfhrr_codes import relation_bins
    f = pathlib.Path(folder)
    for name in ("prop.u8", "subj.i32"):
        if not (f / f"entities.qfhrr.{name}").exists():
            raise SystemExit(f"arm B: item 3's {name} is missing in {f}; rebuild item 3 with arm B's two files")
    targets.prop = np.memmap(f / "entities.qfhrr.prop.u8", dtype=np.uint8, mode="r")
    targets.subj = np.memmap(f / "entities.qfhrr.subj.i32", dtype=np.int32, mode="r")
    props = targets.meta.get("props")
    if not props:
        raise SystemExit(f"arm B: {f}/meta.json names no properties (props)")
    targets.rel = np.stack([relation_bins(p) for p in props])


def keep_kinds(kinds: list[int]) -> list[int]:
    """A fact arm marks fact mentions only: the asked kinds must all be facts."""
    bad = [k for k in kinds if k not in FACT_KINDS]
    if bad:
        from cubbyllm.model.heads.qfhrr_codes import KINDS
        raise SystemExit(f"a fact arm marks fact kinds only; CB_QFHRR_KINDS asks {[KINDS[k] for k in bad]}")
    return kinds


def rows(targets, sel: np.ndarray) -> np.ndarray:
    """The rows of ``sel`` that are a whole fact: a property, and a subject in the pool."""
    return sel[(np.asarray(targets.prop[sel]) != NO_PROP) & (np.asarray(targets.subj[sel]) >= 0)]


def target(targets, sel: np.ndarray, arm: str):
    """(bins, angle or None, items [n, 2] as subject and object) for the fact rows ``sel``."""
    from cubbyllm.model.heads.qfhrr_codes import L, fact_angle, fact_bins
    subj = np.asarray(targets.subj[sel], dtype=np.int64)
    obj = np.asarray(targets.item[sel], dtype=np.int64)
    s, r, o = (np.asarray(targets.codes[subj]), targets.rel[np.asarray(targets.prop[sel], dtype=np.int64)],
               np.asarray(targets.codes[obj]))
    items = np.stack([subj, obj], axis=-1)
    if arm == "BD":
        return fact_bins(s, r, o).astype(np.int64), None, items
    angle = fact_angle(s, r, o)
    return np.round(angle / (2 * np.pi / L)).astype(np.int64) % L, angle, items


__all__ = ["FACT_KINDS", "keep_kinds", "load", "rows", "target"]
