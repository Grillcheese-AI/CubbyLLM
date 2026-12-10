"""Order 0117, step 1: the Fisher read. Which of each FFN's intermediate dimensions each domain needs, per layer,
then the ablation of each domain's 12 most important, and the pre-registered choice of the expert layers and the
shared core. No training.

For each SwiGLU (``a = silu(g(x)) * u(x)``, then ``o(a)``) and each intermediate dimension j, on a domain's training
windows (never the held-out tails: windows start inside each shard's training range, as ``train_base.Corpus`` cuts it):
- **per token** (the order's definition): ``F_tok(l, j)`` = the mean over tokens of ``(a_j * dL/da_j)^2``;
- **per window** (Fisher-MoE's, He et al., arXiv 2606.05538: the empirical Fisher of a mask ``m_j`` on ``a_j``, whose
  gradient over a window is ``sum_t a_tj dL/da_tj``): ``F_win(l, j)`` = the mean over windows of that sum, squared.
Both are kept; the choice below uses ``F_win`` (the mask's Fisher) and the report gives the two rankings' agreement.

Domains: ``math``, ``entities``, ``chat``, ``convs``, and ``rest`` (every other shard, drawn by its training size).

Reported per layer: the mean pairwise Jensen-Shannon divergence between the domains' normalised profiles, the mean
pairwise overlap of their top 10%. **The ablation:** each domain's 12 most important dimensions model-wide (by its own
F) zeroed, every domain's loss read on other training windows; beside it 12 random dimensions (3 seeds) and none.
**The decision (Build 2):** the 8 layers with the largest divergence (if the largest is within 10% of the smallest:
layers 3, 7, ..., 31), and on each the shared core: the ``core`` dimensions with the best worst rank across domains.

    python validation/exp_0117_fisher.py --ckpt <more_A_stable_end.pt> --cache <token_cache_c3> \
        --npz <out .npz, off the repo> --out validation/logs/fisher_0117_<date>.json

Wired: STANDALONE (order 0117's read; ``validation/moe_upcycle.py`` reads its ``--npz``).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import time

import numpy as np

__wiring__ = "STANDALONE"
DOMAINS = ("math", "entities", "chat", "convs")


def ffns(model) -> list:
    """The SwiGLUs in layer order: every module with Linear ``g``, ``u`` and ``o`` (today's and the trimmed one)."""
    import torch.nn as nn
    return [m for m in model.modules()
            if all(isinstance(getattr(m, k, None), nn.Linear) for k in ("g", "u", "o"))]


class Tap:
    """Wraps each SwiGLU's forward: keeps ``a`` (and its gradient) and applies a mask on it, if one is set."""

    def __init__(self, mods: list) -> None:
        import torch.nn.functional as F
        self.mods, self.acts, self.masks = mods, [None] * len(mods), [None] * len(mods)
        for i, m in enumerate(mods):
            def fwd(x, m=m, i=i):
                a = F.silu(m.g(x)) * m.u(x)
                if self.masks[i] is not None:
                    a = a * self.masks[i]
                if a.requires_grad:
                    a.retain_grad()
                self.acts[i] = a
                return m.o(a)
            m.forward = fwd

    def clear_masks(self) -> None:
        self.masks = [None] * len(self.mods)


def training_windows(cache: str, names: list, n: int, seq: int, seed: int, val_tokens: int = 2_000_000):
    """``n`` windows of ``seq + 1`` tokens from the named shards' training ranges (the held-out tail kept out by
    ``train_base.Corpus``' rule: ``_holdout.json``'s length, else min(val_tokens, 5%)), shards drawn by size."""
    holds_p = os.path.join(cache, "_holdout.json")
    holds = json.load(open(holds_p, encoding="utf-8")) if os.path.exists(holds_p) else {}
    arrs = {k: np.memmap(os.path.join(cache, f"{k}.u32"), dtype=np.uint32, mode="r") for k in names}
    train = {k: len(a) - (int(holds[k]) if k in holds else min(val_tokens, int(0.05 * len(a)))) for k, a in arrs.items()}
    w = np.array([train[k] for k in names], dtype=np.float64)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n):
        k = names[int(rng.choice(len(names), p=w / w.sum()))]
        i = int(rng.integers(0, train[k] - seq - 1))
        out.append(np.asarray(arrs[k][i:i + seq + 1], dtype=np.int64))
    return np.stack(out)


def domain_names(cache: str) -> dict:
    shards = sorted(p.stem for p in pathlib.Path(cache).glob("*.u32") if " (" not in p.stem)
    out = {d: [d] for d in DOMAINS if d in shards}
    out["rest"] = [s for s in shards if s not in DOMAINS]
    return out


def fisher(model, tap: Tap, windows: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """-> (F_tok (L, H), F_win (L, H), mean loss) over the windows, one window a backward."""
    import torch
    import torch.nn.functional as F
    L, H = len(tap.mods), tap.mods[0].g.out_features
    tok, win, loss_sum = np.zeros((L, H)), np.zeros((L, H)), 0.0
    for w in windows:
        x = torch.from_numpy(w[None, :-1])
        y = torch.from_numpy(w[None, 1:])
        model.zero_grad(set_to_none=True)
        logits = model.forward(x)
        loss = F.cross_entropy(logits.float().reshape(-1, logits.shape[-1]), y.reshape(-1))
        loss.backward()
        loss_sum += float(loss)
        for li, a in enumerate(tap.acts):
            ag = (a.detach() * a.grad).double()[0]           # (S, H)
            tok[li] += (ag ** 2).mean(0).numpy()
            win[li] += (ag.sum(0) ** 2).numpy()
        tap.acts = [None] * L
    n = len(windows)
    return tok / n, win / n, loss_sum / n


def losses(model, windows: np.ndarray) -> float:
    import torch
    import torch.nn.functional as F
    with torch.no_grad():
        x, y = torch.from_numpy(windows[:, :-1]), torch.from_numpy(windows[:, 1:])
        tot = 0.0
        for i in range(len(x)):
            lg = model.forward(x[i:i + 1])
            tot += float(F.cross_entropy(lg.float().reshape(-1, lg.shape[-1]), y[i].reshape(-1)))
        return tot / len(x)


def js(p: np.ndarray, q: np.ndarray) -> float:
    m = (p + q) / 2

    def kl(a, b):
        z = a > 0
        return float((a[z] * np.log(a[z] / b[z])).sum())
    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def profile(F_: np.ndarray) -> np.ndarray:
    return F_ / np.maximum(F_.sum(-1, keepdims=True), 1e-300)


def layer_stats(Fd: dict) -> dict:
    """Per layer: mean pairwise JS between the domains' profiles, mean pairwise overlap of their top 10%."""
    names = list(Fd)
    L, H = next(iter(Fd.values())).shape
    k = max(1, H // 10)
    jsd, ov = np.zeros(L), np.zeros(L)
    pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
    for li in range(L):
        P = {d: profile(Fd[d][li]) for d in names}
        top = {d: set(np.argsort(-Fd[d][li])[:k].tolist()) for d in names}
        jsd[li] = np.mean([js(P[a], P[b]) for a, b in pairs])
        ov[li] = np.mean([len(top[a] & top[b]) / k for a, b in pairs])
    return {"js": jsd, "top10_overlap": ov}


def decide(jsd: np.ndarray, Fd: dict, n_layers: int = 8, core: int = 1024) -> dict:
    """Build 2: the layers and, on each, the shared core (the dimensions with the best worst rank across domains)."""
    L = len(jsd)
    lo, hi = float(jsd.min()), float(jsd.max())
    flat = hi <= lo * 1.1
    layers = sorted(range(3, L, 4))[:n_layers] if flat else sorted(np.argsort(-jsd, kind="stable")[:n_layers].tolist())
    cores = {}
    for li in layers:
        ranks = np.stack([np.argsort(np.argsort(-Fd[d][li], kind="stable"), kind="stable") for d in Fd])
        worst = ranks.max(0)
        cores[int(li)] = np.sort(np.argsort(worst, kind="stable")[:core]).tolist()
    return {"flat": flat, "layers": [int(x) for x in layers], "cores": cores}


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def load(ckpt: str):
    import sys
    import torch
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    from probe_model import load_model
    ck = torch.load(ckpt, map_location="cpu", weights_only=False, mmap=True)   # the optimizer's state stays on disk
    model = load_model({"meta": ck["meta"], "params": ck["params"], "router": ck.get("router")}, torch.device("cpu"))
    del ck
    return model.float().eval()


def run(model, cache: str, windows: int, ablate_windows: int, seq: int, top: int, seeds: int, n_layers: int,
        core: int, seed: int = 117) -> tuple[dict, dict]:
    import torch
    tap = Tap(ffns(model))
    for p in model.parameters():
        p.requires_grad_(False)                              # only the activations' gradients are needed
    dom = domain_names(cache)
    Ftok, Fwin, base_loss, t0 = {}, {}, {}, time.time()
    for k, (d, names) in enumerate(dom.items()):
        W = training_windows(cache, names, windows, seq, seed + k)
        with torch.enable_grad():
            for m in tap.mods:                               # a graph needs one leaf that requires grad: the input to
                m.g.weight.requires_grad_(True)              # every FFN's gate (its own grad is never read)
            Ftok[d], Fwin[d], base_loss[d] = fisher(model, tap, W)
            for m in tap.mods:
                m.g.weight.requires_grad_(False)
        print(f"  fisher {d}: {windows} windows, loss {base_loss[d]:.4f}, {time.time() - t0:.0f}s", flush=True)
    st = layer_stats(Fwin)
    st_tok = layer_stats(Ftok)
    dec = decide(st["js"], Fwin, n_layers, core)
    L, H = Fwin["rest"].shape
    held = {d: training_windows(cache, names, ablate_windows, seq, seed + 100 + k) for k, (d, names) in enumerate(dom.items())}

    def read(mask_idx):
        tap.clear_masks()
        if mask_idx is not None:
            for li in range(L):
                sel = mask_idx[mask_idx // H == li] % H
                if len(sel):
                    m = torch.ones(H)
                    m[torch.from_numpy(sel)] = 0.0
                    tap.masks[li] = m
        out = {d: round(losses(model, W), 5) for d, W in held.items()}
        tap.clear_masks()
        return out
    abl = {"none": read(None)}
    for d in dom:
        abl[f"top12_{d}"] = read(np.argsort(-Fwin[d].reshape(-1), kind="stable")[:top])
    for s in range(seeds):
        abl[f"random12_seed{s}"] = read(np.random.default_rng(s).choice(L * H, top, replace=False))
        print(f"  ablation random seed {s}: {time.time() - t0:.0f}s", flush=True)
    rep = {"order": "0117", "step": 1, "windows": windows, "seq": seq, "ablate_windows": ablate_windows,
           "domains": {d: names for d, names in dom.items()}, "layers": L, "hidden": H,
           "loss": {d: round(v, 5) for d, v in base_loss.items()},
           "js_win": [round(float(x), 6) for x in st["js"]], "top10_overlap_win": [round(float(x), 4) for x in st["top10_overlap"]],
           "js_tok": [round(float(x), 6) for x in st_tok["js"]],
           "tok_vs_win_spearman": {d: round(float(np.mean([spearman(Ftok[d][li], Fwin[d][li]) for li in range(L)])), 4)
                                   for d in dom},
           "ablation": abl, "decision": {"flat": dec["flat"], "layers": dec["layers"], "core": core},
           "seconds": round(time.time() - t0, 1)}
    arrays = {f"Fwin_{d}": Fwin[d] for d in dom} | {f"Ftok_{d}": Ftok[d] for d in dom} | \
             {"layers": np.array(dec["layers"]), "cores": np.array([dec["cores"][li] for li in dec["layers"]])}
    return rep, arrays


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--npz", required=True, help="the per-dimension Fisher arrays and the decision (off the repo)")
    ap.add_argument("--out")
    ap.add_argument("--windows", type=int, default=64)
    ap.add_argument("--ablate-windows", type=int, default=16)
    ap.add_argument("--seq", type=int, default=512)
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--layers", type=int, default=8)
    ap.add_argument("--core", type=int, default=1024)
    ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args(argv)
    import torch
    torch.set_num_threads(a.threads)
    model = load(a.ckpt)
    rep, arrays = run(model, a.cache, a.windows, a.ablate_windows, a.seq, a.top, a.seeds, a.layers, a.core)
    rep["ckpt"] = os.path.basename(a.ckpt)
    np.savez_compressed(a.npz, **arrays)
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("loss", "decision", "ablation", "tok_vs_win_spearman")}, indent=1))
    return rep


if __name__ == "__main__":
    main()
