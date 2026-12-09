"""cubbyllm/snn/register_bank.py -- a register bank that teaches itself tone (order 0111, H-S14).

``n`` units over an input code: the served word codes (``worlds.fast_words``, 10,240) one step a word, or the ear's
sentence codes (``affect.ear``, 8,192) one step a sentence. Inputs come in small chunks of one text (rows unit-normed):

    drive  = X @ W.T - theta                                   (m, n)
    y      = drive on each row's k largest, clipped at 0; 0 elsewhere     (k winners of n: the competition)
    W     += lr * (yn.T @ X - diag(sum_rows yn^2) W)          (Oja's rule, yn = y / its row's max: bounded rows)
    rate   = (1 - rho) rate + rho * (share of the chunk's rows each unit won)
    theta += homeo * (rate - k / n)                            (homeostasis: a greedy unit rises, a silent one sinks)

``spiking=True``: the drive, standardised per row and clipped at 0, times ``gain``, is the current of leaky
integrate-and-fire neurons for ``T`` steps an input, in grilly2's form (``grilly.snn.LIFNode``, soft reset, threshold
1): ``h = (1 - 1/tau) v + i``, a spike where ``h >= 1``, ``v = h - spike``. The time constant is slow and the membrane
is carried from one input to the next inside a text (a new ``read`` starts a new text). A unit's activity is its spike
count; the k largest counts win (ties by drive). The rule and the homeostasis are the same. (LIF and not 0053's GIF:
the card runs grilly2's fused LIF step, ``cubbyllm/ops/grilly_register.py``; this is its reference.)

``homeo`` is 1.0, not the design's 0.05: on a stream with one strong shared direction, 0.2 left 66% of the units
silent and one unit winning 31% of the steps (64 units, k 4; 1.0: 11% silent, 12%; 0: one unit won 99.9%).

``KMeansBank``: competition alone (online k-means): the k nearest centroids win and move toward the input,
``c += lr * (x - c)``; no Oja normalisation by activity, no homeostasis.

``learn=False`` is each class's fixed form (the control): the same drive and winners, nothing moves.

Wired: STANDALONE (order 0111's read, ``validation/exp_0111_register.py``). Nothing in serving imports it.
"""
from __future__ import annotations

import numpy as np

__wiring__ = "STANDALONE"


def unit_rows(X) -> np.ndarray:
    X = np.asarray(X, np.float32)
    return X / (np.linalg.norm(X, axis=-1, keepdims=True) + 1e-8)


class _Bank:
    def __init__(self, d: int, n: int = 1024, k: int = 32, lr: float = 0.02, seed: int = 0, chunk: int = 64,
                 norm: bool = True) -> None:
        rng = np.random.default_rng(seed)
        self.norm = bool(norm)                                 # False: the inputs keep their own size (an IDF weight)
        self.W = unit_rows(rng.standard_normal((n, d)).astype(np.float32))
        self.n, self.k, self.lr, self.chunk = int(n), int(k), float(lr), int(chunk)
        self.theta = np.zeros(self.n, np.float32)
        self.wins = np.zeros(self.n, np.int64)
        self.steps = 0

    def winners(self, score: np.ndarray) -> np.ndarray:
        """(m, n) -> (m, n) bool: each row's k largest."""
        idx = np.argpartition(-score, self.k - 1, axis=1)[:, :self.k]
        mask = np.zeros(score.shape, bool)
        np.put_along_axis(mask, idx, True, axis=1)
        return mask

    def health(self) -> dict:
        """The share of units that ever won, and the largest share of steps one unit won (k / n is the fair share)."""
        return {"units_used": float((self.wins > 0).mean()),
                "top_unit_share": float(self.wins.max() / max(1, self.steps)), "steps": int(self.steps)}

    def start(self) -> None:
        """A new text (the spiking form forgets its membrane)."""

    def read(self, X, learn: bool = True) -> np.ndarray:
        """One text's inputs (m, d) -> (m, n) activity, in chunks; ``learn`` moves the bank after each chunk."""
        X = unit_rows(X) if self.norm else np.asarray(X, np.float32)
        self.start()
        out = [self.step(X[i:i + self.chunk], learn) for i in range(0, len(X), self.chunk)]
        return np.concatenate(out) if out else np.zeros((0, self.n), np.float32)

    def _count(self, won: np.ndarray) -> None:
        self.wins += won.sum(0)
        self.steps += len(won)


class RegisterBank(_Bank):
    def __init__(self, d: int, n: int = 1024, k: int = 32, lr: float = 0.02, homeo: float = 1.0, rho: float = 0.01,
                 seed: int = 0, chunk: int = 64, spiking: bool = False, T: int = 4, tau: float = 20.0,
                 gain: float = 1.0, norm: bool = True) -> None:
        super().__init__(d, n, k, lr, seed, chunk, norm)
        self.homeo, self.rho = float(homeo), float(rho)
        self.rate = np.full(self.n, self.k / self.n, np.float32)
        self.spiking, self.T, self.gain, self.tau = bool(spiking), int(T), float(gain), float(tau)
        self.state = None

    def start(self) -> None:
        self.state = None

    def drive(self, X: np.ndarray) -> np.ndarray:
        return X @ self.W.T - self.theta

    def activity(self, drive: np.ndarray) -> np.ndarray:
        """The rows' activity before the competition: the drive, or the spike counts."""
        if not self.spiking:
            return drive
        z = drive / (drive.std(1, keepdims=True) + 1e-6)
        cur = (self.gain * np.maximum(z, 0)).astype(np.float32)
        v = np.zeros(self.n, np.float32) if self.state is None else self.state
        decay = np.float32(1.0 - 1.0 / self.tau)
        counts = np.zeros_like(cur)
        for i in range(len(cur)):                              # T steps an input, the membrane carried through
            for _ in range(self.T):
                h = decay * v + cur[i]
                s = (h >= 1.0).astype(np.float32)
                v = h - s
                counts[i] += s
        self.state = v
        return counts

    def step(self, X: np.ndarray, learn: bool = True) -> np.ndarray:
        d = self.drive(X)
        act = self.activity(d)
        key = act + 1e-3 * np.tanh(d) if self.spiking else act  # counts are integers: the drive only breaks ties
        mask = self.winners(key)
        y = np.where(mask, np.maximum(act, 0), 0).astype(np.float32)
        self._count(y > 0)
        if learn:
            self.learn(X, y)
        return y

    def learn(self, X: np.ndarray, y: np.ndarray) -> None:
        top = y.max(1, keepdims=True)
        yn = np.divide(y, top, out=np.zeros_like(y), where=top > 0)
        self.W += self.lr * (yn.T @ X - (yn * yn).sum(0)[:, None] * self.W)
        self.rate = (1 - self.rho) * self.rate + self.rho * (y > 0).mean(0)
        self.theta += self.homeo * (self.rate - self.k / self.n)

    def calibrate(self, texts: list, target: float = 0.06, iters: int = 16) -> float:
        """Spiking only: the gain at which ``target`` of the (input, unit) pairs spike over ``texts`` (bisection on a
        log scale); returns the share reached. Nothing learns here."""
        if not self.spiking:
            return 1.0
        lo, hi = -4.0, 4.0
        for _ in range(iters):
            self.gain = float(10 ** ((lo + hi) / 2))
            share = self._share(texts)
            lo, hi = (lo, (lo + hi) / 2) if share > target else ((lo + hi) / 2, hi)
        self.gain = float(10 ** ((lo + hi) / 2))
        return self._share(texts)

    def _share(self, texts: list) -> float:
        fired = total = 0
        for X in texts:
            self.start()
            Xu = unit_rows(X) if self.norm else np.asarray(X, np.float32)
            for i in range(0, len(Xu), self.chunk):
                a = self.activity(self.drive(Xu[i:i + self.chunk]))
                fired += int((a > 0).sum())
                total += a.size
        return fired / max(1, total)


class KMeansBank(_Bank):
    def step(self, X: np.ndarray, learn: bool = True) -> np.ndarray:
        sim = X @ self.W.T
        mask = self.winners(sim)
        y = np.where(mask, np.maximum(sim, 0), 0).astype(np.float32)
        self._count(mask)
        if learn:
            m = mask.astype(np.float32)
            self.W += self.lr * (m.T @ X - m.sum(0)[:, None] * self.W)
        return y


def represent(Y: np.ndarray) -> np.ndarray:
    """A text's representation: its mean activity over its inputs."""
    return Y.mean(0) if len(Y) else np.zeros(Y.shape[1], np.float32)


__all__ = ["RegisterBank", "KMeansBank", "represent", "unit_rows"]
