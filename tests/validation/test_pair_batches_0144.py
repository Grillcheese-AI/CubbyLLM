"""Order 0144 (Cowork, 2026-12-24 15:43): the pair in the small rented session draws the same batches and the same
held-out for both arms, from one seed. The trainer needs no change for it, on one condition the run kit keeps.

Pinned: a training batch is a function of (``CB_SEED``, step, micro, phase) alone -- two corpora with one seed give
the same windows, building a model (tied or separate tables) between the draws moves nothing, and another seed draws
other windows; the held-out windows are fixed (no seed at all). The phase follows ``decay_start``, which with
``CB_STEPS`` set is ``CB_STEPS * (1 - CB_DECAY_FRAC)`` for any model; left at 0 the trainer sizes the run from each
arm's measured speed, so two arms of different speeds would change phase at different steps. **The run kit sets
CB_STEPS, CB_SEED, CB_MICRO, CB_TOKENS_PER_STEP, CB_S and the corpus the same for both arms.**
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VALIDATION = os.path.join(ROOT, "validation")
if VALIDATION not in sys.path:
    sys.path.insert(0, VALIDATION)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_base_hw_0108 as H  # noqa: E402

V2 = {"kv_heads": 1, "anchor_every": 1, "anchor_window": 8, "tie_embed": True}


def _ids(xy):
    x, y = xy
    x = x.ids if hasattr(x, "ids") else x
    return np.concatenate([x.numpy(), y.numpy()], axis=1)


def test_both_arms_draw_the_same_batches_and_held_out_from_one_seed(tmp_path):
    tb = H._tb()
    cache = H._corpus(tmp_path)
    a = tb.Corpus(str(cache), 16, 200, 0)
    b = tb.Corpus(str(cache), 16, 200, 0)
    draws = [(step, micro, phase) for step in (1, 2, 50) for micro in (0, 1) for phase in ("stable", "decay")]
    first = [_ids(a.batch(s, m, 4, p)) for s, m, p in draws]
    torch.manual_seed(123)
    tb.build_model(dict(H.TINY_META, **V2), torch.device("cpu"), 0)       # arm 1: tied
    tb.build_model(dict(H.TINY_META), torch.device("cpu"), 0)             # arm 2: separate tables
    second = [_ids(b.batch(s, m, 4, p)) for s, m, p in draws]
    assert all(np.array_equal(x, y) for x, y in zip(first, second))
    for name in a.names:
        assert np.array_equal(_ids(a.val_batch(name, 3)), _ids(b.val_batch(name, 3)))
    other = tb.Corpus(str(cache), 16, 200, 1)
    assert not np.array_equal(_ids(other.batch(1, 0, 4, "stable")), first[0])


def _phases(tmp, cache, name, **extra):
    out = H._run(tmp, cache, CB_NAME=name, CB_HIGHWAY="off", **extra)
    assert out.returncode == 0, out.stderr[-2000:]
    rows = [json.loads(l) for l in open(tmp / "drive" / f"{name}_metrics.jsonl", encoding="utf-8")]
    assert not any(r.get("event") == "sized" for r in rows)               # fixed steps: never resized by speed
    return [(r["step"], r["phase"]) for r in rows if "phase" in r]


def test_with_fixed_steps_both_arms_change_phase_at_the_same_step(tmp_path):
    """Two real runs of the trainer, a tied arm and a separate-tables arm, CB_STEPS=10: the same phase at every step
    (the batches are drawn by phase, so the same phases mean the same batches)."""
    cache = H._corpus(tmp_path)
    tied = _phases(tmp_path, cache, "arm_tied", CB_KV_HEADS="1", CB_ANCHOR_EVERY="1", CB_ANCHOR_WINDOW="8",
                   CB_TIE_EMBED="1", CB_FFN_MULT="3")
    sep = _phases(tmp_path, cache, "arm_separate")
    assert tied == sep and len(tied) == 10
    assert [p for _s, p in tied].count("decay") == 10 - int(10 * (1 - 0.2))
