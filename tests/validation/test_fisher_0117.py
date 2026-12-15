"""Order 0117, step 1: the Fisher read's arithmetic.

- ``F_win`` is the squared gradient of a mask on each intermediate dimension (Fisher-MoE's definition), checked
  against an explicit mask parameter's gradient; ``F_tok`` is the mean over tokens of ``(a_j dL/da_j)^2``.
- A zeroing mask on ``a`` removes exactly those dimensions' contribution.
- The decision: the most divergent layers, or every fourth from 3 when the divergences are flat; the shared core is
  the dimensions with the best worst rank across domains.
"""
from __future__ import annotations

import importlib.util
import pathlib

import numpy as np
import pytest

torch = pytest.importorskip("torch")
nn = torch.nn
F = torch.nn.functional

_p = pathlib.Path(__file__).resolve().parents[2] / "validation" / "exp_0117_fisher.py"
_s = importlib.util.spec_from_file_location("exp_0117_fisher", _p)
X = importlib.util.module_from_spec(_s)
_s.loader.exec_module(X)


class _FFN(nn.Module):
    def __init__(self, d, h):
        super().__init__()
        self.g, self.u, self.o = nn.Linear(d, h, bias=False), nn.Linear(d, h, bias=False), nn.Linear(h, d, bias=False)

    def forward(self, x):
        return self.o(F.silu(self.g(x)) * self.u(x))


class _Toy(nn.Module):
    def __init__(self, v=11, d=8, h=6, n=3):
        super().__init__()
        torch.manual_seed(0)
        self.emb, self.layers, self.head = nn.Embedding(v, d), nn.ModuleList(_FFN(d, h) for _ in range(n)), nn.Linear(d, v)

    def forward(self, x):
        z = self.emb(x)
        for f in self.layers:
            z = z + f(z)
        return self.head(z)


def test_the_window_fisher_is_the_squared_gradient_of_a_mask():
    m = _Toy()
    W = np.random.default_rng(0).integers(0, 11, (3, 9))
    tap = X.Tap(X.ffns(m))
    for p in m.parameters():
        p.requires_grad_(False)
    for f in tap.mods:
        f.g.weight.requires_grad_(True)
    Ftok, Fwin, loss = X.fisher(m, tap, W)
    # the reference: an explicit mask m_j = 1 on each layer's a, its gradient per window, squared, averaged
    ref = np.zeros_like(Fwin)
    for w in W:
        masks = [torch.ones(6, requires_grad=True) for _ in range(3)]
        tap.masks = masks
        lg = m.forward(torch.from_numpy(w[None, :-1]))
        L = F.cross_entropy(lg.reshape(-1, 11), torch.from_numpy(w[1:]))
        gs = torch.autograd.grad(L, masks)
        ref += np.stack([g.double().numpy() ** 2 for g in gs])
        tap.clear_masks()
    assert np.allclose(Fwin, ref / len(W), rtol=1e-4, atol=1e-10)
    assert Ftok.shape == Fwin.shape and (Ftok >= 0).all() and loss > 0


def test_a_zero_mask_removes_those_dimensions():
    m = _Toy()
    tap = X.Tap(X.ffns(m))
    x = torch.randint(0, 11, (1, 7))
    with torch.no_grad():
        a = m.forward(x)
        mask = torch.ones(6)
        mask[[1, 4]] = 0.0
        tap.masks[0] = mask
        b = m.forward(x)
        f = tap.mods[0]
        f.o.weight[:, [1, 4]] = 0.0                          # the same as cutting those dims' output weights
        tap.clear_masks()
        c = m.forward(x)
    assert not torch.allclose(a, b) and torch.allclose(b, c, atol=1e-6)


def test_the_decision_takes_the_divergent_layers_and_the_best_worst_rank():
    rng = np.random.default_rng(0)
    Fd = {d: rng.random((12, 20)) for d in ("a", "b", "c")}
    for d in Fd:
        Fd[d][:, :4] += 10.0                                 # dims 0-3: every domain ranks them first
    js = np.array([0.1] * 12)
    js[[2, 5, 9]] = [0.9, 0.8, 0.7]
    dec = X.decide(js, Fd, n_layers=3, core=4)
    assert dec["layers"] == [2, 5, 9] and not dec["flat"] and all(c == [0, 1, 2, 3] for c in dec["cores"].values())
    flat = X.decide(np.full(12, 0.5), Fd, n_layers=3, core=4)
    assert flat["flat"] and flat["layers"] == [3, 7, 11]


def test_the_layer_stats_see_identical_domains_as_identical():
    rng = np.random.default_rng(1)
    same = rng.random((4, 50))
    st = X.layer_stats({"a": same, "b": same.copy(), "c": rng.random((4, 50))})
    assert st["js"].shape == (4,) and (st["js"] > 0).all()
    st2 = X.layer_stats({"a": same, "b": same.copy()})
    assert np.allclose(st2["js"], 0.0) and np.allclose(st2["top10_overlap"], 1.0)
