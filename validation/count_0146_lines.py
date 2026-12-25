"""Order 0146, item 3: the count Cowork asked before any run (2026-12-25, 07:13), from item 3's files on the CPU.

On a split (held-out by default), the mentions in three groups by kind:
- **shared:** the text names more than one item (``shared``);
- **unseen:** no train mark targets the item;
- **line:** the rest.

The groups are counted twice:
- **by the build's seen** (``pool.seen``: a target in any train mention);
- **by a run's seen, estimated:** the trainer's windows drawn uniformly over the shard's training tokens. The share of
  ``entities`` in the mix and the run's tokens are given (``--share``, ``--tokens``); the trainer draws a shard a row,
  then a start, so this is the same draw in expectation, not the run's own.

For each group and kind it reports:
- the mentions;
- how many times their item is a target in the train split: 1, 2 to 3, 4 to 7, 8 to 31, 32 to 255, 256 and more (0
  is the unseen). The targets counted are the marks a run trains on: the kinds in ``CB_QFHRR_KINDS``' default, every
  kind but ``head_en``;
- the same by the estimated run's own count;
- for the fact kinds, the share of a group's fact mentions held by its 10, 100 and 1,000 most frequent items.

The output holds counts only.

  python validation/count_0146_lines.py --targets <item 3's folder> --tail <entities' held-out tokens> --out <json>
         [--split held] [--share 0.163] [--tokens 160e6] [--seq 2048] [--seed 0]

Wired: STANDALONE (order 0146's count).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from cubbyllm.model.heads.qfhrr_codes import KINDS  # noqa: E402

__wiring__ = "STANDALONE"
BINS = (1, 2, 4, 8, 32, 256)                              # 1, 2-3, 4-7, 8-31, 32-255, 256+
LABELS = ("1", "2-3", "4-7", "8-31", "32-255", "256+")
SPLITS = {"dev": 1, "held": 2}
TOPS = (10, 100, 1000)


def by_bin(counts: np.ndarray) -> dict:
    """``counts`` (one a mention, its item's count) by the bins; 0 apart."""
    out = {"0": int((counts == 0).sum())}
    edges = list(BINS) + [np.iinfo(np.int64).max]
    for lab, lo, hi in zip(LABELS, edges[:-1], edges[1:]):
        out[lab] = int(((counts >= lo) & (counts < hi)).sum())
    return out


def tops(items: np.ndarray) -> dict:
    """The share of these mentions whose item is among their 10, 100 and 1,000 most frequent items."""
    if not len(items):
        return {str(t): None for t in TOPS}
    c = np.sort(np.bincount(items))[::-1]
    return {str(t): round(float(c[:t].sum() / len(items)), 4) for t in TOPS}


def run_counts(pos, item, train_marks, train_len: int, share: float, tokens: float, seq: int, seed: int, n: int):
    """An estimated run's count an item: the train marks inside windows drawn as the trainer draws them."""
    windows = int(tokens * share / seq)
    starts = np.sort(np.random.default_rng(seed).integers(0, train_len - seq - 1, windows).astype(pos.dtype))
    lo = np.searchsorted(pos, starts)
    hi = np.searchsorted(pos, (starts + seq).astype(pos.dtype))
    idx = np.concatenate([np.arange(a, b) for a, b in zip(lo, hi)]) if windows else np.zeros(0, np.int64)
    idx = idx[train_marks[idx]]
    return np.bincount(item[idx], minlength=n), windows, len(idx)


def table(sel, groups, kind, item, train_count, run_count) -> dict:
    out = {}
    for g, mask in groups.items():
        for k, name in enumerate(KINDS):
            m = sel[mask & (kind[sel] == k)]
            out[f"{g}/{name}"] = {"mentions": int(len(m)), "train_count": by_bin(train_count[item[m]]),
                                  "run_count": by_bin(run_count[item[m]])}
        for lang, ks in (("en", (4,)), ("fr", (5,)), ("all", (4, 5))):
            m = sel[mask & np.isin(kind[sel], ks)]
            out[f"{g}/fact_{lang}"] = {**out.get(f"{g}/fact_{lang}", {}), "tops": tops(item[m])}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", required=True)
    ap.add_argument("--tail", type=int, required=True, help="the shard's held-out tokens (its _holdout.json entry)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--split", choices=list(SPLITS), default="held")
    ap.add_argument("--share", type=float, default=0.163)
    ap.add_argument("--tokens", type=float, default=160e6)
    ap.add_argument("--seq", type=int, default=2048)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    t = time.time()
    f = pathlib.Path(a.targets)
    meta = json.load(open(f / "meta.json", encoding="utf-8"))
    load = lambda name, dt: np.fromfile(f / f"entities.qfhrr.{name}", dtype=dt)  # noqa: E731
    pos, item, kind, split, shared = (load("pos.u32", np.uint32), load("item.i32", np.int32), load("kind.u8", np.uint8),
                                      load("split.u8", np.uint8), load("shared.u8", np.uint8).astype(bool))
    seen = np.fromfile(f / "pool.seen.u8", dtype=np.uint8).astype(bool)
    n = len(seen)
    train_marks = (split == 0) & (kind != KINDS.index("head_en"))
    train_count = np.bincount(item[train_marks], minlength=n)
    train_len = int(meta["tokens"]) - a.tail
    run_count, windows, marks = run_counts(pos, item, train_marks, train_len, a.share, a.tokens, a.seq, a.seed, n)
    sel = np.flatnonzero(split == SPLITS[a.split])
    sh = shared[sel]
    rec = {"order": "0146", "what": "item 3's mentions by kind and by how often their item is trained, before any run",
           "split": a.split, "mentions": int(len(sel)), "pool": n, "date": time.strftime("%Y-%m-%d"),
           "trained_kinds": [k for k in KINDS if k != "head_en"], "bins": LABELS,
           "train": {"marks": int(train_marks.sum()), "items": int((train_count > 0).sum()), "tokens": train_len},
           "run_estimate": {"share": a.share, "tokens": a.tokens, "seq": a.seq, "seed": a.seed, "windows": windows,
                            "marks": int(marks), "items": int((run_count > 0).sum())}}
    for name, s in (("by_build_seen", seen), ("by_run_seen", run_count > 0)):
        un = ~sh & ~s[item[sel]]
        groups = {"line": ~sh & ~un, "shared": sh, "unseen": un}
        rec[name] = table(sel, groups, kind, item, train_count, run_count)
    rec["seconds"] = round(time.time() - t)
    pathlib.Path(a.out).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in rec.items() if not k.startswith("by_")}), flush=True)
    return 0


__all__ = ["by_bin", "run_counts", "table", "tops"]

if __name__ == "__main__":
    raise SystemExit(main())
