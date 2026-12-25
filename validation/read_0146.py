"""read_0146 -- order 0146's read of one run: its head's concept, confidence and arm U lines on item 3's dev or
held-out mentions, read from the run's final checkpoint. On the box after each run; on the CPU for a tiny model.

**For each mention** (item 3's rows of the split asked), from the model's hidden state at its predicting token:
- **The token head** writes the label right when its argmax at each of the label's positions is the label's next
  token. With every argmax right, greedy decoding from there writes the label exactly, so one forward pass reads it.
- **The head's bins:** arm P quantizes each block's phasor; arm C takes each block's top bin.
  - **Cleanup** picks the pool item whose 80 bins equal the predicted bins on the most blocks; a tie is wrong.
  - **The block agreement** with the true code is also reported (chance 1/128).
- **The confidence:** arm P's is the mean of ``sigmoid(|raw| - 1)``, the calibrated one (the paste's mean length is
  reported beside); arm C's is the mean top probability.

**The windows:** item 3's dev and held-out mentions are in 0109's held-out tail, which no run trains on. The tail is
read in windows of ``--seq`` tokens every half window. A mention is read in the window that holds its label with the
most context before it: at least half a window less the label's length.

**The lines** (``read_0146_lines.py``) follow the order's "Amended 2026-12-24, second" and "The target is T2". The
line reads the mentions of seen items whose text names one item; the rest are counted apart.
- **Seen is the run's own** (Cowork 2026-12-25, 07:13): the count of each item its trained marks targeted, from the
  checkpoint read. A run with no head takes another run's (``--seen-from``: a control its seed's first joint run, the
  pair's tied trunk ``q_fp_pair``). With neither, the build's ``pool.seen``, and the record says so. The lines by the
  build's seen are reported beside (``by_build_seen``), and the line by the run's count (``by_count``).
- **The draw:** the split's mentions in one order, seeded 146; the first ``--max`` on the line, the first
  ``--max-shared`` on shared texts and the first ``--max-unseen`` unseen.

  python validation/read_0146.py --ckpt <final.pt> --targets <item 3's folder> --shard <0109's entities.u32>
         --tail <its held-out tokens> --split dev|held --out <json> [--max 20000] [--max-shared 1000]
         [--max-unseen 1000] [--seq 2048] [--batch 8] [--seen-from <another run's final.pt>]

Wired: STANDALONE (order 0146's read).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]


def load(path: str, dev):
    """A checkpoint with or without the head: the trunk from its meta, the head from ``meta['qfhrr']``."""
    import torch
    import train_base as tb
    from cubbyllm.model.heads.qfhrr_phase import BIN_ARMS, BinHead, PhaseHead, PhaseLoss
    from qfhrr_train_0146 import seen_of
    ck = torch.load(path, map_location="cpu", weights_only=False)
    q = ck["meta"].get("qfhrr")
    model = tb.build_model({k: v for k, v in ck["meta"].items() if k != "qfhrr"}, dev)
    if q:
        d = int(ck["meta"]["D"])
        on_bins = q["arm"] in BIN_ARMS                                   # arm C, and arm B-D
        model.qfhrr = (BinHead(d) if on_bins else PhaseHead(d)).to(dev)
        model.qfhrr_loss = None if on_bins else PhaseLoss(q.get("unif") or 0.0, q.get("conf") or 0.1)
    params = list(model.parameters())
    if len(params) != len(ck["params"]):
        raise SystemExit(f"{path}: {len(ck['params'])} tensors, the model has {len(params)}")
    with torch.no_grad():
        for p, s in zip(params, ck["params"]):
            p.copy_(s.to(p.device))
        for p, s in zip(model.context_source.parameters(), ck["router"]):
            p.copy_(s.to(p.device))
    model.qfhrr_seen = seen_of(ck)                    # the run's count of each item, when its checkpoint has one
    return model, ck["meta"]


FILES = (("pos", "u32", "uint32"), ("item", "i32", "int32"), ("kind", "u8", "uint8"), ("len", "u8", "uint8"),
         ("split", "u8", "uint8"), ("shared", "u8", "uint8"))


def targets(folder) -> dict:
    """Item 3's per-mention arrays, by name (``entities.qfhrr.<name>.<u32|i32|u8>``), memory-mapped."""
    f = pathlib.Path(folder)
    return {k: np.memmap(f / f"entities.qfhrr.{k}.{ext}", dtype=dt, mode="r") for k, ext, dt in FILES}


def windows_for(pos: np.ndarray, lens: np.ndarray, t0: int, n: int, seq: int) -> np.ndarray:
    """The window start each mention is read in: the earliest multiple of seq/2 from t0 whose window holds the label
    (its last predicting position ``pos + len - 1`` under ``w + seq``), clamped where the tail ends."""
    half = seq // 2
    k = np.maximum((pos - t0) // half - 1, 0)
    over = pos + lens > t0 + k * half + seq
    k = np.where(over, k + 1, k)
    return np.minimum(t0 + k * half, max(n - seq - 1, t0))


def read(model, meta, targets: dict, shard, t0: int, sel: np.ndarray, seq: int, batch: int, dev) -> dict:
    """Per mention: the token head right, the predicted bins, the confidences. ``targets`` holds item 3's arrays."""
    import torch
    pos, lens = targets["pos"][sel].astype(np.int64), targets["len"][sel].astype(np.int64)
    starts = windows_for(pos, lens, t0, len(shard), seq)
    head, arm = getattr(model, "qfhrr", None), (meta.get("qfhrr") or {}).get("arm")
    out = {k: [] for k in ("token_right", "bins", "conf", "conf_len", "phasor")}
    order = np.argsort(starts, kind="stable")
    uniq = np.unique(starts)
    for c in range(0, len(uniq), batch):
        ws = uniq[c:c + batch]
        ids = torch.from_numpy(np.stack([np.asarray(shard[w:w + seq + 1], dtype=np.int64) for w in ws])).to(dev)
        with torch.no_grad():
            h = model.features(ids[:, :-1]).float()
        for b, w in enumerate(ws):
            for m in order[np.searchsorted(starts[order], w):np.searchsorted(starts[order], w, "right")]:
                col, ln = int(pos[m] - w), int(lens[m])
                with torch.no_grad():
                    logits = model.logits_from(h[b:b + 1, col:col + ln])[0]
                out["token_right"].append((m, bool(torch.equal(logits.argmax(-1), ids[b, col + 1:col + 1 + ln]))))
                if head is None:
                    continue
                with torch.no_grad():
                    if arm == "C":
                        bins, top = head.predict(head(h[b, col][None]))
                        out["conf"].append((m, float(top.mean())))
                    else:
                        phasor, mean_len, mag = head(h[b, col][None])
                        bins = head.quantize_phase(phasor)
                        out["conf"].append((m, float(head.block_confidence(mag).mean())))
                        out["conf_len"].append((m, float(mean_len)))
                        out["phasor"].append((m, phasor[0].cpu().numpy()))
                out["bins"].append((m, bins[0].cpu().numpy().astype(np.uint8)))
    return {k: dict(v) for k, v in out.items()}


def mentions(split: np.ndarray, which: str, groups: dict, most: dict) -> np.ndarray:
    """The mentions a read reads: the split's rows in one order, seeded 146, then the first ``most[g]`` of each group
    ``g`` (a bool a row) in that order. The same seen gives every run the same rows."""
    sel = np.flatnonzero(split == (1 if which == "dev" else 2))
    order = np.random.default_rng(146).permutation(sel)
    return np.sort(np.concatenate([order[groups[g][order]][:most[g]] for g in groups]))


def seen_for(model, path, pool_seen: np.ndarray, n: int) -> tuple[np.ndarray, dict]:
    """The read's seen: the checkpoint's own count, else ``path``'s (another run's final), else the build's."""
    import torch
    from qfhrr_train_0146 import seen_of
    own = getattr(model, "qfhrr_seen", None)
    if own is not None and path:
        raise SystemExit("--seen-from: this checkpoint has a count of its own")
    count, came = own, "own"
    if count is None and path:
        count, came = seen_of(torch.load(path, map_location="cpu", weights_only=False, mmap=True)), pathlib.Path(path).name
        if count is None:
            raise SystemExit(f"--seen-from {path}: that checkpoint has no count")
    if count is None:
        count, came = pool_seen.astype(np.uint32), "build"
    if len(count) != n:
        raise SystemExit(f"the seen counts {len(count)} items, the pool has {n}")
    bits = np.packbits(count > 0).tobytes()
    return count, {"from": came, "items": int(np.count_nonzero(count)), "marks": int(count.sum()),
                   "sha": hashlib.sha256(bits).hexdigest()[:16]}


def cleanup(bins: np.ndarray, pool_codes, dev, chunk: int = 2_000_000) -> tuple[int, int]:
    """(the pool index agreeing on most blocks, how many), or (-1, how many) on a tie: the pool on the device."""
    import torch
    q = torch.from_numpy(bins.astype(np.uint8)).to(dev)
    best, where, ties = -1, -1, 0
    for a in range(0, pool_codes.shape[0], chunk):
        agree = (pool_codes[a:a + chunk] == q).sum(1)
        m = int(agree.max())
        if m > best:
            best, where, ties = m, a + int(agree.argmax()), int((agree == m).sum())
        elif m == best:
            ties += int((agree == m).sum())
    return (where if ties == 1 else -1), best


class PoolIndex:
    """The pool's codes by block and bin, for the same answer as ``cleanup`` at about 1/128 of its work.

    A query's agreement is 80 gathers of the items that share its bin in a block (about P/128 each) and one scatter of
    ones. ``cleanup`` compares the query with every code, 7.2 s a mention on one CPU thread at 27M items. Built once a
    read: 80 x P int32 on the device (8.6 GB at 27M)."""

    def __init__(self, pool_codes, dev):
        import torch
        codes = torch.as_tensor(np.asarray(pool_codes)).to(dev)
        self.n, k = codes.shape
        self.perm = torch.empty((k, self.n), dtype=torch.int32, device=dev)
        self.off, cap = [], 0
        for b in range(k):
            col = codes[:, b].to(torch.int16)
            self.perm[b] = torch.argsort(col, stable=True).to(torch.int32)
            cnt = torch.bincount(col.long(), minlength=256)
            self.off.append([0] + torch.cumsum(cnt, 0).tolist())
            cap += int(cnt.max())
        self.count = torch.zeros(self.n, dtype=torch.int32, device=dev)
        self.ones = torch.ones(cap, dtype=torch.int32, device=dev)

    def best(self, bins) -> tuple[int, int]:
        """(the pool index agreeing on most blocks, how many), or (-1, how many) on a tie, as ``cleanup``."""
        import torch
        idx = torch.cat([self.perm[b, self.off[b][v]:self.off[b][v + 1]] for b, v in enumerate(int(x) for x in bins)])
        self.count.zero_()
        self.count.index_add_(0, idx.long(), self.ones[:len(idx)])
        m, where = (int(x) for x in torch.max(self.count, 0))
        return (where if int((self.count == m).sum()) == 1 else -1), m


def main(argv=None) -> int:
    import torch
    from read_0146_lines import lines
    ap = argparse.ArgumentParser()
    for k in ("--ckpt", "--targets", "--shard", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--tail", type=int, required=True, help="the shard's held-out tokens (its _holdout.json entry)")
    ap.add_argument("--split", choices=["dev", "held"], required=True)
    ap.add_argument("--max", type=int, default=20000, help="the line's mentions")
    ap.add_argument("--max-shared", type=int, default=1000)
    ap.add_argument("--max-unseen", type=int, default=1000)
    ap.add_argument("--seq", type=int, default=2048)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--seen-from", help="a run with no count of its own: another run's final checkpoint, whose is used")
    a = ap.parse_args(argv)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    t = time.time()
    f = pathlib.Path(a.targets)
    tg = targets(f)
    pool = np.memmap(f / "pool.codes.u8", dtype=np.uint8, mode="r").reshape(-1, 80)
    seen = np.fromfile(f / "pool.seen.u8", dtype=np.uint8)
    shard = np.memmap(a.shard, dtype=np.uint32, mode="r")
    t0 = len(shard) - a.tail
    model, meta = load(a.ckpt, dev)
    count, seen_rec = seen_for(model, a.seen_from, seen, len(pool))
    item, shared = np.asarray(tg["item"]), np.asarray(tg["shared"]).astype(bool)
    unseen = ~shared & (count[item] == 0)
    groups = {"line": ~shared & ~unseen, "shared": shared, "unseen": unseen}
    sel = mentions(np.asarray(tg["split"]), a.split, groups,
                   {"line": a.max, "shared": a.max_shared, "unseen": a.max_unseen})
    t1 = time.time()
    got = read(model, meta, tg, shard, t0, sel, a.seq, a.batch, dev)
    t2 = time.time()
    index = PoolIndex(pool, dev) if got["bins"] else None
    t3 = time.time()
    picks = {m: index.best(b) for m, b in got["bins"].items()}
    parts = {"load": round(t1 - t), "forward": round(t2 - t1), "index": round(t3 - t2), "cleanup": round(time.time() - t3)}
    rec = lines(sel, tg, count, pool, got, picks, meta, by_count=True)
    rec["seen"] = seen_rec | {"not_in_build_seen": int(np.count_nonzero((count > 0) & (seen == 0)))}
    rec["by_build_seen"] = lines(sel, tg, seen, pool, got, picks, meta)["by_group"]
    rec |= {"order": "0146", "ckpt": pathlib.Path(a.ckpt).name, "split": a.split, "mentions": int(len(sel)),
            "mentions_sha": hashlib.sha256(sel.astype(np.int64).tobytes()).hexdigest()[:16],
            "pool": int(len(pool)), "seq": a.seq, "seconds": round(time.time() - t), "seconds_by_part": parts,
            "date": time.strftime("%Y-%m-%d")}
    pathlib.Path(a.out).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in rec.items() if k != "by_group"}), flush=True)
    return 0


__all__ = ["FILES", "PoolIndex", "cleanup", "load", "mentions", "read", "targets", "windows_for"]

if __name__ == "__main__":
    raise SystemExit(main())
