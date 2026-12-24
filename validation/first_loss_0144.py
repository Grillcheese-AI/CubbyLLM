"""Order 0144, guard 2a: the first loss on untrained weights, against ln(V), for the tied arm and the separate-tables
arm, at the pilot's shape (d 512, L 8), the approved shape (d 1,536, L 30) and the fallback (d 1,280, L 27).

One forward on the CPU per arm, never the card: ``CB_NO_GRILLY=1`` keeps grilly out (``cubbyllm/ops/vsa.py``), and an
import blocker records any attempt, so a run that would have touched the card says so. The inputs are uniform random
ids and the targets the next ids of the same sequence, so the loss measures the logits alone. Besides the loss it
reports what traces the cause: how often the top logit is the input token itself, that token's mean logit, and the
spread of the other logits.

    python validation/first_loss_0144.py [--shapes pilot,approved,fallback] [--arms tied,untied] [--S 512] [--out ...]

Wired: NOT_WIRED (a probe; reads ``cubbyllm.model.build``).
"""
from __future__ import annotations

import argparse
import importlib.abc
import json
import math
import os
import pathlib
import sys
import time

os.environ["CB_NO_GRILLY"] = "1"
ATTEMPTS: list[str] = []


class _NoGrilly(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == "grilly" or name.startswith("grilly."):
            ATTEMPTS.append(name)
            raise ImportError(f"{name}: blocked (guard 2a runs on the CPU only)")
        return None


sys.meta_path.insert(0, _NoGrilly())
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

__wiring__ = "NOT_WIRED"

VOCAB_REAL, VOCAB = 127_996, 128_000
SHAPES = {"pilot": (512, 8, 8, 2), "approved": (1536, 30, 24, 6), "fallback": (1280, 27, 20, 5)}


def meta_for(shape: str, tied: bool) -> dict:
    d, n_layers, heads, kv = SHAPES[shape]
    meta = {"kind": "cubby_base", "D": d, "L": n_layers, "heads": heads, "window": 512, "attn_every": 3, "ctx": 32,
            "slots": 8, "gen_basis": 16, "gen_rank": 8, "vocab": VOCAB, "vocab_real": VOCAB_REAL, "mem_every": 0,
            "tied": False, "causal_ctx": True, "ffn_mult": 3, "conv": 4, "out_gate": "silu", "kv_heads": kv,
            "anchor_every": 3, "anchor_window": 2048}
    if tied:
        meta["tie_embed"] = True
    return meta


def rss_gib() -> float:
    try:
        import psutil
        m = psutil.Process().memory_info()
        return round(getattr(m, "private", m.rss) / 2**30, 2)
    except Exception:
        return float("nan")


def first_loss(shape: str, tied: bool, S: int, seed: int = 0) -> dict:
    import torch
    import torch.nn.functional as F
    from cubbyllm.model.build import build_model
    t0 = time.time()
    model = build_model(meta_for(shape, tied), torch.device("cpu"), seed=seed)
    n_params = sum(p.numel() for p in {id(p): p for p in model.parameters()}.values())
    g = torch.Generator().manual_seed(1234 + seed)
    ids = torch.randint(0, VOCAB_REAL, (1, S + 1), generator=g)
    x, y = ids[:, :-1], ids[:, 1:]
    with torch.no_grad():
        logits = model.forward(x).float()[0]                       # (S, V)
        loss = float(F.cross_entropy(logits, y[0]))
        self_logit = logits.gather(1, x[0].unsqueeze(1)).squeeze(1)
        top_is_self = float((logits.argmax(1) == x[0]).float().mean())
        others = logits.clone()
        others.scatter_(1, x[0].unsqueeze(1), float("nan"))
        spread = float(torch.nanmean((others - torch.nanmean(others, 1, keepdim=True)) ** 2, 1).sqrt().mean())
        e = model.embedding.core.weight
        row_norm = float(e.norm(dim=1).mean())
    ln_v = math.log(VOCAB)
    return {"shape": shape, "arm": "tied" if tied else "untied", "d": SHAPES[shape][0], "L": SHAPES[shape][1],
            "params": n_params, "S": S, "loss": round(loss, 4), "ln_V": round(ln_v, 4),
            "gap": round(loss - ln_v, 4), "within_0_5": abs(loss - ln_v) <= 0.5,
            "top_is_input_token": round(top_is_self, 4), "input_token_logit_mean": round(float(self_logit.mean()), 3),
            "other_logits_spread": round(spread, 4), "embedding_row_norm": round(row_norm, 3),
            "head_temperature": float(getattr(model.head, "temperature", 1.0)), "private_gib_after": rss_gib(),
            "seconds": round(time.time() - t0, 1)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shapes", default="pilot,approved,fallback")
    ap.add_argument("--arms", default="tied,untied")
    ap.add_argument("--S", type=int, default=512)
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    import torch
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "6")))
    rows = []
    for shape in a.shapes.split(","):               # at most 6.6 GiB (the 1B arms) and off the card: no lock needed
        for arm in a.arms.split(","):
            r = first_loss(shape, arm == "tied", a.S)
            rows.append(r)
            print(json.dumps(r), flush=True)
    rec = {"order": "0144", "guard": "2a", "rows": rows, "grilly_import_attempts": ATTEMPTS,
           "grilly_loaded": any(m == "grilly" or m.startswith("grilly.") for m in sys.modules),
           "torch": __import__("torch").__version__, "threads": torch.get_num_threads()}
    print("grilly import attempts:", ATTEMPTS or "none", "| loaded:", rec["grilly_loaded"])
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
