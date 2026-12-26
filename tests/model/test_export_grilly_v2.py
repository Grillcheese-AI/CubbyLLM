"""base-v2 through the export (order 0144): grilly2's ``CubbyForCausalLM`` gives the torch model's logits.

base-v2 is order 0143's backbone as the 1B takes it: grouped-query attention, the long-window anchor layers, the
MinGRU of 0108's arm 3 (conv 4, the SiLU output gate, highway off, the SwiGLU trimmed on those layers), SwiGLU x3
and the tied 128k head (here a small vocabulary).
- Over a prompt (the training forward) and one token at a time from an empty state (``CubbyModel.step``).
- Small windows make twenty tokens wrap both rings, the anchor's too.
- d 512, L 8 is the order's parity shape, at the real windows (512, 2,048) and at small ones.
Skipped where grilly2 is not on the path (``PYTHONPATH=<grilly2>/python``); it runs on the card, so under its lock.
"""
from __future__ import annotations

import pytest
import torch

pytest.importorskip("grilly.infer.models")        # grilly2 on the path, not grilly v1 alone
import grilly  # noqa: E402
import numpy as np  # noqa: E402

from cubbyllm.model.build import build_model  # noqa: E402
from test_export_grilly import _export, _load  # noqa: E402

V2 = {"ctx": 6, "slots": 3, "gen_basis": 3, "gen_rank": 2, "attn_every": 3, "anchor_every": 3, "highway": "off",
      "conv": 4, "out_gate": "silu", "ffn_mult": 3, "tie_embed": True, "mem_every": 0}
CASES = {
    "tiny": (dict(V2, D=16, L=7, heads=4, kv_heads=2, window=4, anchor_window=8, vocab=40), 20),
    "d512": (dict(V2, D=512, L=8, heads=8, kv_heads=2, window=512, anchor_window=2048, vocab=2048), 24),
    "d512_wrap": (dict(V2, D=512, L=8, heads=8, kv_heads=2, window=8, anchor_window=16, vocab=2048), 24),
}


def _close(a, b, what, case):
    """test_export_grilly's bound (1e-4 of the largest logit), the largest difference printed for the report."""
    tol, worst = 1e-4 * max(1.0, float(np.abs(a).max())), float(np.abs(a - b).max())
    print(f"{case} {what}: largest |dlogit| {worst:.2e}, bound {tol:.2e}")
    assert worst <= tol, f"{case} {what}: largest |dlogit| {worst:.2e} > {tol:.2e}"


def _torch_model(meta):
    meta = dict(meta, vocab_real=meta["vocab"])
    m = build_model(meta, "cpu")
    with torch.no_grad():
        for p in list(m.parameters()) + list(m.context_source.parameters()):
            p.copy_(torch.randn_like(p) * 0.3)
    return m, meta


@pytest.mark.parametrize("case", sorted(CASES))
def test_base_v2_exported_gives_the_torch_models_logits(tmp_path, case):
    meta, S = CASES[case]
    tm, meta = _torch_model(meta)
    cfg = _export(tm, meta, str(tmp_path))
    assert cfg["num_key_value_heads"] == meta["kv_heads"] and cfg["anchor_every"] == 3
    assert (cfg["conv"], cfg["out_gate"], cfg["highway"]) == (4, "silu", "off")
    assert cfg["ffn_hidden_mingru"] == round(3 * meta["D"] - meta["D"] / 3) and cfg["ffn_mult"] == 3
    gm = _load(str(tmp_path))
    assert [gm.config.window_of(i) for i in gm.config.attention_layers][-1] == meta["anchor_window"]
    x = torch.randint(0, meta["vocab"], (2, S), generator=torch.Generator().manual_seed(3))
    with torch.no_grad():
        want = tm.forward(x).numpy()
    with grilly.no_grad():
        got = gm(grilly.from_numpy(x.numpy().astype(np.int64))).logits.numpy()
    _close(want, got, "prompt", case)
    forward = want[:1]

    with torch.no_grad():                           # one token at a time, from an empty state
        state, want = None, []
        for s in range(S):
            logits, state = tm.step(x[:1, s], state)
            want.append(logits.numpy())
    with grilly.no_grad():
        cache, got = gm.make_cache(1, 0), []
        for s in range(S):
            tok = grilly.from_numpy(x[:1, s:s + 1].numpy().astype(np.int64))
            got.append(gm(tok, past_key_values=cache).logits.numpy()[:, -1])
    _close(np.stack(want, 1), np.stack(got, 1), "decode against torch's steps", case)
    _close(forward, np.stack(got, 1), "decode against the forward", case)

    with grilly.no_grad():                          # a prompt, then steps: the state a prompt leaves is the steps'
        cache = gm.make_cache(1, 0)
        first = gm(grilly.from_numpy(x[:1, :S // 2].numpy().astype(np.int64)), past_key_values=cache).logits.numpy()
        rest = [gm(grilly.from_numpy(x[:1, s:s + 1].numpy().astype(np.int64)), past_key_values=cache).logits.numpy()[:, -1]
                for s in range(S // 2, S)]
    _close(np.stack(want, 1)[:, :S // 2], first, "a prompt of half", case)
    _close(np.stack(want, 1)[:, S // 2:], np.stack(rest, 1), "steps after that prompt", case)
