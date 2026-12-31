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

``--grad`` (Cowork 2026-12-31 07:14, for the ``trunk_step`` phase): the gradients instead. The model in train mode, one
backward pass of the same batch's loss with flex and one with the reference; for each layer (the backbone's
``layers.N``, and the embedding and the rest as their own groups) the largest absolute difference of any of its
gradients, beside that layer's largest reference gradient; and both passes' gradient norms. The S falls back the same
way.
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


def _group(name: str) -> str:
    parts = name.split(".")
    return ".".join(parts[:2]) if len(parts) > 1 and parts[1].isdigit() else parts[0]


def grad_pass(torch, model, named, tokens, flex: bool, hb) -> tuple:
    """(loss, {param name: its gradient, on the CPU}, flex calls) of one forward and backward with flex on or off."""
    import torch.nn.functional as F
    os.environ["CB_NO_FLEX"] = "0" if flex else "1"
    calls, real = [0], hb.flex_attention

    def counted(*a, **k):
        calls[0] += 1
        return real(*a, **k)

    for _n, q in named:
        q.grad = None
    hb.flex_attention = counted
    try:
        with torch.autocast("cuda", dtype=torch.bfloat16):
            logits = model.forward(tokens)
        v = logits.shape[-1]
        loss = F.cross_entropy(logits[:, :-1].float().reshape(-1, v), tokens[:, 1:].reshape(-1))
        loss.backward()
    finally:
        hb.flex_attention = real
    grads = {n: q.grad.detach().float().cpu() for n, q in named if q.grad is not None}
    for _n, q in named:
        q.grad = None
    return loss.item(), grads, calls[0]


def grad_check(S: int, seed: int = 0) -> dict:
    import torch
    import train_base as TB
    from cubbyllm.model.backbone import hybrid as hb
    if not torch.cuda.is_available() or hb.flex_attention is None:
        raise SystemExit("no CUDA card or no flex_attention in this torch: nothing to compare")
    dev = torch.device("cuda")
    _, _, v, vp = TB.vocab_sizes()
    meta = TB.arch_meta(v, vp)
    model = TB.build_model(meta, dev, seed)
    model.backbone.train()
    named = [(f"embedding.{n}", q) for n, q in model.embedding.named_parameters() if q.requires_grad]
    named += [(n, q) for n, q in model.backbone.named_parameters() if q.requires_grad]
    g = torch.Generator(device="cpu").manual_seed(seed + 1)
    tokens = torch.randint(0, v, (1, S), generator=g).to(dev)
    loss_f, gf, calls_f = grad_pass(torch, model, named, tokens, True, hb)
    loss_r, gr, calls_r = grad_pass(torch, model, named, tokens, False, hb)
    groups: dict = {}
    for n in gr:
        if n not in gf:
            continue
        d = (gf[n] - gr[n]).abs().max().item()
        ref = gr[n].abs().max().item()
        r = groups.setdefault(_group(n), {"layer": _group(n), "max_abs": 0.0, "ref_max_abs": 0.0, "worst_param": ""})
        if d > r["max_abs"]:
            r["max_abs"], r["worst_param"] = d, n
        r["ref_max_abs"] = max(r["ref_max_abs"], ref)
    layers = [dict(r, rel=r["max_abs"] / r["ref_max_abs"] if r["ref_max_abs"] else None) for r in groups.values()]
    worst = max(layers, key=lambda r: r["rel"] or 0.0) if layers else None
    norm = lambda gs: math.sqrt(sum(float(x.pow(2).sum()) for x in gs.values()))
    gn_f, gn_r = norm(gf), norm(gr)
    return {"S": S, "micro": 1, "seed": seed, "dtype": "bf16 autocast", "mode": "train", "D": meta["D"], "L": meta["L"],
            "flex_calls": calls_f, "reference_flex_calls": calls_r, "params_compared": len(gr), "layers": layers,
            "grad_worst_layer": worst["layer"] if worst else None, "grad_worst_rel": worst["rel"] if worst else None,
            "grad_worst_max_abs": worst["max_abs"] if worst else None,
            "grad_max_abs": max((r["max_abs"] for r in layers), default=None),
            "gnorm_flex": gn_f, "gnorm_reference": gn_r, "gnorm_rel_diff": abs(gn_f - gn_r) / gn_r if gn_r else None,
            "loss_flex": loss_f, "loss_reference": loss_r, "loss_diff": abs(loss_f - loss_r),
            "finite": all(math.isfinite(x) for x in (loss_f, loss_r, gn_f, gn_r)),
            "card": torch.cuda.get_device_name(), "torch": torch.__version__}


SHOWN = {False: ("S", "flex_calls", "reference_flex_calls", "attn_max_abs", "attn_rel", "loss_flex", "loss_reference",
                 "loss_diff", "finite"),
         True: ("S", "flex_calls", "reference_flex_calls", "grad_worst_layer", "grad_worst_rel", "grad_max_abs",
                "gnorm_flex", "gnorm_reference", "loss_diff", "finite")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--sizes", default=",".join(map(str, SIZES)), help="the S to try, the largest first")
    ap.add_argument("--grad", action="store_true", help="the gradients of one backward pass, not the forward's values")
    a = ap.parse_args(argv)
    import torch
    t0, tried = time.time(), []
    for S in (int(s) for s in a.sizes.split(",")):
        try:
            rec = grad_check(S) if a.grad else check(S)
        except torch.cuda.OutOfMemoryError as e:            # the reference's S x S mask at micro 1: the next S down
            tried.append({"S": S, "oom": str(e).splitlines()[0][:200]})
            torch.cuda.empty_cache()
            continue
        rec.update(did_not_fit=tried, seconds=round(time.time() - t0, 1))
        json.dump(rec, open(a.out, "w", encoding="utf-8"), indent=1)
        print(json.dumps({k: rec[k] for k in SHOWN[a.grad]}), flush=True)
        return 0
    json.dump({"did_not_fit": tried, "seconds": round(time.time() - t0, 1)}, open(a.out, "w", encoding="utf-8"), indent=1)
    print(f"no S of {a.sizes} fit both passes at micro 1", flush=True)
    return 3


if __name__ == "__main__":
    sys.exit(main())


__wiring__ = "STANDALONE"
