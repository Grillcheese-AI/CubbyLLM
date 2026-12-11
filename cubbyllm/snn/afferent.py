"""cubbyllm/snn/afferent.py -- the SNN input's senses, neurons and record (order 0097, stage 1; H-S13).

A sense gives ``current(input) -> Current``: ``rows`` (pieces, neurons), one row a piece of the input (a word for W, a
token for T); ``pieces``, each row's index in the input (the map back); ``times``, each row's time in seconds when the
sense has a timeline (stage 2's eye and ear), else None. The neurons see each row for ``T`` steps, so step ``s`` came
from row ``s // T``. Text is the one sense built here.

- **W** (``TextW``): each word's code from the word table the retrieval read already uses (``worlds.fast_words``,
  the served ``FactStore.enc``: the table vector, else the word's signal code), rms-normalised, through a fixed random
  projection to the neurons. Sparse: each neuron sums 16 of the code's 10,240 entries with a seeded sign (a dense
  8,192 x 10,240 matrix would be 335 MB on the served brain; the sparse one is 1 MB; 16 and not 64 for the time: 64
  took 15 to 20 ms a turn on this CPU).
- **T** (``TextT``): the trunk's own state at each token (``Cubby450mTrunk.hidden``: the adapter's output, what the
  role's head reads) through 0053's encoder projection (``selfimprove.fastlearn.Encoder.W``, the same seed and size).

The neurons are 0053's GIF (``selfimprove.gif.GIF``), 8,192 of them, one timeline over the turn (the state carries from
piece to piece), with one current offset calibrated on train-side turns so that ``rest`` (2%) of the (piece, neuron)
pairs fire. The hormones act on them by the rules that exist, taken against the resting body: the threshold through
``modulate_threshold``, the time constant through ``modulate_tau``, each divided by its value at the quiescent state,
so at rest the neurons are exactly the unmodulated ones. ``dense=True``: the same currents and no neurons (0053's
size-matched control).

Wired: WIRED (``snn.inlet``).
"""
from __future__ import annotations

import math
import re
import time
from typing import NamedTuple

import numpy as np

from ..selfimprove.fastlearn import Encoder, Settings
from ..selfimprove.gif import GIF

__wiring__ = "WIRED"
_WORD = re.compile(r"[^a-z0-9]+")


class Current(NamedTuple):
    rows: np.ndarray                 # (pieces, neurons) float32
    pieces: list                     # each row's index in the input
    times: list | None = None        # each row's time in seconds, for a sense on a timeline


def words(text: str) -> list[str]:
    """The word table's serving unit (``fast_words.split_words``' rule), in order and with repeats."""
    return [w for w in _WORD.split((text or "").lower()) if len(w) >= 2]


def _rms(X: np.ndarray) -> np.ndarray:
    return X / np.sqrt((X * X).mean(-1, keepdims=True) + 1e-6)


class TextW:
    name = "w"

    def __init__(self, enc, neurons: int = 8192, fan_in: int = 16, seed: int = 97) -> None:
        self.enc, d = enc, enc.k * enc.l
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, d, (neurons, fan_in))
        sign = (rng.choice(np.array([-1.0, 1.0], np.float32), (neurons, fan_in)) / math.sqrt(fan_in)).astype(np.float32)
        self.idx, self.sign = np.ascontiguousarray(idx.T), np.ascontiguousarray(sign.T)   # (fan_in, neurons)
        self.neurons = neurons

    def codes(self, text: str) -> np.ndarray:
        ws = words(text)
        if not ws:
            return np.zeros((0, self.enc.k * self.enc.l), np.float32)
        return _rms(np.stack([self.enc.encode(w).reshape(-1) for w in ws]).astype(np.float32))

    def current(self, text: str) -> Current:
        XT = np.ascontiguousarray(self.codes(text).T)    # (d, pieces): one gather a fan-in slot, in its order
        Y = np.zeros((self.neurons, XT.shape[1]), np.float32)
        for j in range(len(self.idx)):
            Y += XT[self.idx[j]] * self.sign[j][:, None]
        return Current(np.ascontiguousarray(Y.T), list(range(XT.shape[1])))


class TextT:
    name = "t"

    def __init__(self, trunk, role: str = "talk", neurons: int = 8192, seed: int = 0, max_tokens: int = 256) -> None:
        self.trunk, self.role, self.max_tokens = trunk, role, max_tokens
        self.neurons, self.seed, self.W = neurons, seed, None   # 0053's projection (neurons, d), at the first state

    def current(self, text: str) -> Current:
        ids = self.trunk.tokenizer.encode(text or "").ids
        start = max(0, len(ids) - self.max_tokens)
        ids = ids[start:]
        if not ids:
            return Current(np.zeros((0, self.neurons), np.float32), [])
        H = np.asarray(self.trunk.hidden(self.role, ids), np.float32).reshape(len(ids), -1)
        if self.W is None:
            self.W = Encoder(H.shape[1], Settings(neurons=self.neurons), seed=self.seed).W
        return Current((_rms(H) @ self.W.T).astype(np.float32), list(range(start, start + len(ids))))


class Neurons:
    """0053's GIF over a sense's currents, one timeline a turn; ``offset`` calibrated so ``rest`` of the pairs fire."""

    def __init__(self, s: Settings | None = None, dense: bool = False, offset: float = 0.0) -> None:
        self.s, self.dense, self.offset = s or Settings(), dense, float(offset)

    def modulation(self, chem=None) -> tuple[float, float]:
        """(threshold, tau): 1 and 0053's tau at the resting body, scaled by the hormones' rules against it."""
        if chem is None:
            return 1.0, self.s.gif_tau
        from ..affect.neurochem import Neurochemistry
        rest = Neurochemistry()                          # starts at the quiescent state
        th = chem.modulate_threshold(1.0) / rest.modulate_threshold(1.0)
        tau = self.s.gif_tau * chem.modulate_tau(1.0) / rest.modulate_tau(1.0)
        return th, tau

    def run(self, currents: np.ndarray, chem=None, chunk: int = 1024, groups=None, balance: bool | None = None) -> np.ndarray:
        """(pieces, neurons) currents -> (pieces, neurons) activity: each piece's spike count over its T steps. One
        timeline, run `chunk` pieces at a time with the neurons' state carried over (the same numbers as one pass;
        an hour of frames would not fit in memory at once). With ``CB_SNN_HOMEOSTASIS=1`` or ``CB_UNIT_SURVIVAL=1``
        (order 0130, step 3; ``balance=False`` forces them off, as calibration does) the pieces run one at a time under
        `homeostasis`: each population's brake (``groups``: a population a row, default one) and each unit's
        survival, their state kept on this ``Neurons`` across runs."""
        from . import homeostasis as H
        if (H.on() if balance is None else balance) and not self.dense and len(currents):
            return self._balanced(np.asarray(currents, np.float32), chem, groups)
        c = np.asarray(currents, np.float32) + np.float32(self.offset)
        if self.dense or not len(c):
            return c
        th, tau = self.modulation(chem)
        from ..ops.grilly_gif import card                # CB_GIF_CARD=1: the card's GIF, the same bits (order 0114)
        if (G := card()) is not None:
            return G(L=self.s.L, tau=tau, threshold=th, alpha=self.s.alpha).run_held(c, self.s.T)[0]
        gif, state, out = GIF(L=self.s.L, tau=tau, threshold=th, alpha=self.s.alpha), None, []
        for a in range(0, len(c), chunk):
            part = c[a:a + chunk]
            steps = np.repeat(part, self.s.T, axis=0)[None]   # (1, pieces * T, neurons): step s from row s // T
            spikes, state = gif.run(steps, state)
            out.append(spikes[0].reshape(len(part), self.s.T, -1).sum(1))
        return np.concatenate(out)

    def _balanced(self, c: np.ndarray, chem, groups) -> np.ndarray:
        from . import homeostasis as H
        from ..ops.grilly_gif import card
        if getattr(self, "homeo", None) is None:
            self.homeo = H.Homeostasis(c.shape[1], self.s.L, self.s.T, self.s.rest)
        th, tau = self.modulation(chem)
        G = card()
        if G is not None:                                # beside 0114's kernel: its state carried block to block
            g = G(L=self.s.L, tau=tau, threshold=th, alpha=self.s.alpha)
            def step(blk, state):
                return g.run_held(blk, self.s.T, state)
        else:
            gif = GIF(L=self.s.L, tau=tau, threshold=th, alpha=self.s.alpha)
            def step(blk, state):
                spikes, state = gif.run(np.repeat(blk, self.s.T, axis=0)[None], state)
                return spikes[0].reshape(len(blk), self.s.T, -1).sum(1), state
        return self.homeo.run(step, c, self.offset, groups)

    def share(self, turns: list[np.ndarray]) -> float:
        """The share of (piece, neuron) pairs that fire over the turns' currents (with no brake: what the offset does)."""
        fired = sum(float((self.run(t, balance=False) > 0).sum()) for t in turns if len(t))
        return fired / max(1, sum(t.size for t in turns if len(t)))

    def calibrate(self, turns: list[np.ndarray], iters: int = 24, lo: float = -20.0, hi: float = 20.0) -> float:
        """The offset at which ``rest`` of the (piece, neuron) pairs fire over ``turns`` (bisection); the share
        reached. The dense control keeps the offset at 0."""
        if self.dense:
            return 1.0
        for _ in range(iters):
            self.offset = (lo + hi) / 2
            lo, hi = (lo, self.offset) if self.share(turns) > self.s.rest else (self.offset, hi)
        self.offset = (lo + hi) / 2
        return self.share(turns)


def features(act: np.ndarray) -> np.ndarray:
    """What the readout reads: each neuron's mean activity over the turn's pieces (zeros for an empty turn)."""
    return act.mean(0).astype(np.float32) if len(act) else np.zeros(act.shape[-1], np.float32)


def record(act: np.ndarray, cur: Current, sense: str, ms: float, dense: bool = False, top: int = 32) -> dict:
    """The afferent record: which neurons fired and how often, by piece; the share that fired; the time. No text:
    pieces are indices into the input."""
    n = int(act.shape[-1])
    if dense:                                        # the control has no spikes: its size only
        return {"sense": "text", "encoder": sense, "dense": True, "neurons": n, "pieces": int(len(act)), "ms": round(ms, 2)}
    fired = act > 0
    tot = act.sum(0)
    order = np.argsort(-tot)[:top]
    rec = {"sense": "text", "encoder": sense, "neurons": n, "pieces": int(len(act)), "spikes": int(act.sum()),
           "share": round(float(fired.mean()), 4) if act.size else 0.0,
           "share_any": round(float(fired.any(0).mean()), 4) if act.size else 0.0,
           "by_piece": [{"piece": int(p), "fired": int(f.sum()), "spikes": int(a.sum()),
                         "neurons": [int(i) for i in np.flatnonzero(f)][:top]} for p, f, a in zip(cur.pieces, fired, act)],
           "top": [[int(i), int(tot[i])] for i in order if tot[i] > 0], "ms": round(ms, 2)}
    if cur.times is not None:
        for r, t in zip(rec["by_piece"], cur.times):
            r["t"] = float(t)
    return rec


def fire(sense, neurons: Neurons, text: str, chem=None) -> tuple[np.ndarray, dict, np.ndarray]:
    """One input through the sense and the neurons -> (the readout's features, the record, the activity)."""
    t = time.perf_counter()
    cur = sense.current(text)
    act = neurons.run(cur.rows, chem)
    return features(act), record(act, cur, sense.name, 1000 * (time.perf_counter() - t), neurons.dense), act


__all__ = ["Current", "Neurons", "TextT", "TextW", "features", "fire", "record", "words"]
