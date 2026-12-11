"""cubbyllm/ops/grilly_gif.py -- 0053's GIF neuron on the card: grilly2's ``GIFNode`` (order 0114).

``selfimprove/gif.py`` runs the neuron in numpy, one vector step at a time. grilly2's ``g2-snn-gif`` kernel runs it with
one thread a neuron through the whole timeline, each piece held ``T`` steps inside the kernel, so the
``(pieces x T, neurons)`` array numpy builds never exists. The kernel is numpy's float32 arithmetic in numpy's order
(uncontracted, correctly rounded division), so the spikes, the membrane and the threshold are the same bits.

- ``CardGIF.run``: ``gif.GIF.run``'s contract, (batch, T, n) currents -> (spikes (batch, T, n), (v, theta)).
- ``CardGIF.run_held``: (pieces, n) currents, each held ``T`` steps -> (pieces, n) counts, one timeline with its state
  carried (``afferent.Neurons.run``'s shape); with ``batch=True`` each row is its own neuron population from rest
  (fastlearn's encoder: (states, n) -> (states, n) counts).
- ``card()``: a ``CardGIF`` factory when ``CB_GIF_CARD=1`` and the grilly here has ``GIFNode``, else None (a grilly
  without it says so once, and the caller runs numpy).

Wired: WIRED (``snn/afferent.py`` and ``selfimprove/fastlearn.py`` behind ``CB_GIF_CARD=1``). Only ``ops/`` imports grilly.
"""
from __future__ import annotations

import os
import sys

import numpy as np

__wiring__ = "WIRED"

_WARNED = False


def on() -> bool:
    return os.environ.get("CB_GIF_CARD", "0") == "1"


def available() -> bool:
    """grilly2 with ``GIFNode`` importable here (a grilly without it says so once)."""
    global _WARNED
    try:
        from grilly.snn import GIFNode  # noqa: F401
        return True
    except Exception as e:                                       # grilly v1, or grilly2 before the GIF kernel
        if not _WARNED:
            print(f"CB_GIF_CARD=1, but this grilly has no GIFNode ({type(e).__name__}): numpy runs", file=sys.stderr)
            _WARNED = True
        return False


def card():
    """``CardGIF`` (the class) when the flag is on and the card's GIF is here; else None."""
    return CardGIF if on() and available() else None


class CardGIF:
    def __init__(self, L: int = 16, dt: float = 1.0, tau: float = 10.0, threshold: float = 1.0,
                 alpha: float = 0.01) -> None:
        self.L, self.tau, self.dt, self.threshold, self.alpha = int(L), float(tau), float(dt), float(threshold), float(alpha)

    def _node(self, hold: int, state, shape):
        import grilly
        from grilly.snn import GIFNode
        node = GIFNode(L=self.L, tau=self.tau, dt=self.dt, v_threshold=self.threshold, alpha=self.alpha, hold=hold)
        if state is not None:
            node.v = grilly.from_numpy(np.ascontiguousarray(state[0], np.float32).reshape(shape))
            node.theta = grilly.from_numpy(np.ascontiguousarray(state[1], np.float32).reshape(shape))
        return node

    def _go(self, x: np.ndarray, hold: int, state, shape):
        import grilly
        node = self._node(hold, state, shape)
        with grilly.no_grad():
            out = node(grilly.from_numpy(np.ascontiguousarray(x, np.float32)))
        return out.numpy(), (node.v.numpy(), node.theta.numpy())

    def run(self, currents: np.ndarray, state=None):
        """currents (batch, T, n) -> (spikes (batch, T, n), (v, theta)), as ``gif.GIF.run``."""
        c = np.asarray(currents, np.float32)
        b, _T, n = c.shape
        out, (v, th) = self._go(c.transpose(1, 0, 2), 1, state, (b, n))
        return np.ascontiguousarray(out.transpose(1, 0, 2)), (v, th)

    def run_held(self, currents: np.ndarray, T: int, state=None, batch: bool = False):
        """(pieces, n) currents held ``T`` steps each -> ((pieces, n) counts, (v, theta)). One timeline; with
        ``batch`` each row is its own population, from ``state`` or rest."""
        c = np.asarray(currents, np.float32)
        if batch:
            out, st = self._go(c[None], T, state, c.shape)
            return out[0], st
        out, st = self._go(c, T, state, (c.shape[1],))
        return out, st

