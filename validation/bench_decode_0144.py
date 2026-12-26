"""Order 0144, item 6: the decode speed on the home card, by a stand-in until base-v2 is in grilly2.

grilly2's present ``CubbyForCausalLM`` is the 450M's model: full key-value heads, one window for every attention
layer, MinGRU without the conv or the output gate, a separate head. Built at the approved shape's and the fallback's
d, L and heads, with attention on every third layer and ``ffn_mult`` 3, on random weights, it is a stand-in:
- Its matmul weights are 4.2% over base-v2's trunk at either shape (full KV heads, no output gate). The head is the
  same 196.6M (d 1,536) or 163.8M (d 1,280) rows by d, and the layer count is the same.
- base-v2's conv taps and gate are missing.
So it is an estimate, not the size rule's figure; that comes after the port. The 450M's own config runs beside them,
on random weights too, as the same-day control against 0071's 22.35 ms.

The method is 0071's (``validation/bench_logits_hook.py``):
- greedy, batch 1, no EOS;
- a step = (t(1 + N) - t(1)) / N, so the prompt's pass cancels;
- the median over rounds, with the prompts interleaved within a round.
float32 first, then the same model quantized in place (grilly2's ``Int8WeightOnlyConfig``: every Linear, the head
included; the embedding stays float32).

  <grilly2's python> validation/bench_decode_0144.py --shape approved --out validation/logs/<name>.json

One shape a process: the card is shared, and a crash loses one shape. Each run adds its shape to ``--out``. Run it
with the card held (``cubbyllm.card_lock``). It stops between rounds, writing what it has, if ``PAUSE-CARD`` exists.
Wired: STANDALONE.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cubbyllm.ops import grilly_seats  # noqa: E402

__wiring__ = "STANDALONE"

COMMON = {"vocab_size": 128000, "vocab_real": 127996, "window": 512, "attn_every": 3}
SHAPES = {
    "approved": {"hidden_size": 1536, "num_hidden_layers": 30, "num_attention_heads": 24, "ffn_mult": 3},
    "fallback": {"hidden_size": 1280, "num_hidden_layers": 27, "num_attention_heads": 20, "ffn_mult": 3},
    "base450m": {"hidden_size": 1024, "num_hidden_layers": 32, "num_attention_heads": 4, "ffn_mult": 2,
                 "gen_layers": 32},
}
#: base-v2's counts for the shapes it stands in for (order 0144's shape and fallback, counted on build_model)
BASE_V2 = {"approved": {"total": 1_035_041_296, "non_embedding": 838_433_296, "kv_heads": 6},
           "fallback": {"total": 688_018_192, "non_embedding": 524_178_192, "kv_heads": 5}}


class Paused(Exception):
    pass


def run(g, model, prompt, n: int) -> float:
    t = time.perf_counter()
    with g.no_grad():
        model.generate(prompt, max_new_tokens=n, eos_token_id=None).tolist()
    return time.perf_counter() - t


def measure(g, model, prompts: dict, rounds: int, new: int, label: str) -> dict:
    for p in prompts.values():                                    # warm every path once (pipelines, masks)
        run(g, model, p, 4)
    steps = {k: [] for k in prompts}
    for r in range(rounds):
        if (ROOT / "PAUSE-CARD").exists():
            raise Paused(f"PAUSE-CARD after {r} rounds of {label}")
        for k, p in prompts.items():
            one, full = run(g, model, p, 1), run(g, model, p, 1 + new)
            steps[k].append((full - one) / new * 1000)
        print(f"{label} round {r + 1}: " + ", ".join(f"prompt {k} {v[-1]:.2f} ms" for k, v in steps.items()),
              flush=True)
    return {"step_ms_each_round": steps, "step_ms_median": {k: statistics.median(v) for k, v in steps.items()}}


def count(model) -> int:
    return sum(int(p.numel()) for p in model.parameters())


def header(g) -> dict:
    g2 = Path(g.__file__).resolve().parents[2]
    head = subprocess.run(["git", "-C", str(g2), "log", "-1", "--format=%h %s"], capture_output=True,
                          text=True).stdout.strip()
    return {"order": "0144", "what": "decode ms a token on the home card, grilly2's present Cubby model as a "
            "stand-in for base-v2 at the approved shape and the fallback, random weights",
            "method": "greedy, batch 1, no EOS; (t(1+N) - t(1)) / N; median over rounds, prompts interleaved; "
            "float32, then int8 weight-only in place (every Linear, the head included)",
            "stand_in": "full KV heads, one 512 window, MinGRU without conv or output gate, separate head: "
            "matmul weights 4.2% over base-v2's trunk, same head, same layer count",
            "control": "0071's 22.35 ms (the 450M's real export, prompt 32, 64 new, 2026-11-12)",
            "grilly2": head, "machine": platform.platform(), "date": time.strftime("%F %T"), "shapes": {}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shape", choices=sorted(SHAPES), required=True)
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--new", type=int, default=64)
    ap.add_argument("--prompts", default="32,1024")
    ap.add_argument("--no-int8", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    g = grilly_seats.grilly()
    from grilly.infer.models import CubbyConfig, CubbyForCausalLM
    from grilly.infer.quantization import Int8WeightOnlyConfig, quantize_
    fields = {**COMMON, **SHAPES[a.shape]}
    t = time.perf_counter()
    model = CubbyForCausalLM(CubbyConfig(**fields))
    built = time.perf_counter() - t
    vocab = fields["vocab_size"]
    prompts = {int(n): g.tensor([[(i * 7919) % vocab for i in range(int(n))]]) for n in a.prompts.split(",")}
    res = {"config": fields, "params": count(model), "build_s": round(built, 1), "new_tokens": a.new,
           "rounds": a.rounds, "prompt_tokens": sorted(prompts), "base_v2": BASE_V2.get(a.shape)}
    code = 0
    try:
        res["float32"] = measure(g, model, prompts, a.rounds, a.new, f"{a.shape} float32")
        if not a.no_int8:
            t = time.perf_counter()
            quantize_(model, Int8WeightOnlyConfig())
            res["int8_quantize_s"] = round(time.perf_counter() - t, 1)
            res["int8"] = measure(g, model, prompts, a.rounds, a.new, f"{a.shape} int8")
    except Paused as e:
        res["paused"], code = str(e), 2
    out = Path(a.out)
    doc = json.loads(out.read_text(encoding="utf-8")) if out.exists() else header(g)
    doc["shapes"][a.shape] = res
    out.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(json.dumps({a.shape: {k: res[k]["step_ms_median"] for k in ("float32", "int8") if k in res}}, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
