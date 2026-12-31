"""diag_copy_reach_0144 -- the copy probe at the repeat's distance, so it can be read against the attention's reach.

Wiring: STANDALONE (a read of a checkpoint on the CPU; nothing imports it).

Order 0144, Cowork 2026-12-31 10:10: pair's tied arm (S 2048) ended at 200M tokens with ``_copy`` 14.05, never under
ln(V); the 450M base (S 1024) went under 11.5 at 80M. ``train_base.evaluate``'s probe is a random half then the same
again, the loss read on the repeat: the token to predict sits ``S/2 - 1`` back. At S 1024 that is 511, inside every
attending layer's 512 window; at S 2048 it is 1023, inside the anchor's 2048 alone (one attending layer of four on
the d768 L12 arm). This reads one checkpoint with the probe's own construction (seed 1234, ids in [1000, 30000),
``--windows`` rows) at several S, so the distance moves and the model does not.

    python validation/diag_copy_reach_0144.py --ckpt <k0144_tied_final.pt> [--s 512 1024 2048] [--windows 8]
      [--out validation/logs/diag_copy_reach_0144_<date>.json]
"""
from __future__ import annotations

__wiring__ = "STANDALONE"

import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))


def probe(model, S: int, windows: int, lo: int = 1000, hi: int = 30000) -> dict:
    """``train_base.evaluate``'s copy probe at sequence length ``S``: the mean loss on the repeat, and on the first half
    (no copy possible there: the floor a model without copying stands at)."""
    import torch
    import torch.nn.functional as F
    g = torch.Generator().manual_seed(1234)
    half = S // 2
    a = torch.randint(lo, hi, (windows, half + 1), generator=g)
    seq = torch.cat([a[:, :half], a[:, :half + 1]], dim=1)[:, :S + 1]
    x, y = seq[:, :-1], seq[:, 1:]
    with torch.no_grad():
        logits = model.forward(x).float()
    tl = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), y.reshape(-1), reduction="none").reshape(y.shape)
    return {"S": S, "distance": half - 1, "copy": float(tl[:, half:].mean()), "first_half": float(tl[:, :half - 1].mean())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--s", type=int, nargs="+", default=[512, 1024, 2048])
    ap.add_argument("--windows", type=int, default=8)
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    import torch
    torch.set_num_threads(min(6, os.cpu_count() or 1))
    from cubbyllm.model.build import build_model
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    meta = ck["meta"]
    model = build_model(meta, torch.device("cpu"))
    params = getattr(model, "full_params", None) or list(model.parameters())
    if len(params) != len(ck["params"]):
        raise SystemExit(f"{len(ck['params'])} tensors in the checkpoint, {len(params)} in the model")
    with torch.no_grad():
        for p, s in zip(params, ck["params"]):
            p.copy_(s)
        for p, s in zip(model.context_source.parameters(), ck.get("router", [])):
            p.copy_(s)
    getattr(model, "eval", lambda: None)()           # CubbyModel is not an nn.Module (no dropout to turn off)
    rows = []
    for S in a.s:
        t0 = time.time()
        r = probe(model, S, a.windows)
        r["seconds"] = round(time.time() - t0, 1)
        rows.append(r)
        print(json.dumps(r), flush=True)
    keys = ("D", "L", "heads", "kv_heads", "window", "attn_every", "anchor_every", "anchor_window", "tie_embed", "conv",
            "ffn_mult", "out_gate")                    # "tied" is an older key, False in every base; tie_embed is the tie
    out = {"ckpt": os.path.basename(a.ckpt), "step": ck.get("step"), "meta": {k: meta.get(k) for k in keys if k in meta},
           "ln_vocab": math.log(int(meta.get("vocab", 128000))), "ln_probe_ids": math.log(29000), "windows": a.windows,
           "rows": rows}
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
