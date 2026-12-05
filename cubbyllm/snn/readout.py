"""cubbyllm/snn/readout.py -- the linear readout over a turn's spikes: facts or talk (order 0097, stage 1).

A logistic readout over ``afferent.features`` (each neuron's mean activity over the turn), the features standardised by
the train side's mean and spread. Its teacher is today's router (``BrainRoute.needs_facts``, the fact rule on); it is fit
on train-side turns only. Its **margin line** is set on a train-side split it was not fit on: the smallest |logit| at
which the turns above it agree with the teacher on at least ``agree`` of them. Under the line, today's router decides
and the turn counts as a fallback.

The file (``save`` / ``load``, an ``.npz``) holds the readout, the line and what built the neurons (the sense, the
offset, the seeds), so the served brain fires the same neurons the readout was fit on.

Wired: WIRED (``snn.inlet``).
"""
from __future__ import annotations

import numpy as np

__wiring__ = "WIRED"


def _sig(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


class Readout:
    def __init__(self, w: np.ndarray, b: float, mu: np.ndarray, sd: np.ndarray, line: float = 0.0,
                 meta: dict | None = None) -> None:
        self.w, self.b = np.asarray(w, np.float32), float(b)
        self.mu, self.sd = np.asarray(mu, np.float32), np.asarray(sd, np.float32)
        self.line, self.meta = float(line), dict(meta or {})

    def logit(self, X: np.ndarray) -> np.ndarray:
        X = (np.asarray(X, np.float32) - self.mu) / self.sd
        return X @ self.w + self.b

    def decide(self, x: np.ndarray) -> tuple[bool | None, float]:
        """One turn's features -> (facts?, the margin); None when the margin is under the line (today's router)."""
        z = float(self.logit(np.asarray(x, np.float32)[None])[0])
        return (z > 0 if abs(z) >= self.line else None), z

    @classmethod
    def fit(cls, X: np.ndarray, y: np.ndarray, l2: float = 1e-2, steps: int = 400,
            meta: dict | None = None) -> "Readout":
        """Full-batch accelerated gradient descent (Nesterov) on the class-balanced mean log loss plus ``l2``. The step
        is 1 / the loss's smoothness bound (a quarter of the largest class weight times the features' top eigenvalue,
        by power iteration, plus ``l2``), so features as correlated as a projected trunk state converge as sparse
        spikes do; a fixed step of 0.5 left the T arm's dense control at chance (2026-12-05)."""
        X, y = np.asarray(X, np.float32), np.asarray(y, np.float32)
        mu, sd = X.mean(0), X.std(0) + 1e-3
        Z = (X - mu) / sd
        pos = max(1.0, float(y.sum()))
        neg = max(1.0, float(len(y) - y.sum()))
        cw = np.where(y > 0, len(y) / (2 * pos), len(y) / (2 * neg)).astype(np.float32)
        v = np.random.default_rng(0).standard_normal(Z.shape[1]).astype(np.float32)
        for _ in range(30):
            v = Z.T @ (Z @ v) / len(y)
            top = float(np.linalg.norm(v))
            v /= top
        lr = 1.0 / (0.25 * float(cw.max()) * (top + 1.0) + l2)      # +1: the bias's direction
        w, b = np.zeros(X.shape[1], np.float32), 0.0
        w0, b0 = w.copy(), b
        for k in range(steps):
            m = k / (k + 3.0)
            wy, by = w + m * (w - w0), b + m * (b - b0)
            g = (_sig(Z @ wy + by) - y) * cw
            w0, b0 = w, b
            w = wy - np.float32(lr) * ((Z.T @ g) / len(y) + l2 * wy)
            b = by - lr * float(g.mean())
        return cls(w.astype(np.float32), b, mu, sd, 0.0, meta)

    def set_line(self, X: np.ndarray, y: np.ndarray, agree: float = 0.98) -> dict:
        """The smallest margin at which the turns at or above it agree with the teacher on ``agree`` of them
        (on a split the readout was not fit on); what it gives there."""
        z = self.logit(X)
        y = np.asarray(y) > 0
        order = np.argsort(-np.abs(z))
        ok = ((z[order] > 0) == y[order]).astype(np.float64)
        acc = np.cumsum(ok) / np.arange(1, len(ok) + 1)
        good = np.flatnonzero(acc >= agree)
        k = int(good.max()) + 1 if len(good) else 0
        self.line = float(np.abs(z[order[k - 1]])) if k else float("inf")
        return {"line": self.line, "agree": agree, "decided": k, "of": int(len(z)),
                "agree_reached": float(acc[k - 1]) if k else None, "all_agree": float(ok.mean()) if len(ok) else None}

    def save(self, path: str, **neurons) -> None:
        np.savez(path, w=self.w, b=np.float64(self.b), mu=self.mu, sd=self.sd, line=np.float64(self.line),
                 meta=np.array(repr(self.meta)), **{f"n_{k}": np.asarray(v) for k, v in neurons.items()})

    @classmethod
    def load(cls, path: str) -> tuple["Readout", dict]:
        """(the readout, what built its neurons: ``sense``, ``offset``, ``dense``, ``seed``, ...)."""
        import ast
        z = np.load(path, allow_pickle=False)
        meta = ast.literal_eval(str(z["meta"]))
        neurons = {k[2:]: z[k].item() if z[k].ndim == 0 else z[k] for k in z.files if k.startswith("n_")}
        return cls(z["w"], float(z["b"]), z["mu"], z["sd"], float(z["line"]), meta), neurons


__all__ = ["Readout"]
