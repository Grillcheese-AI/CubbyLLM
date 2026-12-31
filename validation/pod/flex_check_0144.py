"""Flex attention against the reference attention, on the box's card (order 0144; Cowork 2026-12-31 06:26, 0161's
ruling 11: "the same inputs through both, the largest difference in the values and in the loss, at the approved shape
and S 2,048 if the reference fits for one forward pass at micro 1; if it doesn't, at the largest S where both fit,
and say which"). Nick, 06:2x: "with flex attention is the way I think"; no trunk is planned on flex before this is read.

One model of the shape the environment names (train_base's own ``CB_*`` reading, as every arm), seed 0, in eval mode;
one batch of tokens drawn with a fixed seed; one forward pass under bf16 autocast (the trainer's) with flex
(``CB_NO_FLEX=0``) and one with the reference (``CB_NO_FLEX=1``, the masked SDPA): both read the flag per call, so
the weights and the inputs are the same objects. Every attention layer's output is caught by a hook, and every call to
flex is counted, so the record shows that the flex pass ran flex and the reference pass never did. Written: each
layer's largest absolute difference and the reference's largest value; the logits'; the loss of each and their
difference; the S it ran at and every S that did not fit. No line passes or fails it here: the numbers are Cowork's
to read. Run by ``kit_0144_flex`` as the kit's ``flex`` phase; ``--out`` is its JSON.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                 # validation/: train_base
SIZES = (2048, 1024, 512)


def _diff(a, b) -> dict:
    d = (a - b).abs()
    ref = b.abs().max().item()
    return {"max_abs": d.max().item(), "mean_abs": d.mean().item(), "ref_max_abs": ref,
            "rel": d.max().item() / ref if ref else None}


def one_pass(torch, model, tokens, flex: bool, hb, mixers) -> tuple:
    """(logits, loss, {layer: output}, flex calls) of one forward with flex on or off."""
    import torch.nn.functional as F
    os.environ["CB_NO_FLEX"] = "0" if flex else "1"
    outs, calls, real = {}, [0], hb.flex_attention

    def counted(*a, **k):
        calls[0] += 1
        return real(*a, **k)

    hooks = [m.register_forward_hook(lambda _m, _i, o, k=k: outs.__setitem__(k, o.detach().float())) for k, m in mixers]
    hb.flex_attention = counted
    try:
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
            logits = model.forward(tokens)
        v = logits.shape[-1]
        loss = F.cross_entropy(logits[:, :-1].float().reshape(-1, v), tokens[:, 1:].reshape(-1)).item()
    finally:
        hb.flex_attention = real
        for h in hooks:
            h.remove()
    return logits.float(), loss, outs, calls[0]


def check(S: int, seed: int = 0) -> dict:
    import torch
    import train_base as TB
    from cubbyllm.model.backbone import hybrid as hb
    from cubbyllm.model.backbone.gqa_attn import GQAAttnMixer
    if not torch.cuda.is_available() or hb.flex_attention is None:
        raise SystemExit("no CUDA card or no flex_attention in this torch: nothing to compare")
    dev = torch.device("cuda")
    _, _, v, vp = TB.vocab_sizes()
    meta = TB.arch_meta(v, vp)
    model = TB.build_model(meta, dev, seed)               # a CubbyModel: its attention is in the backbone
    model.backbone.eval()
    mixers = [(n, m) for n, m in model.backbone.named_modules() if isinstance(m, (GQAAttnMixer, hb._WindowedAttnMixer))]
    g = torch.Generator(device="cpu").manual_seed(seed + 1)
    tokens = torch.randint(0, v, (1, S), generator=g).to(dev)
    lf, loss_f, of, calls_f = one_pass(torch, model, tokens, True, hb, mixers)
    lr, loss_r, orf, calls_r = one_pass(torch, model, tokens, False, hb, mixers)
    layers = [dict(layer=k, **_diff(of[k], orf[k])) for k in orf if k in of]
    worst = max(layers, key=lambda r: r["max_abs"]) if layers else None
    return {"S": S, "micro": 1, "seed": seed, "dtype": "bf16 autocast", "D": meta["D"], "L": meta["L"],
            "heads": meta["heads"], "kv_heads": meta.get("kv_heads"), "window": meta["window"],
            "flex_calls": calls_f, "reference_flex_calls": calls_r, "attention_layers": len(layers),
            "layers": layers, "attn_max_abs": worst["max_abs"] if worst else None, "attn_worst_layer": worst["layer"] if worst else None,
            "attn_rel": worst["rel"] if worst else None, "logits": _diff(lf, lr),
            "loss_flex": loss_f, "loss_reference": loss_r, "loss_diff": abs(loss_f - loss_r),
            "finite": all(math.isfinite(x) for x in (loss_f, loss_r)) and bool(torch.isfinite(lf).all() and torch.isfinite(lr).all()),
            "card": torch.cuda.get_device_name(), "torch": torch.__version__}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--sizes", default=",".join(map(str, SIZES)), help="the S to try, the largest first")
    a = ap.parse_args(argv)
    import torch
    t0, tried = time.time(), []
    for S in (int(s) for s in a.sizes.split(",")):
        try:
            rec = check(S)
        except torch.cuda.OutOfMemoryError as e:            # the reference's S x S mask at micro 1: the next S down
            tried.append({"S": S, "oom": str(e).splitlines()[0][:200]})
            torch.cuda.empty_cache()
            continue
        rec.update(did_not_fit=tried, seconds=round(time.time() - t0, 1))
        json.dump(rec, open(a.out, "w", encoding="utf-8"), indent=1)
        print(json.dumps({k: rec[k] for k in ("S", "flex_calls", "reference_flex_calls", "attn_max_abs", "attn_rel",
                                              "loss_flex", "loss_reference", "loss_diff", "finite")}), flush=True)
        return 0
    json.dump({"did_not_fit": tried, "seconds": round(time.time() - t0, 1)}, open(a.out, "w", encoding="utf-8"), indent=1)
    print(f"no S of {a.sizes} fit both passes at micro 1", flush=True)
    return 3


if __name__ == "__main__":
    sys.exit(main())


__wiring__ = "STANDALONE"
