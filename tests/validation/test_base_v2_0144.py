"""Order 0144: base-v2 (0143's pieces) in ``validation/train_base.py``, the trainer of the rented run.

Pinned: the four flags off (``CB_KV_HEADS``, ``CB_ANCHOR_EVERY``, ``CB_ANCHOR_WINDOW``, ``CB_TIE_EMBED``) leave today's
meta exactly; on, they add their keys and ``build_model`` builds grouped heads, an anchor and the tied head; the
chunked loss on a tied head (its logits scaled by 1/sqrt(d)) equals the full loss; a ten-step base-v2 run saves a
checkpoint that ``load_base`` rebuilds tensor for tensor, the head still tied.
"""
from __future__ import annotations

import math
import os
import sys

import torch
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VALIDATION = os.path.join(ROOT, "validation")
if VALIDATION not in sys.path:
    sys.path.insert(0, VALIDATION)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import test_base_hw_0108 as H  # noqa: E402  (today's meta, the tiny corpus and the run helper)

V2 = {"kv_heads": 1, "anchor_every": 1, "anchor_window": 8, "tie_embed": True}
V2_ENV = dict(CB_HIGHWAY="off", CB_CONV="4", CB_OUT_GATE="silu", CB_KV_HEADS="1", CB_ANCHOR_EVERY="1",
              CB_ANCHOR_WINDOW="8", CB_TIE_EMBED="1", CB_FFN_MULT="3")


def test_off_leaves_todays_meta_and_base_v2_adds_its_keys(monkeypatch):
    tb = H._tb()
    assert (tb.KV_HEADS, tb.ANCHOR_EVERY, tb.TIE_EMBED) == (0, 0, 0)
    assert tb.arch_meta(127996, 128000) == H.TODAY
    monkeypatch.setattr(tb, "KV_HEADS", 1)
    monkeypatch.setattr(tb, "ANCHOR_EVERY", 1)
    monkeypatch.setattr(tb, "ANCHOR_WINDOW", 8)
    monkeypatch.setattr(tb, "TIE_EMBED", 1)
    assert tb.arch_meta(127996, 128000) == dict(H.TODAY, **V2)


def test_the_meta_builds_grouped_heads_an_anchor_and_the_tied_head():
    tb = H._tb()
    m = tb.build_model(dict(H.TINY_META, **V2), torch.device("cpu"), 0)
    attn = [x for x in m.backbone.mix if type(x).__name__ == "GQAAttnMixer"]
    assert attn and all(a.kv_h == 1 and a.h == 2 for a in attn) and attn[0].window == 8
    assert m.head.tied and m.head._codes() is m.embedding.core.weight
    assert not list(m.head.parameters())                                   # counted once, in the embedding


def test_the_chunked_loss_on_a_tied_head_equals_the_full_loss():
    tb = H._tb()
    from cubbyllm.model.vocab import fused_ce
    m = tb.build_model(dict(H.TINY_META, **V2), torch.device("cpu"), 0)
    x = torch.randint(1, 40, (2, 12))
    y = torch.randint(1, 40, (2, 12))
    full = F.cross_entropy(tb.forward_batch(m, x).float().reshape(-1, H.TINY_META["vocab"]), y.reshape(-1))
    t = m.head.temperature
    assert t == 1.0 / math.sqrt(H.TINY_META["D"])
    chunked = fused_ce.chunked_cross_entropy(m.features(x) * t, m.head._codes(), y)
    assert torch.allclose(chunked, full, atol=1e-5)


def test_a_ten_step_base_v2_run_saves_and_reloads_tied(tmp_path):
    tb = H._tb()
    r = H._run(tmp_path, H._corpus(tmp_path), CB_NAME="v2", CB_FUSED_CE="1", **V2_ENV)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    assert "chunked cross-entropy" in r.stdout
    ck = torch.load(tmp_path / "drive" / "v2_final.pt", map_location="cpu", weights_only=False)
    assert {k: ck["meta"][k] for k in V2} == V2 and ck["meta"]["ffn_mult"] == 3 and ck["step"] == 10
    a = tb.load_base(str(tmp_path / "drive" / "v2_final.pt"))
    pa = tb.params_of(a)
    assert len(pa) == len(ck["params"]) and all(torch.equal(p, q) for p, q in zip(pa, ck["params"]))
    assert a.head.tied and a.head._codes() is a.embedding.core.weight
