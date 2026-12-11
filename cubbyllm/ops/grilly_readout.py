"""cubbyllm/ops/grilly_readout.py -- order 0112's tone readouts on the card: grilly2, written as torch.

Readouts over fixed feature vectors (one row a text; the caller unit-norms them), ``C`` classes, in torch's API only,
so the same code runs on grilly2 (``import grilly``, the default) or on torch (``lib=torch``):

- ``mean``: each class's mean row, unit-normed; the nearest class mean (cosine) wins (0111's readout).
- ``ear``: the ``ear``'s rule (``affect/ear.py``), one direction a class. A text's score for class c is
  ``tanh(w_c . x + b_c)``, its target +1 for its own class and -1 for the others; teaching adds the surprise,
  ``w += lr * (target - score) x`` (``b`` at 5% of that), in small batches in the order given, one pass and no epochs,
  and the readout is the mean of ``w`` over the pass (an averaged learner, as the ear keeps its running mean).
- ``logreg``: multinomial logistic regression, full-batch gradient descent with weight decay; ``fit`` keeps the
  weights at each step listed in ``checkpoints`` so one run can be read at several lengths.

Wired: WIRED behind ``CB_TONE_READ=1`` (order 0113: ``affect/tone_read.py`` scores with ``from_weights``); order
0112's read (``validation/exp_0112_tone.py``) fits with it. Only ``cubbyllm/ops/`` imports grilly.
"""
from __future__ import annotations

import numpy as np

__wiring__ = "WIRED"
METHODS = ("mean", "ear", "logreg")


class Readout:
    def __init__(self, method: str, n_classes: int, lib=None, lr: float = 16.0, steps: int = 1000, wd: float = 1e-4,
                 ear_lr: float = 0.3, batch: int = 8) -> None:
        if method not in METHODS:
            raise ValueError(f"method must be one of {METHODS}, not {method!r}")
        if lib is None:
            import grilly as lib
        self.t, self.method, self.C = lib, method, int(n_classes)
        self.lr, self.steps, self.wd, self.ear_lr, self.batch = float(lr), int(steps), float(wd), float(ear_lr), int(batch)
        self.W = self.b = None
        self.kept: dict = {}

    def _x(self, X):
        return self.t.tensor(np.ascontiguousarray(X, np.float32))

    def _onehot(self, y) -> np.ndarray:
        Y = np.zeros((len(y), self.C), np.float32)
        Y[np.arange(len(y)), np.asarray(y, int)] = 1.0
        return Y

    def fit(self, X: np.ndarray, y, checkpoints: tuple = ()) -> "Readout":
        getattr(self, "_fit_" + self.method)(X, np.asarray(y, int), tuple(checkpoints))
        return self

    def _fit_mean(self, X, y, _c) -> None:
        t = self.t
        Y = self._x(self._onehot(y))
        M = Y.t() @ self._x(X) / t.clamp(t.sum(Y, 0).reshape(self.C, 1), min=1.0)
        self.W = M / t.clamp(t.sqrt(t.sum(M * M, 1, keepdim=True)), min=1e-8)
        self.b = t.tensor(np.zeros(self.C, np.float32))

    def _fit_ear(self, X, y, _c) -> None:
        t = self.t
        d = X.shape[1]
        W, b = self._x(np.zeros((self.C, d))), self._x(np.zeros(self.C))
        Wsum, bsum, n = self._x(np.zeros((self.C, d))), self._x(np.zeros(self.C)), 0
        T = 2.0 * self._onehot(y) - 1.0
        for i in range(0, len(X), self.batch):
            Xb, Tb = self._x(X[i:i + self.batch]), self._x(T[i:i + self.batch])
            err = Tb - t.tanh(Xb @ W.t() + b)
            W = W + self.ear_lr * (err.t() @ Xb) / Xb.shape[0]
            b = b + 0.05 * self.ear_lr * t.mean(err, 0)
            Wsum, bsum, n = Wsum + W, bsum + b, n + 1
        self.W, self.b = Wsum / max(1, n), bsum / max(1, n)

    def _fit_logreg(self, X, y, checkpoints) -> None:
        t = self.t
        Xt, Y = self._x(X), self._x(self._onehot(y))
        W, b = self._x(np.zeros((self.C, X.shape[1]))), self._x(np.zeros(self.C))
        n = float(len(X))
        last = max([self.steps, *checkpoints])
        for s in range(1, last + 1):
            G = t.softmax(Xt @ W.t() + b, dim=1) - Y
            W = W - self.lr * ((G.t() @ Xt) / n + self.wd * W)
            b = b - self.lr * t.mean(G, 0)
            if s in checkpoints:
                self.kept[s] = (W, b)
        self.W, self.b = self.kept.get(self.steps, (W, b)) if self.steps in checkpoints else (W, b)

    @classmethod
    def from_weights(cls, W: np.ndarray, b: np.ndarray, lib=None) -> "Readout":
        """A fitted readout's weights (``W`` classes x features, ``b``) on the card, to score with (order 0113)."""
        r = cls("logreg", len(b), lib=lib)
        r.W, r.b = r._x(W), r._x(b)
        return r

    def weights(self) -> tuple:
        """``(W, b)`` as numpy arrays, to keep."""
        return np.asarray(self.W.numpy(), np.float32), np.asarray(self.b.numpy(), np.float32)

    def use(self, step: int) -> "Readout":
        """logreg: read with the weights kept at ``step``."""
        self.W, self.b = self.kept[step]
        return self

    def scores(self, X: np.ndarray) -> np.ndarray:
        return (self._x(X) @ self.W.t() + self.b).numpy()

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.scores(X).argmax(1)


def accuracy(pred, y) -> float:
    return float(np.mean(np.asarray(pred) == np.asarray(y))) if len(y) else 0.0


def per_class(pred, y, n_classes: int) -> list:
    """Each class's recall (its share of its own texts read right); None for a class with no texts."""
    pred, y = np.asarray(pred), np.asarray(y)
    return [round(float(np.mean(pred[y == c] == c)), 4) if (y == c).any() else None for c in range(n_classes)]


def confusion(pred, y, n_classes: int) -> list:
    M = np.zeros((n_classes, n_classes), int)
    np.add.at(M, (np.asarray(y, int), np.asarray(pred, int)), 1)
    return M.tolist()


__all__ = ["METHODS", "Readout", "accuracy", "confusion", "per_class"]
