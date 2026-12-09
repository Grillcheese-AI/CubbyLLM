"""cubbyllm/ops/grilly_register.py -- order 0111's register bank on the card: grilly2 (Vulkan), written as torch.

The arithmetic of ``cubbyllm/snn/register_bank.py`` (the numpy reference), in torch's API only, so that the same code
runs on grilly2 (``import grilly as torch``, the default) or on torch itself (``lib=torch``): the drive and Oja's update
are matmuls on the card, the k winners are ``topk`` (a row's k-th value is the cut; an exact tie at the cut lets one
more through, which the reference never does), and the spiking form is torch-style ``LIFNode`` (grilly2's fused LIF
kernel, one dispatch a step; soft reset, threshold 1). ``GrillyBank(ref)`` copies a reference bank (weights,
thresholds, rates) to the card and keeps its settings; ``to_ref()`` copies the card's state back.

grilly2 has no ``Tensor.std`` yet (torch has): the spiking form's per-row spread is written as
``sqrt(mean((x - mean)^2))``, the same number (torch's ``std(unbiased=False)``).

``tests/ops/test_grilly_register_0111.py`` pins the card against the reference on a stream.

Wired: STANDALONE (order 0111's read, ``--backend grilly``). Only ``cubbyllm/ops/`` imports grilly.
"""
from __future__ import annotations

import numpy as np

from ..snn.register_bank import KMeansBank, unit_rows

__wiring__ = "STANDALONE"


def _lif(lib, tau: float):
    if lib.__name__ == "grilly":
        from grilly.snn import LIFNode
        return LIFNode(tau=tau, v_reset=None, v_threshold=1.0)
    return _TorchLIF(lib, tau)


class _TorchLIF:
    """grilly2's LIF in torch's tensors (for ``lib=torch``): h = decay v + x, spike = h >= 1, v = h - spike."""

    def __init__(self, lib, tau: float) -> None:
        self.lib, self.decay, self.v = lib, 1.0 - 1.0 / tau, None

    def reset(self) -> None:
        self.v = None

    def __call__(self, x):
        h = x if self.v is None else self.decay * self.v + x
        s = (h >= 1.0).to(self.lib.float32)
        self.v = h - s
        return s


class GrillyBank:
    def __init__(self, ref, lib=None) -> None:
        if lib is None:
            import grilly as lib
        self.lib, self.ref = lib, ref
        self.kmeans = isinstance(ref, KMeansBank)
        self.n, self.k, self.lr, self.chunk, self.norm = ref.n, ref.k, ref.lr, ref.chunk, ref.norm
        self.W = self._t(ref.W)
        self.theta = self._t(ref.theta)
        self.wins, self.steps = ref.wins.copy(), ref.steps
        self.spiking = (not self.kmeans) and ref.spiking
        if not self.kmeans:
            self.homeo, self.rho, self.rate = ref.homeo, ref.rho, self._t(ref.rate)
            self.T, self.gain, self.tau = ref.T, ref.gain, ref.tau
        self.lif = _lif(lib, ref.tau) if self.spiking else None

    def _t(self, a):
        return self.lib.tensor(np.ascontiguousarray(a, np.float32))

    # ── the same API as the reference ────────────────────────────────────────
    def start(self) -> None:
        if self.lif is not None:
            self.lif.reset()

    def read(self, X, learn: bool = True) -> np.ndarray:
        X = unit_rows(X) if self.norm else np.asarray(X, np.float32)
        self.start()
        out = [self.step(self._t(X[i:i + self.chunk]), learn) for i in range(0, len(X), self.chunk)]
        return np.concatenate(out) if out else np.zeros((0, self.n), np.float32)

    def health(self) -> dict:
        return {"units_used": float((self.wins > 0).mean()),
                "top_unit_share": float(self.wins.max() / max(1, self.steps)), "steps": int(self.steps)}

    def activity(self, drive):
        t = self.lib
        if not self.spiking:
            return drive
        mu = t.mean(drive, 1, keepdim=True)
        sd = t.sqrt(t.mean((drive - mu) * (drive - mu), 1, keepdim=True))
        cur = self.gain * t.clamp(drive / (sd + 1e-6), min=0.0)
        rows = []
        for i in range(cur.shape[0]):                          # T steps an input, the membrane carried through
            row, count = cur[i:i + 1], None
            for _ in range(self.T):
                s = self.lif(row)
                count = s if count is None else count + s
            rows.append(count)
        return t.cat(rows, 0)

    def step(self, X, learn: bool = True) -> np.ndarray:
        t = self.lib
        if self.kmeans:
            act = key = X @ self.W.t()
        else:
            drive = X @ self.W.t() - self.theta
            act = self.activity(drive)
            key = act + 1e-3 * t.tanh(drive) if self.spiking else act
        cut = t.topk(key, self.k, dim=1).values[:, self.k - 1:self.k]
        mask = (key >= cut).to(t.float32)
        y = t.clamp(act, min=0.0) * mask
        won = mask if self.kmeans else (y > 0).to(t.float32)
        self.wins += t.sum(won, 0).numpy().astype(np.int64)
        self.steps += X.shape[0]
        if learn:
            self.learn(X, y, mask)
        return y.numpy()

    def learn(self, X, y, mask) -> None:
        t = self.lib
        if self.kmeans:
            self.W = self.W + self.lr * (mask.t() @ X - t.sum(mask, 0).reshape(self.n, 1) * self.W)
            return
        top = t.max(y, 1, keepdim=True).values
        yn = y / t.clamp(top, min=1e-30)                       # a row with no winner stays 0
        self.W = self.W + self.lr * (yn.t() @ X - t.sum(yn * yn, 0).reshape(self.n, 1) * self.W)
        self.rate = (1.0 - self.rho) * self.rate + self.rho * t.mean((y > 0).to(t.float32), 0)
        self.theta = self.theta + self.homeo * (self.rate - self.k / self.n)

    def calibrate(self, texts: list, target: float = 0.06, iters: int = 16) -> float:
        """As the reference's: the gain at which ``target`` of the (input, unit) pairs spike."""
        if not self.spiking:
            return 1.0
        lo, hi = -4.0, 4.0
        for _ in range(iters):
            self.gain = float(10 ** ((lo + hi) / 2))
            lo, hi = (lo, (lo + hi) / 2) if self._share(texts) > target else ((lo + hi) / 2, hi)
        self.gain = float(10 ** ((lo + hi) / 2))
        return self._share(texts)

    def _share(self, texts: list) -> float:
        t, fired, total = self.lib, 0.0, 0
        for X in texts:
            self.start()
            Xu = unit_rows(X) if self.norm else np.asarray(X, np.float32)
            for i in range(0, len(Xu), self.chunk):
                a = self.activity(self._t(Xu[i:i + self.chunk]) @ self.W.t() - self.theta)
                fired += float(t.sum((a > 0).to(t.float32)).numpy())
                total += a.shape[0] * a.shape[1]
        return fired / max(1, total)

    def to_ref(self):
        """The card's state copied back into the reference bank (for checks); returns it."""
        r = self.ref
        r.W, r.theta, r.wins, r.steps = self.W.numpy().copy(), self.theta.numpy().copy(), self.wins.copy(), self.steps
        if not self.kmeans:
            r.rate, r.gain = self.rate.numpy().copy(), self.gain
        return r


__all__ = ["GrillyBank"]
