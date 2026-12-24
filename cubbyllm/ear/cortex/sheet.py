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
- **STG:** ``STG`` neurons in two populations (step 1's redo; after the human STG's onset and sustained zones):
  - **onset** (the first ``onset`` share): each reads ``FAN`` random A1 neurons through depressing synapses (each A1
    neuron's resource falls by ``U`` of itself at its spikes and recovers over ``RECOVER_MS``, 400 ms), so after a
    pause the resources are full and they burst at a phrase onset;
  - **sustained** (the rest): each has a home channel and reads ``FAN`` A1 neurons within ``band`` channels of it
    (excitatory) and ``FAN`` from the next ``2 band`` channels on each side (inhibitory, times ``surround``), through
    synapses that do not depress, its current low-passed over ``tau_sus`` ms: a spectral-contrast detector.
    With ``delays`` (ms, a multiple of 10), each of its synapses has a fixed axonal delay drawn from 0, 10, ...,
    ``delays``: a spectrotemporal pattern over its band. With ``recur`` (> 0), the population is recurrent, as a
    liquid state machine's: each neuron gets ``K_REC`` synapses from the others (a fifth of the neurons inhibitory,
    four times as strong, so excitation and inhibition balance), the spikes of one ms entering the next through a
    ``TAU_REC`` synapse; then it is stepped on the CPU (numpy GIF), whatever ``CB_GIF_CARD``.
  - **Stage B's options** (order 0131, section 11; off by default): ``u`` and ``recover_ms`` (the onset synapses'
    depression), ``onoff`` (the sustained half's second half carries the first half's weights negated, so a dip below
    the surround drives it). At their defaults the sheet is today's, bit for bit.
  - **Stage C's option** (off by default): ``tonic``, the last ``tonic`` of A1's ``PER`` neurons a channel take their
    drive without the SST subtraction, so a steady spectrum still drives them; at 0, A1 is today's, bit for bit.
  - ``onset=1.0`` is step 1's layer, bit for bit. The readouts (manner, voicing, phrase onset) are linear, fitted by
    the caller.
  - **The defaults** are step 1's redo's round pick, frozen (2026-12-14, ``hearing_0131_stg_round_2026-12-14.json``):
    an onset share of 0.5, a band of 1 channel with a surround of 0.5, ``tau_sus`` 5 ms, axonal delays up to 40 ms,
    no recurrence.
- **The offsets:** A1's and each STG population's are calibrated on silence so that ``REST`` (2%) of the (ms,
  neuron) pairs fire at rest (0097's rule, here on silence, not on speech).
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
K_REC, TAU_REC = 16, 5.0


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
    onset: float = 0.5                                   # the round's pick, frozen (order 0131, 2026-12-14)
    band: int = 1
    surround: float = 0.5
    tau_sus: float = 5.0
    sus_offset: float = 0.0
    delays: int = 40
    recur: float = 0.0
    u: float = U                                         # order 0131, section 11's stage B: the onset synapses'
    recover_ms: float = RECOVER_MS                       # depression; today's values by default
    onoff: bool = False                                  # stage B: the sustained half as ON/OFF pairs (off: today's)
    tonic: int = 0                                       # stage C: the last ``tonic`` of A1's neurons a channel
                                                         # without the SST subtraction (0: today's A1)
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
        self.n_on = int(round(self.stg * self.onset))
        self.W["stg"] = self.W["stg"][:self.n_on]                      # step 1's draws kept: A1's weights unchanged
        self.W["sus"], self.sus_home = _banded(home, self.stg - self.n_on, self.fan, self.band, self.surround,
                                               self.seed + 1)
        m, rng = self.stg - self.n_on, np.random.default_rng(self.seed + 2)
        sus = self.W["sus"].tocoo()
        lag = rng.choice(np.arange(0, self.delays + 1, 10), sus.nnz) if self.delays else np.zeros(sus.nnz, int)
        if self.onoff:                                   # the second half: the first half's weights negated, same lags
            from scipy.sparse import coo_matrix
            h, k = m // 2, sus.row < m // 2
            sus = coo_matrix((np.concatenate([sus.data[k], -sus.data[k]]),
                              (np.concatenate([sus.row[k], sus.row[k] + h]), np.concatenate([sus.col[k], sus.col[k]]))),
                             shape=sus.shape)
            lag = np.concatenate([lag[k], lag[k]])
            self.sus_home = np.concatenate([self.sus_home[:h], self.sus_home[:h], self.sus_home[2 * h:]])
            self.W["sus"] = sus.tocsr().astype(np.float32)
        self.W["by_lag"] = {int(d): _keep(sus, lag == d) for d in np.unique(lag)}
        self.W["rec"] = _recurrent(m, self.recur, self.seed + 3)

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
        if self.tonic:                                   # stage C: the tonic neurons keep the steady background
            keep = (np.arange(len(self.home)) % self.per) >= self.per - self.tonic
            x[keep] = (tono[keep] @ (0.6 * d["b"] + 0.4 * d["c"]) + self.W["octopus"][keep] @ d["o"])
        x = x / (1.0 + PV_GAIN * d["pv"][self.home])
        return _lp(np.maximum(x, 0.0), 2.0).T

    def stg_currents(self, a1: np.ndarray) -> np.ndarray:
        """(ms, A1) spikes -> (ms, STG) currents: the onset population's, then the sustained one's."""
        on = self._onset_currents(a1)
        if self.n_on == self.stg:
            return on
        x, T = a1.T.astype(np.float32), a1.shape[0]
        ff = np.zeros((self.stg - self.n_on, T), np.float32)
        for d, W in self.W["by_lag"].items():
            ff[:, d:] += np.asarray(W @ x[:, :T - d], np.float32)
        return np.concatenate([on, _lp(ff, self.tau_sus).T], axis=1)

    def _offsets(self) -> np.ndarray:
        return np.repeat(np.float32([self.stg_offset, self.sus_offset]), [self.n_on, self.stg - self.n_on])

    def stg_layer(self, a1: np.ndarray) -> np.ndarray:
        """(ms, A1) spikes -> (ms, STG) spikes (0 or 1)."""
        y, k = self.stg_currents(a1), self.n_on
        if not self.recur or k == self.stg:
            return _neurons(y + self._offsets())
        return np.concatenate([_neurons(y[:, :k] + np.float32(self.stg_offset)),
                               self._stepped(y[:, k:] + np.float32(self.sus_offset))], axis=1)

    def _stepped(self, cur: np.ndarray) -> np.ndarray:
        """(ms, sustained) feedforward currents -> spikes, the recurrent input of one ms entering the next."""
        from ...selfimprove.gif import GIF
        g, W, decay = GIF(L=1, tau=10.0, threshold=1.0, alpha=0.01), self.W["rec"], np.float32(np.exp(-1.0 / TAU_REC))
        out, state, r = np.empty_like(cur), None, np.zeros(cur.shape[1], np.float32)
        for t in range(cur.shape[0]):
            s, state = g.run((cur[t] + r)[None, None], state)
            out[t] = s[0, 0]
            r = decay * r + np.asarray(W @ out[t], np.float32)
        return out

    def calibrate_stg(self, a1: np.ndarray, iters: int = 20) -> float:
        """Each population's offset on a silence's A1 spikes -> the layer's share reached."""
        y, k = self.stg_currents(a1), self.n_on
        self.stg_offset = _bisect(lambda o: float(_neurons(y[:, :k] + np.float32(o)).mean()), iters)
        if k < self.stg:
            run = self._stepped if self.recur else _neurons
            self.sus_offset = _bisect(lambda o: float(run(y[:, k:] + np.float32(o)).mean()), iters)
        return float(self.stg_layer(a1).mean())

    def _onset_currents(self, a1: np.ndarray) -> np.ndarray:
        """(ms, A1) spikes -> (ms, onset) currents through depressing synapses."""
        T, n = a1.shape
        res, rec, u = np.ones(n, np.float32), np.float32(1.0 / self.recover_ms), np.float32(self.u)
        eff = np.empty((T, n), np.float32)
        for t in range(T):
            eff[t] = a1[t] * res
            res = np.minimum(res + rec * (1.0 - res) - u * res * a1[t], 1.0)
        return np.asarray((self.W["stg"] @ eff.T).T, np.float32)

    def __call__(self, nuc: dict) -> dict:
        d = self.drive(nuc)
        a1 = _neurons(self.a1_currents(d) + np.float32(self.a1_offset))
        stg = self.stg_layer(a1)
        return {"a1": a1.astype(np.uint8), "stg": stg.astype(np.uint8), "pv": d["pv"], "sst": d["sst"]}

    def calibrate(self, nuc: dict, iters: int = 20) -> tuple[float, float]:
        """Both offsets on a silence's nucleus output so ``REST`` of the pairs fire -> the shares reached."""
        d = self.drive(nuc)
        x = self.a1_currents(d)
        self.a1_offset = _bisect(lambda o: float(_neurons(x + np.float32(o)).mean()), iters)
        a1 = _neurons(x + np.float32(self.a1_offset))
        return float(a1.mean()), self.calibrate_stg(a1, iters)


def _banded(home: np.ndarray, m: int, fan: int, band: int, surround: float, seed: int):
    """``m`` sustained neurons -> their (m, A1) weights and home channels: ``fan`` excitatory within ``band`` channels
    of the home, ``fan`` inhibitory (times ``surround``) from the next ``2 band`` on each side. Drawn the same whatever
    ``surround``."""
    from scipy.sparse import csr_matrix
    rng = np.random.default_rng(seed)
    rows, cols, vals = [], [], []
    centres = rng.integers(0, int(home.max()) + 1, m)
    for j, c in enumerate(centres):
        d = np.abs(home - c)
        for pool, sign in ((np.flatnonzero(d <= band), 1.0), (np.flatnonzero((d > band) & (d <= 3 * band)), -surround)):
            pick = rng.choice(pool, fan, replace=len(pool) < fan)
            rows.append(np.full(fan, j)), cols.append(pick)
            vals.append(sign * rng.uniform(0.5, 1.5, fan) / np.sqrt(fan))
    if not m:
        return csr_matrix((0, len(home)), dtype=np.float32), centres
    return csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(m, len(home)),
                      dtype=np.float32), centres


def _keep(W, mask: np.ndarray):
    from scipy.sparse import csr_matrix
    return csr_matrix((W.data[mask], (W.row[mask], W.col[mask])), shape=W.shape, dtype=np.float32)


def _recurrent(m: int, g: float, seed: int):
    """(m, m) recurrent weights: ``K_REC`` sources a neuron, none itself; a fifth of the sources inhibitory (Dale: a
    source's sign is its own), four times as strong; times ``g``."""
    from scipy.sparse import csr_matrix
    if not g or m < 2:
        return csr_matrix((m, m), dtype=np.float32)
    rng = np.random.default_rng(seed)
    sign = np.where(rng.random(m) < 0.2, -4.0, 1.0)
    src = np.stack([rng.choice(np.delete(np.arange(m), i), K_REC, replace=False) for i in range(m)])
    w = g * rng.uniform(0.5, 1.5, (m, K_REC)) / np.sqrt(K_REC) * sign[src]
    return csr_matrix((w.reshape(-1), (np.repeat(np.arange(m), K_REC), src.reshape(-1))), shape=(m, m), dtype=np.float32)


def _bisect(share, iters: int, lo: float = -5.0, hi: float = 5.0) -> float:
    for _ in range(iters):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if share(mid) > REST else (mid, hi)
    return (lo + hi) / 2


__all__ = ["MS", "REST", "Sheet", "binned"]
