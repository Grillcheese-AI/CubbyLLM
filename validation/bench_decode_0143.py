"""Order 0143 CPU decode benchmark: bake-off (d=512, L=8) and base450m (d=1024, L=32) shapes.

Mirrors ``highway_decode_0107_2026-12-05.json`` and ``base_hw_decode_0108_2026-12-08.json``:
6 CPU threads, batch 1, random weights, warmup + per-token ``perf_counter`` timings under ``torch.no_grad()``.
Reports trunk/total parameter counts, total/KV state float counts, median and p90 ms/token, and ratios vs baseline.

  python validation/bench_decode_0143.py [--out validation/logs/base_v2_decode_0143_2026-12-19.json]

Wired: STANDALONE (validation).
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
sys.path.insert(0, str(ROOT))

__wiring__ = "STANDALONE"


def _count_state(obj) -> tuple[int, int]:
    """Return ``(total_floats, kv_ring_floats)`` for a decode state."""
    import torch

    total = 0
    kv = 0

    def walk(v, is_attn_tuple=False):
        nonlocal total, kv
        if torch.is_tensor(v):
            n = int(v.numel())
            total += n
            if is_attn_tuple:
                kv += n
        elif isinstance(v, tuple):
            # Attention state tuple: (k_ring, v_ring, pos, slot, live, one)
            if len(v) == 6 and torch.is_tensor(v[0]) and v[0].ndim == 4:
                walk(v[0], True)
                walk(v[1], True)
                for x in v[2:]:
                    walk(x, False)
            else:
                for x in v:
                    walk(x, False)
        elif isinstance(v, list):
            for x in v:
                walk(x, False)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x, False)

    walk(obj)
    return total, kv


def _time_steps(step_fn, warmup: int, tokens: int) -> tuple[float, float, object]:
    import torch

    state = None
    with torch.no_grad():
        for _ in range(warmup):
            _, state = step_fn(state)
        times = []
        for _ in range(tokens):
            t0 = time.perf_counter()
            _, state = step_fn(state)
            times.append((time.perf_counter() - t0) * 1000.0)
    times.sort()
    p90 = times[min(len(times) - 1, int(0.9 * len(times)))]
    return round(statistics.median(times), 4), round(p90, 4), state


def _run_arm(meta: dict, *, warmup: int, tokens: int, full_model: bool) -> dict:
    import torch
    from cubbyllm.model.build import build_model

    m = build_model(meta, torch.device("cpu"), seed=0)
    trunk_params = sum(p.numel() for p in m.backbone.parameters())
    total_params = sum(p.numel() for p in m.parameters())

    d = int(meta["D"])
    v = int(meta["vocab"])
    x_trunk = torch.randn(1, d)
    med_tr, p90_tr, st_tr = _time_steps(lambda s: m.backbone.step(x_trunk, s), warmup, tokens)
    tr_state, kv_state = _count_state(st_tr)

    out = {
        "trunk_params": int(trunk_params),
        "total_params": int(total_params),
        "state_numbers": int(tr_state),
        "kv_state_numbers": int(kv_state),
        "trunk_median_ms": med_tr,
        "trunk_p90_ms": p90_tr,
    }
    if full_model:
        x_tok = torch.randint(0, v, (1,))
        med_m, p90_m, st_m = _time_steps(lambda s: m.step(x_tok, s), warmup, tokens)
        full_state, full_kv = _count_state(st_m)
        out.update(
            model_median_ms=med_m,
            model_p90_ms=p90_m,
            state_numbers=int(full_state),
            kv_state_numbers=int(full_kv),
        )
    del m
    return out


def _with_ratios(arms: dict[str, dict], base_key: str) -> dict[str, dict]:
    base = arms[base_key]
    for name, row in arms.items():
        row["trunk_median_vs_base"] = round(row["trunk_median_ms"] / base["trunk_median_ms"] - 1.0, 4)
        row["total_params_vs_base"] = round(row["total_params"] / base["total_params"] - 1.0, 4)
        row["trunk_params_vs_base"] = round(row["trunk_params"] / base["trunk_params"] - 1.0, 4)
        row["kv_state_vs_base"] = round(row["kv_state_numbers"] / base["kv_state_numbers"] - 1.0, 4)
        if "model_median_ms" in base and "model_median_ms" in row:
            row["model_median_vs_base"] = round(row["model_median_ms"] / base["model_median_ms"] - 1.0, 4)
    return arms


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--out", default="")
    ap.add_argument("--fast", action="store_true", help="tiny smoke counts")
    a = ap.parse_args(argv)

    import torch
    torch.set_num_threads(a.threads)

    w512, t512 = (5, 10) if a.fast else (200, 400)
    w1024, t1024 = (3, 6) if a.fast else (100, 200)

    common_512 = {"D": 512, "L": 8, "vocab": 128000, "ctx": 32, "slots": 8,
                  "attn_every": 3, "window": 512, "gen_basis": 16, "gen_rank": 8}
    arms_512 = {
        "off": {**common_512, "heads": 8},
        "gqa_anchor": {**common_512, "heads": 8, "kv_heads": 2, "anchor_every": 3,
                       "anchor_window": 2048, "conv": 4, "out_gate": "silu"},
        "v2_tied": {**common_512, "heads": 8, "kv_heads": 2, "anchor_every": 3,
                    "anchor_window": 2048, "conv": 4, "out_gate": "silu",
                    "tie_embed": True, "ffn_mult": 3},
    }

    common_1024 = {"D": 1024, "L": 32, "vocab": 128000, "ctx": 32, "slots": 8,
                   "attn_every": 3, "window": 512, "gen_basis": 16, "gen_rank": 8}
    arms_1024 = {
        "base450m": {**common_1024, "heads": 4},
        "base_v2_gqa_anchor": {**common_1024, "heads": 16, "kv_heads": 4, "anchor_every": 3,
                               "anchor_window": 2048, "conv": 4, "out_gate": "silu"},
        "base_v2_tied": {**common_1024, "heads": 16, "kv_heads": 4, "anchor_every": 3,
                         "anchor_window": 2048, "conv": 4, "out_gate": "silu",
                         "tie_embed": True, "ffn_mult": 3},
    }

    res = {
        "order": "0143",
        "date": datetime.date.today().isoformat(),
        "threads": a.threads,
        "torch": torch.__version__,
        "cpu": platform.processor(),
        "note": "CPU, random weights; read arms against each other",
        "bakeoff_512": {
            "warmup": w512, "tokens": t512,
            "arms": _with_ratios({k: _run_arm(m, warmup=w512, tokens=t512, full_model=True) for k, m in arms_512.items()}, "off"),
        },
        "prod_1024": {
            "warmup": w1024, "tokens": t1024,
            "arms": _with_ratios({k: _run_arm(m, warmup=w1024, tokens=t1024, full_model=False) for k, m in arms_1024.items()}, "base450m"),
        },
    }
    for sec in ("bakeoff_512", "prod_1024"):
        print(f"== {sec} ==")
        for k, r in res[sec]["arms"].items():
            mm = f"  model {r['model_median_ms']:.2f}ms" if "model_median_ms" in r else ""
            print(f"  {k:20s} total {r['total_params']:>11,}  trunk {r['trunk_params']:>11,}  "
                  f"kv {r['kv_state_numbers']:>10,}  trunk {r['trunk_median_ms']:.2f}ms{mm}")
    if a.out:
        out = pathlib.Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
