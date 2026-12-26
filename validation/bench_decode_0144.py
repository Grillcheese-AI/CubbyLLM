"""Order 0144, item 6: the decode speed on the home card, by a stand-in until base-v2 is in grilly2.

grilly2's present ``CubbyForCausalLM`` is the 450M's model: full key-value heads, one window for every attention
layer, MinGRU without the conv or the output gate, a separate head. Built at the approved shape's and the fallback's
d, L and heads, with attention on every third layer and ``ffn_mult`` 3, on random weights, it is a stand-in:
- Its matmul weights are 4.2% over base-v2's trunk at either shape (full KV heads, no output gate). The head is the
  same 196.6M (d 1,536) or 163.8M (d 1,280) rows by d, and the layer count is the same.
- base-v2's conv taps and gate are missing.
So it is an estimate, not the size rule's figure; that comes after the port. The 450M's own config runs beside them,
on random weights too, as the same-day control against 0071's 22.35 ms.

Once grilly2 has base-v2 (the port, on grilly2's local branch ``code-a/0144-base-v2``, run with its ``python`` on
``PYTHONPATH``), the ``approved_v2`` and ``fallback_v2`` shapes build base-v2 itself, with GQA, the anchors at 2,048
and 0108's MinGRU. Those are the size rule's figures, read against Cowork's line in 0144 (``77e733c8``). Each
shape's ``kind`` in the log says which it is: ``stand-in``, ``control`` or ``base-v2 (the port)``.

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
#: gen_layers: the generator's layer table has a row a layer, as build_model makes it (only row 0 is read, so the
#: timing is the same without; the logs of 2026-12-25 left it at 1 and counted 29 x 256 fewer for the 1B)
SHAPES = {
    "approved": {"hidden_size": 1536, "num_hidden_layers": 30, "num_attention_heads": 24, "ffn_mult": 3,
                 "gen_layers": 30},
    "fallback": {"hidden_size": 1280, "num_hidden_layers": 27, "num_attention_heads": 20, "ffn_mult": 3,
                 "gen_layers": 27},
    "base450m": {"hidden_size": 1024, "num_hidden_layers": 32, "num_attention_heads": 4, "ffn_mult": 2,
                 "gen_layers": 32},
}
#: base-v2 itself, once grilly2 has it (the port, grilly2's ``code-a/0144-base-v2``): GQA, the three anchors at
#: 2,048, 0108's MinGRU (conv 4, the SiLU gate, the SwiGLU trimmed by d/3 on those layers); the head separate here
#: (the export writes the tied table as lm_head), so the matmuls are base-v2's exactly
V2 = {"anchor_every": 3, "anchor_window": 2048, "conv": 4, "out_gate": "silu", "ffn_mult": 3}
SHAPES["approved_v2"] = {**SHAPES["approved"], **V2, "num_key_value_heads": 6, "ffn_hidden_mingru": 4096}
SHAPES["fallback_v2"] = {**SHAPES["fallback"], **V2, "num_key_value_heads": 5, "ffn_hidden_mingru": 3413}
#: base-v2's counts for the shapes it stands in for (order 0144's shape and fallback, counted on build_model)
BASE_V2 = {"approved": {"total": 1_035_041_296, "non_embedding": 838_433_296, "kv_heads": 6},
           "fallback": {"total": 688_018_192, "non_embedding": 524_178_192, "kv_heads": 5}}
BASE_V2["approved_v2"], BASE_V2["fallback_v2"] = BASE_V2["approved"], BASE_V2["fallback"]


def kind(shape: str) -> str:
    return "control" if shape == "base450m" else "base-v2 (the port)" if shape.endswith("_v2") else "stand-in"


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
        if __import__("cubbyllm.card_lock", fromlist=["pause_path"]).pause_path(ROOT).exists():   # master's, from a worktree
            raise Paused(f"PAUSE-CARD after {r} rounds of {label}")
        for k, p in prompts.items():
            one, full = run(g, model, p, 1), run(g, model, p, 1 + new)
            steps[k].append((full - one) / new * 1000)
        print(f"{label} round {r + 1}: " + ", ".join(f"prompt {k} {v[-1]:.2f} ms" for k, v in steps.items()),
              flush=True)
    return {"step_ms_each_round": steps, "step_ms_median": {k: statistics.median(v) for k, v in steps.items()}}


def count(model) -> int:
    return sum(int(p.numel()) for p in model.parameters())


STAND_IN = ("the stand-in shapes: full KV heads, one 512 window, MinGRU without conv or output gate, separate "
            "head: matmul weights 4.2% over base-v2's trunk, same head, same layer count")


def describe(doc: dict) -> None:
    """``what`` and ``stand_in`` from the kinds the log holds, rewritten at each write, so they don't depend on
    which shape ran first (the 21:15 read's header named the stand-in because the control ran first)."""
    kinds = {r.get("kind", "stand-in") for r in doc["shapes"].values()}
    built = [w for k, w in (("base-v2 (the port)", "base-v2 in grilly2 (the port)"),
                            ("stand-in", "grilly2's present Cubby model as a stand-in for base-v2")) if k in kinds]
    doc["what"] = ("decode ms a token on the home card, random weights: " + " and ".join(built)
                   + " at the approved shape and the fallback, the 450M's shape as the control" if built else
                   "decode ms a token on the home card, random weights: the 450M's shape alone (the control)")
    if "stand-in" in kinds:
        doc["stand_in"] = STAND_IN
    else:
        doc.pop("stand_in", None)


def header(g) -> dict:
    g2 = Path(g.__file__).resolve().parents[2]
    head = subprocess.run(["git", "-C", str(g2), "log", "-1", "--format=%h %s"], capture_output=True,
                          text=True).stdout.strip()
    return {"order": "0144", "what": "",
            "method": "greedy, batch 1, no EOS; (t(1+N) - t(1)) / N; median over rounds, prompts interleaved; "
            "float32, then int8 weight-only in place (every Linear, the head included)",
            "line": "Cowork, 0144 (77e733c8): the approved 1B, float32, batch 1, prompt 1,024, at most 1.5 times "
            "the 450M's on the same day; int8 meeting it makes int8 the serving path",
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
    res = {"kind": kind(a.shape), "config": fields, "params": count(model), "build_s": round(built, 1), "new_tokens": a.new,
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
    describe(doc)
    out.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(json.dumps({a.shape: {k: res[k]["step_ms_median"] for k in ("float32", "int8") if k in res}}, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main())
