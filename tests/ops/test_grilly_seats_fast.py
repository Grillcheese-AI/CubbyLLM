"""Order 0099, Part C: ``CB_FAST_DECODE`` in ``grilly_seats.generate``.

- Off (unset or ``0``): the model gets the call it got before, word for word, and grilly's switches are not touched.
- On: ``graph_steps=True`` reaches a model that supports it and has no memory layers (and not one with them); the
  kernel and fused switches are on during the call and put back after, also when the call raises.
- On, on grilly2 with the options: a tiny Cubby model with a LoRA on every projection gives the same greedy and
  seeded sampled tokens as off (the 450M's tokens are 0099's token test, on the card).
"""
from __future__ import annotations

import contextlib
import types

import pytest

from cubbyllm.ops import grilly_seats as gs


class _Out:
    def __init__(self, rows):
        self.rows = rows

    def tolist(self):
        return self.rows


class _G:
    no_grad = staticmethod(contextlib.nullcontext)
    tensor = staticmethod(lambda rows: rows)

    def manual_seed(self, s):
        self.seed = s


class _Model:
    supports_graph_steps = True

    def __init__(self, memory=None, fail=False, seen=None):
        self.config = types.SimpleNamespace(memory_layers=memory)
        self.calls, self.fail, self.seen = [], fail, seen

    def generate(self, ids, **kw):
        self.calls.append(kw)
        if self.seen is not None:
            self.seen.append((self.seen_state()))
        if self.fail:
            raise ValueError("boom")
        return _Out([r + [0] for r in ids])


@pytest.fixture
def switches(monkeypatch):
    """Stand-ins for grilly2's two switches, so the flag's handling is pinned without a card."""
    state = {"shape": False, "fused": False}

    def flip(key):
        def f(on=None):
            old = state[key]
            if on is not None:
                state[key] = bool(on)
            return old
        return f
    c = types.SimpleNamespace(gemv_by_shape=flip("shape"))
    lora = types.SimpleNamespace(fused_lora=flip("fused"))
    infer = types.SimpleNamespace(lora=lora)
    grilly = types.SimpleNamespace(_C=c, infer=infer)
    import sys
    monkeypatch.setitem(sys.modules, "grilly", grilly)
    monkeypatch.setitem(sys.modules, "grilly._C", c)
    monkeypatch.setitem(sys.modules, "grilly.infer", infer)
    monkeypatch.setitem(sys.modules, "grilly.infer.lora", lora)
    return state


def test_off_the_call_is_the_one_before(monkeypatch, switches):
    monkeypatch.delenv("CB_FAST_DECODE", raising=False)
    m = _Model()
    gs.generate(m, [[1, 2]], 4, eos=9, g=_G())
    monkeypatch.setenv("CB_FAST_DECODE", "0")
    gs.generate(m, [[1, 2]], 4, eos=9, temperature=0.7, top_k=5, seed=3, g=_G())
    assert m.calls[0] == {"max_new_tokens": 4, "eos_token_id": 9}
    assert m.calls[1] == {"max_new_tokens": 4, "eos_token_id": 9, "do_sample": True, "temperature": 0.7, "top_k": 5,
                          "top_p": 1.0}
    assert switches == {"shape": False, "fused": False}


def test_on_the_options_are_set_for_the_call_and_put_back(monkeypatch, switches):
    monkeypatch.setenv("CB_FAST_DECODE", "1")
    seen = []
    m = _Model(seen=seen)
    m.seen_state = lambda: dict(switches)
    gs.generate(m, [[1, 2]], 4, eos=9, g=_G())
    assert m.calls[0] == {"max_new_tokens": 4, "eos_token_id": 9, "graph_steps": True}
    assert seen == [{"shape": True, "fused": True}]
    assert switches == {"shape": False, "fused": False}


def test_on_no_replay_with_memory_layers_and_put_back_on_error(monkeypatch, switches):
    monkeypatch.setenv("CB_FAST_DECODE", "1")
    m = _Model(memory=[1, 3])
    gs.generate(m, [[1]], 2, eos=9, g=_G())
    assert "graph_steps" not in m.calls[0]
    with pytest.raises(ValueError):
        gs.generate(_Model(fail=True), [[1]], 2, eos=9, g=_G())
    assert switches == {"shape": False, "fused": False}


def test_on_a_grilly_without_the_options_is_refused(monkeypatch):
    import sys
    c = types.SimpleNamespace()
    monkeypatch.setitem(sys.modules, "grilly", types.SimpleNamespace(_C=c))
    monkeypatch.setitem(sys.modules, "grilly.infer", types.SimpleNamespace(lora=types.SimpleNamespace()))
    monkeypatch.setitem(sys.modules, "grilly.infer.lora", types.SimpleNamespace())
    monkeypatch.setenv("CB_FAST_DECODE", "1")
    with pytest.raises(RuntimeError, match="CB_FAST_DECODE"):
        gs.generate(_Model(), [[1]], 2, eos=9, g=_G())


def test_on_grilly2_the_tokens_are_the_same(monkeypatch):
    lora = pytest.importorskip("grilly.infer.lora")
    if not hasattr(lora, "fused_lora"):
        pytest.skip("grilly2 without the 0099 decode options")
    import numpy as np
    import grilly
    from grilly.infer.models import CubbyConfig, CubbyForCausalLM
    model = CubbyForCausalLM(CubbyConfig(vocab_size=96, hidden_size=32, num_hidden_layers=3, num_attention_heads=2,
                                         window=8))
    from grilly import nn
    targets = [n for n, x in model.named_modules() if isinstance(x, nn.Linear) and not n.endswith("lm_head")]
    gs.wrap_lora(model, 4, 8.0, targets)
    rng = np.random.default_rng(3)
    with grilly.no_grad():
        for _, p in model.named_parameters():
            p.copy_(grilly.from_numpy((rng.standard_normal(tuple(p.shape)) * 0.3).astype(np.float32)))
    runs = {}
    for flag in ("0", "1"):
        monkeypatch.setenv("CB_FAST_DECODE", flag)
        runs[flag] = (gs.generate(model, [[5, 9, 14]] * 2, 24, eos=95),
                      gs.generate(model, [[5, 9, 14]] * 2, 24, eos=95, temperature=1.2, top_k=20, seed=4))
    assert runs["1"] == runs["0"]
