"""Order 0108 (H-D7): the causal conv on the value path (``conv=4``) and the SiLU output gate (``out_gate="silu"``) on
the highway mixer. Pinned: with both on, ``step()`` token by token reproduces ``forward()``, the conv's carried values
included, and the decode state does not grow with the context; the conv at its initial weights gives the same output
as no conv; the output gate is ``h * SiLU(W_s x)`` on the scan's output; without them the mixer is 0107's exactly; a
conv width other than 4 is refused (without a highway gate both are arm 3's: ``test_highway_arm3_0108.py``)."""
import pytest
import torch
import torch.nn.functional as F

from cubbyllm.model.backbone import highway as hw
from cubbyllm.model.backbone import mingru as m
from cubbyllm.model.backbone.hybrid import HybridBackbone
from cubbyllm.model.backbone.mingru import MinGRUBackbone

D, L, W, B, S = 48, 6, 8, 2, 30
BLOCK = dict(highway="both", conv=4, out_gate="silu")


def _hybrid(seed=0, **block):
    torch.manual_seed(seed)
    bb = HybridBackbone(D, L, attn_every=3, window=W, heads=4, **block).eval()
    with torch.no_grad():                            # a trained conv, not the identity: the carried values matter
        for mix in bb.mix:
            if getattr(mix, "k", 0):
                mix.conv.normal_()
    return bb


def _decode(bb, x):
    states, ys = None, []
    with torch.no_grad():
        for t in range(x.shape[1]):
            y, states = bb.step(x[:, t], states)
            ys.append(y)
    return torch.stack(ys, 1), states


@pytest.mark.parametrize("block", [BLOCK, dict(highway="mixer", conv=4), dict(highway="mixer", out_gate="silu")])
def test_step_reproduces_forward_with_the_conv_and_the_output_gate(block):
    bb = _hybrid(**block)
    x = torch.randn(B, S, D)
    with torch.no_grad():
        par = bb(x)
    inc, _ = _decode(bb, x)
    assert torch.allclose(par, inc, atol=1e-4), (par - inc).abs().max()
    torch.manual_seed(0)
    mg = MinGRUBackbone(D, 3, **block).eval()
    with torch.no_grad():
        par = mg(x)
    inc, _ = _decode(mg, x)
    assert torch.allclose(par, inc, atol=1e-4)


def test_the_decode_state_does_not_grow():
    bb = _hybrid(**BLOCK)
    size = lambda st: sum(t.numel() for t in st if torch.is_tensor(t)) + sum(            # noqa: E731
        size(v) for v in st if isinstance(v, (list, tuple)))
    _, short = _decode(bb, torch.randn(1, 3, D))
    _, long = _decode(bb, torch.randn(1, 4 * W, D))
    assert size(short) == size(long) > 0
    gated = [s for s, mix in zip(short, bb.mix) if isinstance(mix, hw.HighwayMixer)]
    assert all(s.shape == (1, 4, D) for s in gated)                          # h and the conv's three past values


def test_the_conv_at_its_initial_weights_is_no_conv():
    torch.manual_seed(3)
    a = hw.HighwayMixer(D, 4, "silu")
    torch.manual_seed(3)
    b = hw.HighwayMixer(D, 0, "silu")
    assert torch.equal(a.proj.weight, b.proj.weight) and torch.equal(a.conv[:, -1], torch.ones(D))
    x = torch.randn(B, S, D)
    with torch.no_grad():
        assert torch.equal(a(x), b(x))


def test_the_conv_is_causal_and_reads_four_tokens():
    mix = hw.HighwayMixer(D, 4)
    with torch.no_grad():
        mix.conv.normal_()
    v = torch.randn(1, 10, D)
    got = mix._conv(v)
    for t in range(10):
        want = sum(mix.conv[:, 3 - j] * v[0, t - j] for j in range(4) if t - j >= 0)
        assert torch.allclose(got[0, t], want, atol=1e-6)


def test_the_output_gate_multiplies_the_scan_output():
    torch.manual_seed(0)
    mix = hw.HighwayMixer(D, 0, "silu")
    x = torch.randn(B, S, D)
    g, v, r, s, o = mix.parts(x)
    h = m._log_domain_scan(torch.sigmoid(g) * torch.tanh(v), 0.001 + 0.998 * torch.sigmoid(r))
    with torch.no_grad():
        assert torch.allclose(mix(x), torch.sigmoid(o) * (h * F.silu(s) - x), atol=1e-6)
    assert mix.proj.out_features == 5 * D and torch.all(mix.proj.bias[4 * D:] == hw.GATE_BIAS)


def test_without_them_the_mixer_is_0107s():
    torch.manual_seed(0)
    a = hw.HighwayMixer(D)
    torch.manual_seed(0)
    b = hw.HighwayMixer(D, 0, "off")
    assert a.proj.out_features == 4 * D and not hasattr(b, "conv")
    assert all(torch.equal(p, q) for p, q in zip(a.parameters(), b.parameters()))


def test_another_conv_width_or_output_gate_is_refused():
    with pytest.raises(ValueError):
        HybridBackbone(D, L, highway="both", conv=3)
    with pytest.raises(ValueError):
        HybridBackbone(D, L, conv=2)
    with pytest.raises(ValueError):
        HybridBackbone(D, L, out_gate="gelu")


def test_a_new_layer_has_one_zero_at_most_and_every_gate_learns_on_step_one():
    """The single-zero rule (Nick, 2026-12-05): no output projection starts at zero behind a gate that starts at 0.
    Here no projection is zeroed and the gates start at sigmoid(-1), so the first backward reaches every gate."""
    torch.manual_seed(0)
    bb = HybridBackbone(D, L, attn_every=3, window=W, heads=4, **BLOCK)
    for mix, ffn in zip(bb.mix, bb.ffn):
        if isinstance(mix, hw.HighwayMixer):
            assert mix.proj.weight.abs().min(1).values.gt(0).all() and ffn.ffn.o.weight.abs().sum(1).gt(0).all()
    bb(torch.randn(B, S, D)).square().mean().backward()
    for mix, ffn in zip(bb.mix, bb.ffn):
        if isinstance(mix, hw.HighwayMixer):
            o_rows = slice(4 * D, 5 * D)                          # the highway gate's rows; s's are 3D:4D
            assert mix.proj.weight.grad[o_rows].abs().sum(1).gt(0).all()
            assert mix.proj.weight.grad[3 * D:4 * D].abs().sum(1).gt(0).all()
            assert ffn.gate.weight.grad.abs().sum(1).gt(0).all() and mix.conv.grad.abs().sum(1).gt(0).all()
