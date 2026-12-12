"""A1 and STG (order 0131, step 1, items 3-4): a tonotopic sheet of GIF neurons with PV+ and SST+ interneurons, and a
sparse STG layer over it. Steps of 1 ms; the nucleus's spikes are binned to it.

- **A1, excitatory:** ``PER`` neurons a channel. Each sums the bushy and chopper cells of the channels within 2 of its
  own (Gaussian weights over distance, a seeded random scale a neuron) and the octopus cells (a small broadband
  weight), through a 2 ms synapse.
- **SST+ (slow):** a channel's drive averaged over ``SST_MS`` (300 ms); ``SST`` times it is subtracted from the
  channel's drive, so a steady background is suppressed and what changes passes.
- **PV+ (fast):** one cell group a channel, driven by the drive's change in either direction (a 2 ms average against a
  10 ms one), so it fires at onsets, offsets and gaps. Its activity divides the excitatory drive (gain control):
  ``drive / (1 + PV_GAIN * pv)``.
- **STG:** ``STG`` neurons, each reading ``FAN`` random A1 neurons through depressing synapses (each A1 neuron's
  resource falls by ``U`` of itself at its spikes and recovers over ``RECOVER_MS``, 400 ms), so after a pause the
  resources are full and the layer bursts at a phrase onset. The readouts (manner, voicing, phrase onset) are linear,
  fitted by the caller.
- **The offsets:** A1's and STG's are calibrated on silence so that ``REST`` (2%) of the (ms, neuron) pairs fire at
  rest (0097's rule, here on silence, not on speech).
- **The neurons:** 0053's GIF (numpy) with one spike a step at most (``L=1``); with ``CB_GIF_CARD=1``, 0114's
  ``CardGIF`` on the card, the same bits.

Wired: STANDALONE (``cubbyllm.ear.cortex``).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ...selfimprove.gif import GIF
from .cochlea import FS

__wiring__ = "STANDALONE"

MS = FS // 1000
PER, STG, FAN, REST = 32, 1024, 64, 0.02
SST, SST_MS, PV_GAIN = 0.8, 300.0, 2.0
U, RECOVER_MS = 0.3, 400.0


def binned(spk: np.ndarray, step: int = MS) -> np.ndarray:
    """(cells, samples) -> (cells, ms) spike counts."""
    T = spk.shape[1] // step
    return spk[:, :T * step].reshape(spk.shape[0], T, step).sum(-1).astype(np.float32)


def _lp(x: np.ndarray, ms: float) -> np.ndarray:
    from scipy.signal import lfilter
    a = np.exp(-1.0 / ms)
    return lfilter([1.0 - a], [1.0, -a], x, axis=-1).astype(np.float32)


def _neurons(currents: np.ndarray, tau: float = 10.0, alpha: float = 0.01) -> np.ndarray:
    """(ms, n) currents -> (ms, n) spikes (0 or 1), one timeline."""
    from ...ops.grilly_gif import card
    if (G := card()) is not None:
        return G(L=1, tau=tau, threshold=1.0, alpha=alpha).run(currents[None])[0][0]
    return GIF(L=1, tau=tau, threshold=1.0, alpha=alpha).run(currents[None])[0][0]


@dataclass
class Sheet:
    channels: int = 64
    per: int = PER
    stg: int = STG
    fan: int = FAN
    seed: int = 131
    a1_offset: float = 0.0
    stg_offset: float = 0.0
    W: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        rng = np.random.default_rng(self.seed)
        n = self.channels * self.per
        home = np.repeat(np.arange(self.channels), self.per)
        dist = np.abs(home[:, None] - np.arange(self.channels)[None, :])
        tono = np.where(dist <= 2, np.exp(-0.5 * dist ** 2), 0.0) * rng.uniform(0.5, 1.5, (n, 1))
        from scipy.sparse import csr_matrix
        idx = rng.integers(0, n, (self.stg, self.fan))
        w = rng.uniform(0.5, 1.5, (self.stg, self.fan)) / np.sqrt(self.fan)
        self.W = {"tono": tono.astype(np.float32), "octopus": rng.uniform(0.0, 0.3, (n, 3)).astype(np.float32),
                  "stg": csr_matrix((w.reshape(-1), (np.repeat(np.arange(self.stg), self.fan), idx.reshape(-1))),
                                    shape=(self.stg, n), dtype=np.float32)}
        self.home = home

    def drive(self, nuc: dict) -> dict:
        """The nucleus's spikes -> the A1 drive by channel and its interneurons, per ms."""
        b, c, o = binned(nuc["bushy"]), binned(nuc["chopper"]), binned(nuc["octopus"])
        chan = 0.6 * b + 0.4 * c                                       # a channel's own drive, for SST+ and PV+
        sst = _lp(chan, SST_MS)
        pv = np.abs(_lp(chan, 2.0) - _lp(chan, 10.0))
        return {"b": b, "c": c, "o": o, "sst": sst, "pv": pv}

    def a1_currents(self, d: dict) -> np.ndarray:
        """-> (ms, A1 neurons) currents, before the offset."""
        tono = self.W["tono"]
        x = tono @ (0.6 * d["b"] + 0.4 * d["c"] - SST * d["sst"]) + self.W["octopus"] @ d["o"]
        x = x / (1.0 + PV_GAIN * d["pv"][self.home])
        return _lp(np.maximum(x, 0.0), 2.0).T

    def stg_currents(self, a1: np.ndarray) -> np.ndarray:
        """(ms, A1) spikes -> (ms, STG) currents through depressing synapses."""
        T, n = a1.shape
        res, rec = np.ones(n, np.float32), np.float32(1.0 / RECOVER_MS)
        eff = np.empty((T, n), np.float32)
        for t in range(T):
            eff[t] = a1[t] * res
            res = np.minimum(res + rec * (1.0 - res) - U * res * a1[t], 1.0)
        return np.asarray((self.W["stg"] @ eff.T).T, np.float32)

    def __call__(self, nuc: dict) -> dict:
        d = self.drive(nuc)
        a1 = _neurons(self.a1_currents(d) + np.float32(self.a1_offset))
        stg = _neurons(self.stg_currents(a1) + np.float32(self.stg_offset))
        return {"a1": a1.astype(np.uint8), "stg": stg.astype(np.uint8), "pv": d["pv"], "sst": d["sst"]}

    def calibrate(self, nuc: dict, iters: int = 20) -> tuple[float, float]:
        """Both offsets on a silence's nucleus output so ``REST`` of the pairs fire -> the shares reached."""
        d = self.drive(nuc)
        x = self.a1_currents(d)
        self.a1_offset = _bisect(lambda o: float(_neurons(x + np.float32(o)).mean()), iters)
        a1 = _neurons(x + np.float32(self.a1_offset))
        y = self.stg_currents(a1)
        self.stg_offset = _bisect(lambda o: float(_neurons(y + np.float32(o)).mean()), iters)
        return float(a1.mean()), float(_neurons(y + np.float32(self.stg_offset)).mean())


def _bisect(share, iters: int, lo: float = -5.0, hi: float = 5.0) -> float:
    for _ in range(iters):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if share(mid) > REST else (mid, hi)
    return (lo + hi) / 2


__all__ = ["MS", "REST", "Sheet", "binned"]
