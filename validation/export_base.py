"""Export a trained base (``train_base.py``'s checkpoint or final export) to
the form grilly2's native model loads: ``config.json`` + ``model.safetensors``
under ``grilly.infer.models.CubbyForCausalLM``'s parameter names.

Why an export rather than grilly2 reading the checkpoint: the checkpoint is a
pickle of this repo's classes and a flat parameter list, and grilly2 must load
a model with nothing of CubbyLLM installed. The names are mapped by walking
the rebuilt torch model's own modules, never by list position, so two
same-shaped tensors (MinGRU's three D x D projections, the two norms of a
layer) cannot be swapped silently.

    python validation/export_base.py --ckpt <base450m_final.pt> --out <dir>

Needs torch and ``safetensors`` (grilly2's environment has both). Writes
float32, as trained weights are held.

A base with episodic memory (``mem_every > 0``: the grown runs, H-E20)
exports each memory layer as ``memory_norm.weight`` and
``memory.{q,k,v,o}.weight`` and the ``mem_every`` / ``mem_topk`` /
``mem_key`` / ``mem_capacity`` config fields; grilly2's ``CubbyMemory``
(``grilly/infer/models/cubby.py``) carries the read and the per-stream
store, so such a base serves through the same path as the 450M.

A base with the spatial link (``meta["spatial"]``, order 0052 A) exports it BESIDE the trunk, in
``spatial.json`` (the link's meta, ``d`` and ``dims``) and ``spatial.safetensors`` (its phases, the
read's norm, query, gate and output, and the copy's gate, tau and beta), read by
``cubbyllm.model.spatial_decode.SpatialDecode``. ``config.json`` and ``model.safetensors`` hold the
trunk alone, exactly as without a link: grilly2's loader refuses a tensor it does not know, so the
link never enters its file, and an export without a link is unchanged.

A base on the highway block (``meta["highway"]``, orders 0107 and 0108) exports each gated MinGRU layer's one
(d, 4d) projection as ``mixer.highway.{weight,bias}`` (rows: gate, value, retention, the highway gate o; with
``out_gate`` silu (d, 5d): gate, value, retention, s, o), its conv (``conv`` 4) as ``mixer.conv.weight`` (d, 4, the
current token's tap last), with no
``mixer_norm`` (the gate replaces it); under ``both`` the SwiGLU's own gate is ``ffn.highway_gate.{weight,bias}``,
with no ``ffn_norm``. ``config.json`` gains ``highway`` and ``ffn_hidden_mingru`` (the trimmed SwiGLU width on those
layers), and ``conv`` / ``out_gate`` when set. With ``highway`` off and the conv or the output gate (0108's arm 3)
the layer keeps both norms (``mixer_norm``, ``ffn_norm``) and its projection has no o rows (g, v, retention[, s]);
``config.json`` then says ``highway`` off with ``conv`` / ``out_gate``. grilly2 reads that form, base-v2's (order 0144's
port, grilly2's branch ``code-a/0144-base-v2``); the gated highway's o rows it does not, and its loader refuses
those names rather than misreading them. Without ``highway`` the export is unchanged.

base-v2 (order 0144) adds three things, each absent from the config at its default so an older export is unchanged:
- grouped-query attention: ``mixer.qkv.weight`` keeps its name, its rows the queries then the keys and values at
  ``num_key_value_heads`` heads;
- the anchors: every ``anchor_every``-th attention layer attends over ``anchor_window`` tokens, the rest over
  ``window``;
- the tied head: ``lm_head.weight`` is the embedding's table times the head's 1/sqrt(d), the scale folded in so
  the head stays a plain linear projection.

A run with order 0146's qFHRR head (``meta["qfhrr"]``) saved the head's tensors after the trunk's. The head is that
order's read, not the text path grilly2 serves, so the export carries the trunk alone: its tensors load by position,
every shape checked, and ``config.json``'s ``source`` says how many tensors were left out (``load_trunk``).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import torch  # noqa: E402

from train_base import build_model, load_base, params_of  # noqa: E402


def load_trunk(path: str):
    """(the checkpoint's trunk as a CubbyModel on the CPU, what was left out or None). A checkpoint without 0146's
    head goes through ``load_base`` unchanged; with it (the head's tensors last, as ``model.parameters()`` yields
    them), the trunk's tensors load by position and every shape must match."""
    ck = torch.load(path, map_location="cpu", weights_only=False)
    if "qfhrr" not in ck["meta"]:
        del ck                     # a grown 1.8B checkpoint is 7 GB; don't hold it twice
        return load_base(path, "cpu"), None
    model = build_model(ck["meta"], torch.device("cpu"))
    trunk, saved = params_of(model), ck["params"]
    head = saved[len(trunk):]
    if not head or any(p.shape != s.shape for p, s in zip(trunk, saved)):
        raise SystemExit(f"checkpoint {path}: its first {len(trunk)} tensors are not this trunk's, or no head follows")
    with torch.no_grad():
        for p, s in zip(trunk, saved):
            p.copy_(s)
        for p, s in zip(model.context_source.parameters(), ck["router"]):
            p.copy_(s)
    return model, {"qfhrr_head": {"tensors": len(head), "parameters": int(sum(t.numel() for t in head)),
                                  "why": "order 0146's read, not the text path grilly2 serves"}}


def named_tensors(model) -> dict:
    """grilly2's name -> tensor, from the torch model's modules."""
    out = {}
    bb, gen, router = model.backbone, model.memory.generator, model.context_source
    out["model.embed_tokens.weight"] = model.embedding.core.weight
    for i in range(len(bb.mix)):
        pre = f"model.layers.{i}."
        if hasattr(bb.n1[i], "w"):                                       # a highway layer has no pre-norm
            out[pre + "mixer_norm.weight"] = bb.n1[i].w
        mix = bb.mix[i]
        if bb.is_attn[i]:
            out[pre + "mixer.qkv.weight"] = mix.qkv.weight
            out[pre + "mixer.o_proj.weight"] = mix.o.weight
        elif hasattr(mix, "proj"):                                       # the highway mixer (orders 0107, 0108)
            out[pre + "mixer.highway.weight"], out[pre + "mixer.highway.bias"] = mix.proj.weight, mix.proj.bias
            if getattr(mix, "k", 0):
                out[pre + "mixer.conv.weight"] = mix.conv
        else:
            for mine, theirs in (("gate", mix.proj_g), ("value", mix.proj_v), ("decay", mix.proj_d)):
                out[pre + f"mixer.{mine}.weight"] = theirs.weight
                out[pre + f"mixer.{mine}.bias"] = theirs.bias
        if getattr(bb, "is_mem", None) and bb.is_mem[i]:               # episodic memory (grown bases)
            out[pre + "memory_norm.weight"] = bb.mem_n[i].w
            for p in "qkvo":
                out[pre + f"memory.{p}.weight"] = getattr(bb.mem[i], p).weight
        ffn = bb.ffn[i]
        if hasattr(bb.n2[i], "w"):
            out[pre + "ffn_norm.weight"] = bb.n2[i].w
        if hasattr(ffn, "gate"):                                         # highway "both": the SwiGLU's own gate
            out[pre + "ffn.highway_gate.weight"], out[pre + "ffn.highway_gate.bias"] = ffn.gate.weight, ffn.gate.bias
            ffn = ffn.ffn
        out[pre + "ffn.gate_proj.weight"] = ffn.g.weight
        out[pre + "ffn.up_proj.weight"] = ffn.u.weight
        out[pre + "ffn.down_proj.weight"] = ffn.o.weight
    r = "model.router."
    out[r + "proj.weight"], out[r + "proj.bias"] = router.router[0].weight, router.router[0].bias
    out[r + "out.weight"], out[r + "out.bias"] = router.router[2].weight, router.router[2].bias
    out[r + "slots"] = router.slots.weight
    g = "model.adapter."
    out[g + "ctx_proj.weight"], out[g + "ctx_proj.bias"] = gen.ctx_proj.weight, gen.ctx_proj.bias
    out[g + "ctx_norm.weight"], out[g + "ctx_norm.bias"] = gen.ctx_norm.weight, gen.ctx_norm.bias
    out[g + "layer_emb"] = gen.layer_emb
    out[g + "mix_in.weight"], out[g + "mix_in.bias"] = gen.mix[0].weight, gen.mix[0].bias
    out[g + "mix_out.weight"], out[g + "mix_out.bias"] = gen.mix[2].weight, gen.mix[2].bias
    out[g + "A_basis"], out[g + "B_basis"] = gen.A_basis, gen.B_basis
    head = model.head                                                   # tied (0144): the table, its 1/sqrt(d) folded in
    out["lm_head.weight"] = head._codes() * head.temperature if head.tied else head._codes()
    return {k: v.detach().to(torch.float32).contiguous().cpu() for k, v in out.items()}


def spatial_export(meta: dict, model) -> tuple[dict, dict]:
    """(spatial.json, spatial.safetensors's tensors) for a linked base; the variants the decode port has not
    taken (a text key, the pointer query, copy-or-refuse, the table copy) refuse."""
    sp, link = dict(meta["spatial"]), model.spatial
    if sp.get("key") or sp.get("copy_refuse") or sp.get("query") == "pointer" or sp.get("copy") not in (None, "ring"):
        raise SystemExit(f"this spatial link ({sp}) has no grilly2 form yet: the port takes placed / learned "
                         "queries and the ring copy")
    t = {"phases": link.phases, "norm_w": link.norm_w, "q.weight": link.q.weight, "gate.weight": link.gate.weight,
         "gate.bias": link.gate.bias, "o.weight": link.o.weight}
    cp = link.copy_path
    if cp is not None:
        t.update({"copy.gate.weight": cp.gate.weight, "copy.gate.bias": cp.gate.bias, "copy.tau": cp.tau.reshape(1)})
        if cp.beta is not None:
            t["copy.beta"] = cp.beta.reshape(1)
        sp["copy_ring"] = cp.ring
    cfg = {**sp, "d": link.d, "dims": link.dims, "scale": link.scale, "seed": link.seed, "at": link.at,
           "query": link.query, "bind": link.bind_mode}
    return cfg, {k: v.detach().to(torch.float32).contiguous().cpu() for k, v in t.items()}


def grilly_config(meta: dict, model) -> dict:
    """``CubbyConfig``'s fields, from the checkpoint's meta and the modules."""
    gen, router = model.memory.generator, model.context_source
    ln = gen.ctx_norm
    rms_eps = 1e-6                       # _RMSNorm's constant (backbone/mingru.py)
    if not model.head.learnable or (model.head.temperature != 1.0 and not model.head.tied):
        raise SystemExit("only a learnable head is a plain linear projection (temperature 1, or tied and folded in)")
    bb = model.backbone
    mem = {"mem_every": int(getattr(bb, "mem_every", 0) or 0)}
    if mem["mem_every"]:
        mem.update(mem_topk=bb.mem_topk, mem_key=bb.mem_key, mem_capacity=bb.mem_capacity)
    if getattr(bb, "kv_heads", None) is not None:                     # base-v2 (order 0144): GQA and the anchors
        mem["num_key_value_heads"] = bb.kv_heads
    if getattr(bb, "anchor_every", 0) > 0:
        mem.update(anchor_every=bb.anchor_every, anchor_window=bb.anchor_window)
    i = next((j for j in range(len(bb.mix)) if not bb.is_attn[j]), None)
    if i is not None and hasattr(bb.mix[i], "proj"):                    # today's mixer: today's config unchanged
        f = bb.ffn[i].ffn if hasattr(bb.ffn[i], "gate") else bb.ffn[i]
        mem.update(highway=bb.highway, ffn_hidden_mingru=f.g.out_features)
        mix = bb.mix[i]
        if mix.k:
            mem["conv"] = mix.k
        if mix.out_gate != "off":
            mem["out_gate"] = mix.out_gate
    return {
        "model_type": "cubby",
        "vocab_size": meta["vocab"], "vocab_real": meta["vocab_real"],
        "hidden_size": meta["D"], "num_hidden_layers": meta["L"],
        "num_attention_heads": meta["heads"], "window": meta["window"],
        "attn_every": meta["attn_every"], "ctx_dim": meta["ctx"], "n_slots": meta["slots"],
        "router_hidden": router.router[0].out_features,
        "gen_hidden": gen.ctx_proj.out_features, "gen_basis": meta["gen_basis"],
        "gen_rank": meta["gen_rank"], "gen_layers": gen.n_layers,
        "ffn_mult": model.backbone.ffn[0].g.out_features // meta["D"],
        "rope_theta": 10000.0, "rms_norm_eps": rms_eps, "layer_norm_eps": ln.eps,
        **mem,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tokenizer", default="", help="copied into the export as tokenizer.json, so it travels with the weights")
    args = ap.parse_args()
    from safetensors.torch import save_file

    ck = torch.load(args.ckpt, map_location="cpu", weights_only=False)
    meta, step, tokens = ck["meta"], ck.get("step"), ck.get("tokens", ck.get("tokens_seen"))
    del ck                         # a grown 1.8B checkpoint is 7 GB; don't hold it twice
    model, left_out = load_trunk(args.ckpt)
    link = spatial_export(meta, model) if meta.get("spatial") else None     # refuses an unported variant first
    tensors = named_tensors(model)
    cfg = grilly_config(meta, model)
    cfg["source"] = {"checkpoint": os.path.basename(args.ckpt), "step": step,
                     "tokens": tokens, "meta": meta, **({"left_out": left_out} if left_out else {})}
    os.makedirs(args.out, exist_ok=True)
    save_file(tensors, os.path.join(args.out, "model.safetensors"))
    with open(os.path.join(args.out, "config.json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=1)
    if link is not None:                                                     # beside the trunk, never in its file
        json.dump(link[0], open(os.path.join(args.out, "spatial.json"), "w", encoding="utf-8"), indent=1)
        save_file(link[1], os.path.join(args.out, "spatial.safetensors"))
        print(f"the spatial link: {len(link[1])} tensors -> spatial.json, spatial.safetensors")
    if args.tokenizer:
        import shutil
        shutil.copyfile(args.tokenizer, os.path.join(args.out, "tokenizer.json"))
    n = sum(t.numel() for t in tensors.values())
    print(f"wrote {len(tensors)} tensors, {n / 1e6:.1f}M parameters -> {args.out}"
          + (f"; left out: {left_out}" if left_out else ""))


if __name__ == "__main__":
    main()
