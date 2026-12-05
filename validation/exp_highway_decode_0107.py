"""exp_highway_decode_0107 -- order 0107, step 5: each arm's decode at home, on the CPU, at H-D4's shape.

    python validation/exp_highway_decode_0107.py [--tokens 1000] [--warmup 100] [--threads 6]
        [--out validation/logs/highway_decode_0107_<date>.json]

For ``highway`` in off, mixer, both: the backbone at d=512, L=8, attention every 3rd layer, window 512, 8 heads
(random weights: the time does not depend on training), ``step()`` at batch 1 under ``no_grad``:
- the median and p90 of ``--tokens`` per-token times after ``--warmup`` tokens (the window fills past 512 on the way);
- the ops one MinGRU layer's step launches (aten ops counted by a dispatch mode: on the CPU each is a kernel call),
  by name, and the norm reductions among them;
- the backbone's parameters, and SwiGLU's hidden width on the MinGRU layers (the trim).
The arms run back to back on ``--threads`` threads; read them against each other. Not the card's time.

Wired: STANDALONE (order 0107's measure).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import pathlib
import platform
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

__wiring__ = "STANDALONE"
D, L, EVERY, WINDOW, HEADS = 512, 8, 3, 512, 8


def count_ops(fn) -> collections.Counter:
    from torch.utils._python_dispatch import TorchDispatchMode

    class Count(TorchDispatchMode):
        def __init__(self):
            super().__init__()
            self.n = collections.Counter()

        def __torch_dispatch__(self, func, types, args=(), kwargs=None):
            self.n[str(func.overloadpacket.__name__)] += 1
            return func(*args, **(kwargs or {}))

    with Count() as c:
        fn()
    return c.n


def layer_step(bb, i, x, state):
    h, s = bb.mix[i].step(bb.n1[i](x), state)
    x = x + h
    return x + bb.ffn[i](bb.n2[i](x)), s


def measure(mode: str, tokens: int, warmup: int) -> dict:
    import torch
    from cubbyllm.model.backbone.hybrid import HybridBackbone
    torch.manual_seed(0)
    bb = HybridBackbone(D, L, attn_every=EVERY, window=WINDOW, heads=HEADS, highway=mode).eval()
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
    return {"median_ms": round(1e3 * statistics.median(times), 4), "p90_ms": round(1e3 * times[int(0.9 * len(times))], 4),
            "minigru_layer_ops": sum(ops.values()), "ops_by_name": dict(ops.most_common()),
            "norm_reductions": ops.get("mean", 0) + ops.get("rsqrt", 0),
            "params": sum(p.numel() for p in bb.parameters()),
            "ffn_hidden_on_mingru_layers": bb.ffn[gru].o.in_features if hasattr(bb.ffn[gru], "o")
            else bb.ffn[gru].ffn.o.in_features}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--tokens", type=int, default=1000)
    ap.add_argument("--warmup", type=int, default=100)
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--out", default=str(ROOT / "validation" / "logs" /
                                         f"highway_decode_0107_{datetime.date.today().isoformat()}.json"))
    a = ap.parse_args(argv)
    import torch
    torch.set_num_threads(a.threads)
    arms = {mode: measure(mode, a.tokens, a.warmup) for mode in ("off", "mixer", "both")}
    base = arms["off"]["params"]
    for m in arms.values():
        m["params_vs_off"] = round(m["params"] / base - 1, 5)
        m["median_vs_off"] = round(m["median_ms"] / arms["off"]["median_ms"] - 1, 4)
    rep = {"order": "0107", "date": datetime.date.today().isoformat(),
           "shape": {"d": D, "L": L, "attn_every": EVERY, "window": WINDOW, "heads": HEADS, "batch": 1},
           "tokens": a.tokens, "warmup": a.warmup, "threads": a.threads, "torch": torch.__version__,
           "cpu": platform.processor(), "note": "CPU, random weights; the other session's load was not checked, so read the arms against each other, not as absolute times",
           "arms": arms}
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    for k, m in arms.items():
        print(f"{k:6s} median {m['median_ms']:.3f} ms ({m['median_vs_off']:+.1%})  p90 {m['p90_ms']:.3f}  "
              f"ops/MinGRU layer {m['minigru_layer_ops']:3d}  norms {m['norm_reductions']}  "
              f"params {m['params']:,} ({m['params_vs_off']:+.3%})  ffn hidden {m['ffn_hidden_on_mingru_layers']}")
    print("->", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
