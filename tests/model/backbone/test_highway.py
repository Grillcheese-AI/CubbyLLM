"""Order 0107 (H-D6): highway gates in place of the MinGRU layers' norms. The claims pinned: ``off`` is today's
backbone exactly; with a gate, ``step()`` reproduces ``forward()``, the decode state does not grow with the context,
the scan reads the same tensors as without the gate, the gate starts mostly closed, and the parameters match."""
import pytest
import torch

from cubbyllm.model.backbone import highway as hw
from cubbyllm.model.backbone import mingru as m
from cubbyllm.model.backbone.hybrid import HybridBackbone
from cubbyllm.model.backbone.mingru import MinGRUBackbone

D, L, W, B, S = 48, 6, 8, 2, 30


def _hybrid(mode, seed=0):
    torch.manual_seed(seed)
    return HybridBackbone(D, L, attn_every=3, window=W, heads=4, highway=mode).eval()


def _decode(bb, x):
    states, ys = None, []
    with torch.no_grad():
        for t in range(x.shape[1]):
            y, states = bb.step(x[:, t], states)
            ys.append(y)
    return torch.stack(ys, 1), states


def test_off_is_todays_backbone_exactly():
    """Same seed -> same weights and names as before the argument existed; same output."""
    torch.manual_seed(0)
    today = HybridBackbone(D, L, attn_every=3, window=W, heads=4).eval()
    off = _hybrid("off")
    a, b = today.state_dict(), off.state_dict()
    assert a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)
    x = torch.randn(B, S, D)
    with torch.no_grad():
        assert torch.equal(today(x), off(x))
    torch.manual_seed(1)
    plain = MinGRUBackbone(D, 3)
    torch.manual_seed(1)
    assert all(torch.equal(p, q) for p, q in zip(plain.state_dict().values(),
                                                  MinGRUBackbone(D, 3, highway="off").state_dict().values()))


@pytest.mark.parametrize("mode", ["mixer", "both"])
def test_step_reproduces_forward(mode):
    bb = _hybrid(mode)
    x = torch.randn(B, S, D)                       # S > window: the cache trims, the recurrence carries
    with torch.no_grad():
        par = bb(x)
    inc, _ = _decode(bb, x)
    assert torch.allclose(par, inc, atol=1e-4), (par - inc).abs().max()
    mg = MinGRUBackbone(D, 3, highway=mode).eval()
    with torch.no_grad():
        par = mg(x)
    inc, _ = _decode(mg, x)
    assert torch.allclose(par, inc, atol=1e-4)


@pytest.mark.parametrize("mode", ["mixer", "both"])
def test_the_decode_state_does_not_grow(mode):
    bb = _hybrid(mode)
    size = lambda st: sum(t.numel() for t in st if torch.is_tensor(t)) + sum(            # noqa: E731
        size(v) for v in st if isinstance(v, (list, tuple)))
    _, short = _decode(bb, torch.randn(1, 3, D))
    _, long = _decode(bb, torch.randn(1, 4 * W, D))
    assert size(short) == size(long) > 0


def test_the_scan_reads_the_same_tensors_as_without_the_gate(monkeypatch):
    """At equal weights (the first three blocks of the wide projection = today's three), the scan's inputs are equal:
    the gate never enters the recurrence."""
    torch.manual_seed(0)
    old, new = m._MinGRUMixer(D), hw.HighwayMixer(D)
    with torch.no_grad():
        new.proj.weight[:3 * D].copy_(torch.cat([old.proj_g.weight, old.proj_v.weight, old.proj_d.weight]))
        new.proj.bias[:3 * D].copy_(torch.cat([old.proj_g.bias, old.proj_v.bias, old.proj_d.bias]))
    seen = []
    real = m._log_domain_scan
    monkeypatch.setattr(m, "_log_domain_scan", lambda xs, a: seen.append((xs, a)) or real(xs, a))
    x = torch.randn(B, S, D)
    with torch.no_grad():
        y_old = old(x)
        new(x)
    (xs0, a0), (xs1, a1) = seen
    # one wide matmul against three narrow ones: equal up to BLAS's summation order (2.4e-7 at 4 threads, 0 at 1);
    # a gate entering the recurrence would move them by far more than a few ulps
    torch.testing.assert_close(xs0, xs1, rtol=0, atol=1e-6)
    torch.testing.assert_close(a0, a1, rtol=0, atol=1e-6)
    with torch.no_grad():                            # and the gate mixes that scan's output with the input
        o = torch.sigmoid(new.parts(x)[-1])
        assert torch.allclose(new(x), o * (y_old - x), atol=1e-6)


def test_the_gate_starts_mostly_closed():
    mix = hw.HighwayMixer(D)
    assert torch.all(mix.proj.bias[3 * D:] == hw.GATE_BIAS) and torch.all(mix.proj.bias[2 * D:3 * D] == 1.0)
    assert torch.all(hw.HighwayFFN(D, 64).gate.bias == hw.GATE_BIAS)
    with torch.no_grad():
        o = torch.sigmoid(mix.parts(torch.zeros(1, D))[-1])
    assert torch.allclose(o, torch.full_like(o, 0.2689), atol=1e-4)


@pytest.mark.parametrize("d", [64, 512])
@pytest.mark.parametrize("mode", ["mixer", "both"])
def test_the_parameters_match_within_one_percent(d, mode):
    count = lambda mod: sum(p.numel() for p in mod.parameters())                         # noqa: E731
    today = count(HybridBackbone(d, 8, attn_every=3, window=W, heads=8))
    gated = count(HybridBackbone(d, 8, attn_every=3, window=W, heads=8, highway=mode))
    assert abs(gated - today) / today < 0.01


def test_a_wrong_mode_is_refused():
    with pytest.raises(ValueError):
        HybridBackbone(D, L, highway="on")
