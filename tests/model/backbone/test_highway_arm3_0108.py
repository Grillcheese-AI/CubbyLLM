"""Order 0108's arm 3: ``highway="off"`` with the conv and the SiLU output gate, inside today's norms and residuals.

Pinned: with the conv at its initial weights and no output gate the backbone is today's exactly (today's three mixer
linears stacked into the one projection); with both, ``step()`` token by token reproduces ``forward()`` and the state
stays fixed in size; the layer keeps both norms, an ungated mixer and SwiGLU's d/3 trim for the gate; today's default
builds nothing new.
"""
import torch
import torch.nn.functional as F

from cubbyllm.model.backbone import highway as hw
from cubbyllm.model.backbone import mingru as m
from cubbyllm.model.backbone.hybrid import HybridBackbone
from cubbyllm.model.backbone.mingru import MinGRUBackbone

D, L, W, B, S = 48, 6, 8, 2, 30
ARM3 = dict(highway="off", conv=4, out_gate="silu")


def _decode(bb, x):
    states, ys = None, []
    with torch.no_grad():
        for t in range(x.shape[1]):
            y, states = bb.step(x[:, t], states)
            ys.append(y)
    return torch.stack(ys, 1), states


def _stack_todays_mixers(today, arm):
    """Copy today's weights into the arm's backbone: the same names, and each MinGRU mixer's three linears stacked."""
    sd, mine = today.state_dict(), arm.state_dict()
    for k in mine:
        if k in sd:
            mine[k] = sd[k].clone()
    for i, mix in enumerate(today.mix):
        if isinstance(mix, m._MinGRUMixer):
            mine[f"mix.{i}.proj.weight"] = torch.cat([mix.proj_g.weight, mix.proj_v.weight, mix.proj_d.weight])
            mine[f"mix.{i}.proj.bias"] = torch.cat([mix.proj_g.bias, mix.proj_v.bias, mix.proj_d.bias])
    arm.load_state_dict(mine)


def test_the_conv_at_its_initial_weights_without_the_gate_is_todays_backbone():
    torch.manual_seed(0)
    today = HybridBackbone(D, L, attn_every=3, window=W, heads=4).eval()
    arm = HybridBackbone(D, L, attn_every=3, window=W, heads=4, highway="off", conv=4).eval()
    assert sorted(today.state_dict()) != sorted(arm.state_dict())          # the arm's own mixers were built
    _stack_todays_mixers(today, arm)
    x = torch.randn(B, S, D)
    with torch.no_grad():
        assert torch.allclose(arm(x), today(x), atol=1e-5), (arm(x) - today(x)).abs().max()
        assert torch.allclose(_decode(arm, x)[0], _decode(today, x)[0], atol=1e-5)


def test_arm3_keeps_both_norms_an_ungated_mixer_and_the_gates_trim():
    bb = HybridBackbone(D, L, attn_every=3, window=W, heads=4, **ARM3)
    assert bb.highway == "off"
    for i in range(L):
        assert isinstance(bb.n1[i], m._RMSNorm) and isinstance(bb.n2[i], m._RMSNorm)
        if not bb.is_attn[i]:
            mix = bb.mix[i]
            assert isinstance(mix, hw.HighwayMixer) and not mix.gated and mix.proj.out_features == 4 * D
            assert bb.ffn[i].g.out_features == hw.ffn_hidden(D, "off", 2, "silu") == round(2 * D - D / 3)
    assert all(isinstance(mx, m._MinGRUMixer) for mx in MinGRUBackbone(D, 2).mix)     # the default: today's


def test_arm3s_mixer_is_the_gated_output_without_a_highway_gate():
    torch.manual_seed(0)
    mix = hw.HighwayMixer(D, 0, "silu", gated=False)
    x = torch.randn(B, S, D)
    g, v, r, s, o = mix.parts(x)
    assert o is None
    h = m._log_domain_scan(torch.sigmoid(g) * torch.tanh(v), 0.001 + 0.998 * torch.sigmoid(r))
    with torch.no_grad():
        assert torch.allclose(mix(x), h * F.silu(s), atol=1e-6)


def test_step_reproduces_forward_and_the_state_is_fixed():
    for make in (lambda: HybridBackbone(D, L, attn_every=3, window=W, heads=4, **ARM3), lambda: MinGRUBackbone(D, 3, **ARM3)):
        torch.manual_seed(0)
        bb = make().eval()
        with torch.no_grad():
            for mix in bb.mix:
                if getattr(mix, "k", 0):
                    mix.conv.normal_()                           # a trained conv: the carried values matter
        x = torch.randn(B, S, D)
        with torch.no_grad():
            par = bb(x)
        inc, st = _decode(bb, x)
        assert torch.allclose(par, inc, atol=1e-4), (par - inc).abs().max()
    _, short = _decode(bb, torch.randn(1, 3, D))
    _, long = _decode(bb, torch.randn(1, 4 * W, D))
    assert [t.shape for t in short] == [t.shape for t in long] == [(1, 4, D)] * 3


def test_every_part_learns_on_step_one():
    torch.manual_seed(0)
    bb = HybridBackbone(D, L, attn_every=3, window=W, heads=4, **ARM3)
    bb(torch.randn(B, S, D)).square().mean().backward()
    for mix in bb.mix:
        if isinstance(mix, hw.HighwayMixer):
            assert mix.proj.weight.grad.abs().sum(1).gt(0).all() and mix.conv.grad.abs().sum(1).gt(0).all()
