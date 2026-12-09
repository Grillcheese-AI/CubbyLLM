"""exp_base_hw_decode_0108 -- order 0108's read at home: ``step()`` per token on the CPU, and the ops a MinGRU layer
launches, for today's base and the base on the new block, at the full shape (d 1,024, 32 layers, attention every third
layer, window 512, 4 heads).

    python validation/exp_base_hw_decode_0108.py [--tokens 600] [--warmup 600] [--threads 6]
        [--out validation/logs/base_hw_decode_0108_<date>.json]

The trunk alone (``HybridBackbone``; the embedding and the head are the same in both and cost the same), random
weights (the time does not depend on training), batch 1, ``no_grad``; the warmup fills the attention window. Per arm:
median and p90 per-token time, the aten ops one MinGRU layer's step launches (each a kernel call on the CPU) by name,
the norm reductions among them, the decode state's size, the parameters. The arms run back to back on ``--threads``
threads: read them against each other. grilly2 and the card are a later order.

Wired: STANDALONE (order 0108's measure).
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import platform
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from exp_highway_decode_0107 import count_ops, layer_step  # noqa: E402

__wiring__ = "STANDALONE"
D, L, EVERY, WINDOW, HEADS = 1024, 32, 3, 512, 4
ARMS = {"base450m": {}, "base_hw": {"highway": "both", "conv": 4, "out_gate": "silu"},
        "hw_arm3": {"conv": 4, "out_gate": "silu"}}            # the arms read: arm 3, today's norms (2026-12-08)


def _size(st) -> int:
    import torch
    if torch.is_tensor(st):
        return st.numel()
    return sum(_size(v) for v in (st.values() if isinstance(st, dict) else st) if v is not None)


def measure(block: dict, tokens: int, warmup: int) -> dict:
    import torch
    from cubbyllm.model.backbone.hybrid import HybridBackbone
    torch.manual_seed(0)
    bb = HybridBackbone(D, L, attn_every=EVERY, window=WINDOW, heads=HEADS, **block).eval()
    gru = next(i for i, a in enumerate(bb.is_attn) if not a)
    xs = torch.randn(warmup + tokens, 1, D)
    times, states = [], None
    with torch.no_grad():
        for t in range(warmup + tokens):
            t0 = time.perf_counter()
            _, states = bb.step(xs[t], states)
            if t >= warmup:
                times.append(time.perf_counter() - t0)
        ops = count_ops(lambda: layer_step(bb, gru, xs[0], states[gru]))
    times.sort()
    return {"median_ms": round(1e3 * statistics.median(times), 3), "p90_ms": round(1e3 * times[int(0.9 * len(times))], 3),
            "mingru_layer_ops": sum(ops.values()), "ops_by_name": dict(ops.most_common()),
            "norm_reductions": ops.get("mean", 0) + ops.get("rsqrt", 0),
            "state_numbers": _size(states), "mingru_state_numbers": _size(states[gru]),
            "trunk_params": sum(p.numel() for p in bb.parameters())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tokens", type=int, default=600)
    ap.add_argument("--warmup", type=int, default=600)
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--out", default=str(ROOT / "validation" / "logs" /
                                         f"base_hw_decode_0108_{datetime.date.today().isoformat()}.json"))
    a = ap.parse_args(argv)
    import torch
    torch.set_num_threads(a.threads)
    arms = {k: measure(b, a.tokens, a.warmup) for k, b in ARMS.items()}
    ref = arms["base450m"]
    for m in arms.values():
        m["median_vs_today"] = round(m["median_ms"] / ref["median_ms"] - 1, 4)
        m["params_vs_today"] = round(m["trunk_params"] / ref["trunk_params"] - 1, 5)
    rep = {"order": "0108", "date": datetime.date.today().isoformat(), "blocks": ARMS,
           "shape": {"d": D, "L": L, "attn_every": EVERY, "window": WINDOW, "heads": HEADS, "batch": 1},
           "tokens": a.tokens, "warmup": a.warmup, "threads": a.threads, "torch": torch.__version__,
           "cpu": platform.processor(), "note": "CPU, random weights, the trunk alone; read the arms against each other",
           "arms": arms}
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    for k, m in arms.items():
        print(f"{k:9s} median {m['median_ms']:.2f} ms ({m['median_vs_today']:+.1%})  p90 {m['p90_ms']:.2f}  "
              f"ops/MinGRU layer {m['mingru_layer_ops']}  norms {m['norm_reductions']}  "
              f"state {m['state_numbers']:,} ({m['mingru_state_numbers']:,} a MinGRU layer)  "
              f"trunk {m['trunk_params']:,} ({m['params_vs_today']:+.3%})")
    print("->", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
