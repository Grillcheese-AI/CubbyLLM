"""read_0146_slots -- order 0146's read of arm B or arm B-D: each fact mention's three slots, unbound and cleaned up.

Cowork, 2026-12-25 07:35 (in 0146, ``1386b0db``):
- **The mentions:** item 3's fact mentions with a property and a subject in the pool (``prop``, ``subj``), of dev
  and of held-out, the first ``--max`` of each in one order, seeded 146.
- **Each slot** (subject, relation, object): the head's output at the mention's predicting token is unbound by the
  slot's role key. It is then scored against every candidate:
  - candidates: the fact pool (every item in a fact mention, ``fact_pool``) for the subject and the object, and the
    relation codes of 0109's order for the relation;
  - a candidate's score is the sum over the 80 blocks of a table at its bins. Arm B's table is the cosine of the
    unbound angle to each bin; arm B-D's is the probability of each bound bin;
  - the pick is the top score, the margin the top less the second over 80. A tie is wrong.
- **The threshold**, a slot kind and an arm: the 99th percentile of the wrong top-1 picks' margins on dev. A slot is
  handed when its margin is at least that; with no wrong pick on dev, every slot is handed.
- **The line**, a slot kind at a time, on held-out: the share of the handed slots that are wrong, with the share
  refused beside. A kind with fewer than 200 handed isn't read. The arm meets the line when every kind read is under
  2%, and is killed when any is over 5%. There is no seen line.
- **Beside:** the shares by the run's count of the slot's item in that role (as subject, as object), in
  ``by_count``'s bins.

  python validation/read_0146_slots.py --ckpt <final.pt> --targets <item 3's folder, rebuilt for arm B>
         --shard <0109's entities.u32> --tail <its held-out tokens> --out <json> [--max 20000] [--seq 2048]

Wired: STANDALONE (order 0146's read of arms B and B-D; ``validation/pod/kit_0146_qfhrr.py`` runs it).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
SLOTS = (("subject", "s"), ("relation", "r"), ("object", "o"))
FLOOR, PCT, MEET, KILL = 200, 99, 0.02, 0.05
FILES = (("pos", "u32", "uint32"), ("item", "i32", "int32"), ("kind", "u8", "uint8"), ("len", "u8", "uint8"),
         ("split", "u8", "uint8"), ("prop", "u8", "uint8"), ("subj", "i32", "int32"))


def facts(folder) -> dict:
    """Item 3's arrays arm B reads, memory-mapped, with the relations' order (``props``) and the pool's codes."""
    f = pathlib.Path(folder)
    t = {k: np.memmap(f / f"entities.qfhrr.{k}.{ext}", dtype=dt, mode="r") for k, ext, dt in FILES}
    t["props"] = json.load(open(f / "meta.json", encoding="utf-8"))["props"]
    t["codes"] = np.memmap(f / "pool.codes.u8", dtype=np.uint8, mode="r").reshape(-1, 80)
    return t


def fact_rows(t: dict) -> np.ndarray:
    """Every row that is a whole fact: a fact kind, a property, a subject in the pool."""
    return np.flatnonzero((np.asarray(t["kind"]) >= 4) & (np.asarray(t["prop"]) != 255) & (np.asarray(t["subj"]) >= 0))


def fact_pool(t: dict, rows: np.ndarray) -> np.ndarray:
    """The subject and object slots' candidates: every pool item that is a fact's subject or object, sorted."""
    return np.union1d(np.asarray(t["subj"])[rows], np.asarray(t["item"])[rows])


def draw(t: dict, rows: np.ndarray, which: str, most: int) -> np.ndarray:
    """The split's fact rows in one order, seeded 146, the first ``most``, sorted."""
    sel = rows[np.asarray(t["split"])[rows] == (1 if which == "dev" else 2)]
    return np.sort(np.random.default_rng(146).permutation(sel)[:most])


def outputs(model, meta, t: dict, shard, t0: int, sel: np.ndarray, seq: int, batch: int, dev) -> np.ndarray:
    """The head's output at each row's predicting token: arm B's angle a block [n, 80], arm B-D's probabilities
    [n, 80, 128] (float16)."""
    import torch
    from read_0146 import windows_for
    arm = meta["qfhrr"]["arm"]
    pos, lens = np.asarray(t["pos"])[sel].astype(np.int64), np.asarray(t["len"])[sel].astype(np.int64)
    starts = windows_for(pos, lens, t0, len(shard), seq)
    out = [None] * len(sel)
    uniq = np.unique(starts)
    for c in range(0, len(uniq), batch):
        ws = uniq[c:c + batch]
        ids = torch.from_numpy(np.stack([np.asarray(shard[w:w + seq], dtype=np.int64) for w in ws])).to(dev)
        with torch.no_grad():
            h = model.features(ids).float()
            at = [(m, b) for b, w in enumerate(ws) for m in np.flatnonzero(starts == w)]
            hm = torch.stack([h[b, int(pos[m] - ws[b])] for m, b in at])
            if arm == "BD":
                got = model.qfhrr(hm).float().softmax(-1).half().cpu().numpy()
            else:
                phasor, _, _ = model.qfhrr(hm)
                got = (torch.atan2(phasor[..., 1], phasor[..., 0]) % (2 * math.pi)).cpu().numpy()
        for (m, _), g in zip(at, got):
            out[m] = g
    return np.stack(out) if out else np.zeros((0, 80), np.float32)


def tables(got: np.ndarray, role: str, arm: str):
    """[n, 80, 128] float32: each block's score of each bin for the slot ``role``, the role taken off."""
    import torch
    from cubbyllm.model.heads.qfhrr_codes import L, ROLES
    rho = torch.from_numpy(ROLES[role].astype(np.int64))
    bins = torch.arange(L)
    if arm == "BD":                                    # the probability of the bound bin (bin + role) mod L
        p = torch.from_numpy(np.asarray(got, dtype=np.float32))
        return p.gather(-1, ((bins[None, :] + rho[:, None]) % L).expand(p.shape[0], -1, -1))
    a = torch.from_numpy(np.asarray(got, dtype=np.float32)) - rho.float() * (2 * math.pi / L)
    return torch.cos(a[..., None] - bins.float() * (2 * math.pi / L))


def best(tab, codes, dev, chunk: int = 1_000_000, q: int = 128) -> tuple[np.ndarray, np.ndarray]:
    """(the top candidate a row, -1 on a tie; its margin over the second, over 80): every candidate's score is the
    sum of the row's table at its bins (``embedding_bag`` over the candidates' codes, a uint8 tensor on the device:
    sent once, 2 GB at the build's fact pool)."""
    import torch
    import torch.nn.functional as F
    n, k, l = tab.shape  # noqa: E741
    off = (torch.arange(k, device=dev) * l).to(torch.int32)
    pick, margin = np.full(n, -1, np.int64), np.zeros(n, np.float32)
    for a in range(0, n, q):
        w = tab[a:a + q].reshape(-1, k * l).T.contiguous().to(dev)              # [80 x 128, q]
        top = torch.full((2, w.shape[1]), -math.inf, device=dev)
        arg = torch.zeros((2, w.shape[1]), dtype=torch.long, device=dev)
        for c in range(0, len(codes), chunk):
            idx = codes[c:c + chunk].to(torch.int32) + off
            s = F.embedding_bag(idx, w, mode="sum")                               # [chunk, q]
            v, i = s.topk(min(2, s.shape[0]), dim=0)
            v2, i2 = torch.cat([top, v]), torch.cat([arg, i + c])
            o = v2.topk(2, dim=0).indices
            top, arg = v2.gather(0, o), i2.gather(0, o)
        tie = top[0] == top[1]
        pick[a:a + q] = torch.where(tie, -1, arg[0]).cpu().numpy()
        margin[a:a + q] = ((top[0] - top[1]) / k).cpu().numpy()
    return pick, margin


def threshold(margin: np.ndarray, wrong: np.ndarray) -> "float | None":
    """The 99th percentile of the wrong picks' margins; None (every slot handed) with no wrong pick."""
    return float(np.percentile(margin[wrong], PCT)) if wrong.any() else None


def by_count(count: np.ndarray, truth: np.ndarray, handed: np.ndarray, wrong: np.ndarray) -> dict:
    """The shares by the run's count of the slot's true item in its role, in ``by_count``'s bins (0 apart)."""
    from read_0146_lines import COUNT_BINS
    c = count[truth]
    out = {}
    for lo, hi in ((0, 0),) + COUNT_BINS:
        g = (c >= lo) & (c <= (hi if hi is not None else np.iinfo(np.int64).max))
        name = "0" if hi == 0 else f"{lo}" if hi == lo else f"{lo}+" if hi is None else f"{lo}-{hi}"
        n, h = int(g.sum()), int((g & handed).sum())
        out[name] = {"slots": n, "handed": h, "wrong_handed": int((g & handed & wrong).sum()),
                     "refused_share": round(1 - h / n, 4) if n else None}
    return out


def line(held: dict) -> dict:
    """The arm's line, a slot kind at a time: the kinds read (200 handed or more), meets and killed."""
    read = {k: v["wrong_share"] for k, v in held.items() if v["handed"] >= FLOOR}
    return {"kinds_read": sorted(read), "floor": FLOOR, "meets": bool(read) and all(v < MEET for v in read.values()),
            "killed": any(v > KILL for v in read.values()), "under": MEET, "over": KILL}


def slots(t: dict, sel: dict, got: dict, arm: str, candidates: dict, counts: dict, dev) -> dict:
    """Dev's thresholds, then held-out's shares, a slot kind at a time."""
    rec = {"dev": {}, "held": {}}
    for name, role in SLOTS:
        cands, thr = candidates[name], None
        for split in ("dev", "held"):
            rows = sel[split]
            truth = (np.asarray(t["subj"])[rows] if role == "s" else np.asarray(t["prop"])[rows] if role == "r"
                     else np.asarray(t["item"])[rows]).astype(np.int64)
            pick, margin = best(tables(got[split], role, arm), cands["codes"], dev)
            picked = np.where(pick >= 0, cands["ids"][np.maximum(pick, 0)], -1)
            wrong = picked != truth
            if split == "dev":
                thr = threshold(margin, wrong)
                rec["dev"][name] = {"slots": int(len(rows)), "top1_right": int((~wrong).sum()), "wrong": int(wrong.sum()),
                                    "threshold": thr}
                continue
            handed = margin >= thr if thr is not None else np.ones(len(rows), bool)
            h = int(handed.sum())
            r = {"slots": int(len(rows)), "top1_right": int((~wrong).sum()), "handed": h,
                 "wrong_handed": int((handed & wrong).sum()),
                 "wrong_share": round(int((handed & wrong).sum()) / h, 4) if h else None,
                 "refused_share": round(1 - h / len(rows), 4) if len(rows) else None}
            if name in counts and counts[name] is not None:
                r["by_count"] = by_count(counts[name], truth, handed, wrong)
            rec["held"][name] = r
    rec["line"] = line(rec["held"])
    return rec


def main(argv=None) -> int:
    import torch
    from qfhrr_train_0146 import SUBJ_KEY, seen_of
    from read_0146 import load
    from cubbyllm.model.heads.qfhrr_codes import relation_bins
    ap = argparse.ArgumentParser()
    for k in ("--ckpt", "--targets", "--shard", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--tail", type=int, required=True, help="the shard's held-out tokens (its _holdout.json entry)")
    ap.add_argument("--max", type=int, default=20000, help="the fact mentions read a split")
    ap.add_argument("--seq", type=int, default=2048)
    ap.add_argument("--batch", type=int, default=8)
    a = ap.parse_args(argv)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    t0_ = time.time()
    t = facts(a.targets)
    shard = np.memmap(a.shard, dtype=np.uint32, mode="r")
    model, meta = load(a.ckpt, dev)
    arm = (meta.get("qfhrr") or {}).get("arm")
    if arm not in ("B", "BD"):
        raise SystemExit(f"{a.ckpt}: arm {arm!r}; the slots read is arm B's and arm B-D's")
    rows = fact_rows(t)
    pool = fact_pool(t, rows)
    on = lambda c: torch.from_numpy(np.ascontiguousarray(c)).to(dev)  # noqa: E731
    candidates = {"subject": {"ids": pool, "codes": on(t["codes"][pool])},
                  "relation": {"ids": np.arange(len(t["props"])),
                               "codes": on(np.stack([relation_bins(p) for p in t["props"]]))}}
    candidates["object"] = candidates["subject"]
    sel = {s: draw(t, rows, s, a.max) for s in ("dev", "held")}
    t1 = time.time()
    got = {s: outputs(model, meta, t, shard, len(shard) - a.tail, sel[s], a.seq, a.batch, dev) for s in sel}
    t2 = time.time()
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False, mmap=True)
    counts = {"subject": seen_of(ck, SUBJ_KEY), "object": model.qfhrr_seen}
    rec = slots(t, sel, got, arm, candidates, counts, dev)
    rec |= {"order": "0146", "ckpt": pathlib.Path(a.ckpt).name, "arm": arm, "fact_pool": int(len(pool)),
            "relations": len(t["props"]), "mentions": {s: int(len(v)) for s, v in sel.items()}, "seq": a.seq,
            "seconds_by_part": {"load": round(t1 - t0_), "forward": round(t2 - t1), "cleanup": round(time.time() - t2)},
            "seconds": round(time.time() - t0_), "date": time.strftime("%Y-%m-%d")}
    pathlib.Path(a.out).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ("arm", "line", "mentions", "seconds")}), flush=True)
    return 0


__all__ = ["FLOOR", "SLOTS", "best", "by_count", "draw", "fact_pool", "fact_rows", "facts", "line", "outputs",
           "slots", "tables", "threshold"]

if __name__ == "__main__":
    raise SystemExit(main())
