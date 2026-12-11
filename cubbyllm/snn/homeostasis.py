"""cubbyllm/snn/homeostasis.py -- balance in the neurons (order 0130, step 3; H-S17). Both flags off by default.

**The brake** (``CB_SNN_HOMEOSTASIS=1``), after group III mGluRs bound by ELFN across the synapse (Martemyanov lab,
*Science Advances*, news of 2026-10-09): the binding grows stronger when the receptor is active, a feedback that tunes
how strong signalling gets. Here each population's input gain is ``exp(-b)`` on its currents (the offset is left as
calibrated: ``g * x + offset``):
- the receptor sees the population's firing share through a moving average over ``tau`` pieces, starting at the rest
  share, so a cut's burst of a few frames barely moves it while a drift over seconds does;
- above the band (``hi``), ``b`` rises at ``up`` times the overshoot, times ``1 + b``: the binding strengthens with its
  own activation, so a surge is caught fast;
- below the band (``lo``), ``b`` falls at ``down`` (slower) times the shortfall: a lull is released slowly. ``b`` may go
  below 0, the tonic brake released (gain up to ``exp(-b_min)``);
- inside the band nothing moves, so a population already in its working range runs exactly as calibrated.
It runs online, piece by piece, in place of the one-off calibration; the offset calibrated once stays frozen.

**Unit survival** (``CB_UNIT_SURVIVAL=1``), after CREB and Bcl-2 against Bax and caspases. Each neuron keeps a balance
in [0, 1]: it loses ``loss`` a piece while it has been saturated (at ``L`` every step) for ``sat`` pieces in a row, or
silent for ``silent`` pieces in a row; it gains ``consolidate``'s amount when the host says its firing was followed by
a certified answer or a correct readout. Below ``floor`` the unit goes latent: its counts leave the output (the
readout), its state is kept (``latent_state``, and on disk with ``save``), and it keeps running in the shadow. When
its shadow counts sit in the working range (fired, not saturated) for ``revive`` pieces in a row, the input that fed
it has returned: it is revived at ``revived`` balance. Nothing is ever deleted (Nick's "shadow memory", 2026-11-04).

These are models after the biology, named as such. The rates are parameters, stated here, not fitted to the held
clips.

The host's word, wired: ``after_turn`` (``brain._turn``, under ``CB_UNIT_SURVIVAL=1``) consolidates the text neurons
that fired on a turn whose verdict (0127's ``outcomes.verdict``) is certified. The eye has no such word: there only the
losses and the revival run. A correct readout is known only where labels are (0097's training), not where Cubby serves.

Wired: WIRED (``snn.afferent.Neurons.run`` when either flag is on; ``brain._turn`` calls ``after_turn``).
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field

import numpy as np

__wiring__ = "WIRED"


def brake_on() -> bool:
    return os.environ.get("CB_SNN_HOMEOSTASIS") == "1"


def survival_on() -> bool:
    return os.environ.get("CB_UNIT_SURVIVAL") == "1"


def on() -> bool:
    return brake_on() or survival_on()


@dataclass
class Brake:
    rest: float = 0.02
    lo: float = 0.02 / 1.5
    hi: float = 0.02 * 1.5
    tau: float = 30.0                 # pieces the receptor averages over (3 s of 0110's frames)
    up: float = 0.02                  # binding a piece at the band's edge times the overshoot, times 1 + b
    down: float = 0.005               # release a piece times the shortfall
    b_min: float = -1.5
    b_max: float = 5.0
    b: float = 0.0
    a: float | None = None
    trace: list = field(default_factory=list)

    @property
    def gain(self) -> float:
        return math.exp(-self.b)

    def step(self, share: float) -> None:
        if self.a is None:
            self.a = self.rest            # the receptor starts at its set point: a fresh membrane's first pieces fire
        self.a += (share - self.a) / self.tau             # high, and would wind the brake up
        if self.a > self.hi:
            self.b += self.up * (self.a / self.hi - 1.0) * (1.0 + max(self.b, 0.0))
        elif self.a < self.lo:
            self.b -= self.down * (1.0 - self.a / self.lo)
        self.b = min(self.b_max, max(self.b_min, self.b))


@dataclass
class Survival:
    n: int
    L: int = 16
    T: int = 8
    sat: int = 10                     # pieces at L every step before it costs (1 s of 0110's frames)
    silent: int = 3000                # pieces with no spike before it costs (5 minutes)
    loss: float = 0.002               # a piece, while either lasts
    floor: float = 0.2
    revive: int = 5                   # pieces in the working range, in a row, to come back
    revived: float = 0.5
    events: list = field(default_factory=list)

    def __post_init__(self) -> None:
        self.balance = np.ones(self.n, np.float32)
        self.latent = np.zeros(self.n, bool)
        self.sat_run = np.zeros(self.n, np.int32)
        self.silent_run = np.zeros(self.n, np.int32)
        self.good_run = np.zeros(self.n, np.int32)
        self.state = {}                                    # a latent unit's (v, theta) when it was retired
        self.seen = 0

    def step(self, counts: np.ndarray, v=None, theta=None) -> np.ndarray:
        """One piece's counts (n,) -> the counts the readout sees (a latent unit's zeroed)."""
        full, none = counts >= self.L * self.T, counts <= 0
        self.sat_run = np.where(full, self.sat_run + 1, 0)
        self.silent_run = np.where(none, self.silent_run + 1, 0)
        hurt = (self.sat_run >= self.sat) | (self.silent_run >= self.silent)
        self.balance = np.where(hurt & ~self.latent, np.maximum(self.balance - self.loss, 0.0), self.balance)
        self.good_run = np.where(~full & ~none, self.good_run + 1, 0)
        back = self.latent & (self.good_run >= self.revive)
        if back.any():
            self.latent[back], self.balance[back] = False, self.revived
            for i in np.flatnonzero(back):
                self.state.pop(int(i), None)
            self.events.append({"piece": self.seen, "revived": int(back.sum())})
        gone = ~self.latent & (self.balance < self.floor)
        if gone.any():
            self.latent[gone] = True
            for i in np.flatnonzero(gone):
                self.state[int(i)] = (float(v[i]) if v is not None else None, float(theta[i]) if theta is not None else None)
            self.events.append({"piece": self.seen, "retired": int(gone.sum())})
        self.seen += 1
        return np.where(self.latent, 0, counts).astype(counts.dtype)

    def consolidate(self, fired: np.ndarray, amount: float = 0.05) -> None:
        """The host's word that these units' firing was followed by a certified answer or a correct readout."""
        self.balance = np.where(fired, np.minimum(self.balance + amount, 1.0), self.balance).astype(np.float32)

    def latent_state(self) -> dict:
        return {"latent": [int(i) for i in np.flatnonzero(self.latent)], "state": {str(k): v for k, v in self.state.items()},
                "balance": [round(float(x), 4) for x in self.balance]}

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.latent_state(), f)

    def report(self) -> dict:
        return {"latent": int(self.latent.sum()), "retired": sum(e.get("retired", 0) for e in self.events),
                "revived": sum(e.get("revived", 0) for e in self.events), "pieces": self.seen}


class Homeostasis:
    """The brake (per population) and survival (per neuron) on one ``Neurons``; their state lasts across runs."""

    def __init__(self, n: int, L: int, T: int, rest: float, brake: bool | None = None, survival: bool | None = None):
        self.brake_on = brake_on() if brake is None else brake
        self.survival_on = survival_on() if survival is None else survival
        self.rest, self.brakes = rest, {}
        self.survival = Survival(n, L, T) if self.survival_on else None

    def brake(self, group) -> Brake:
        if group not in self.brakes:
            self.brakes[group] = Brake(rest=self.rest, lo=self.rest / 1.5, hi=self.rest * 1.5)
        return self.brakes[group]

    def run(self, step, currents: np.ndarray, offset: float, groups=None, every: int = 1) -> np.ndarray:
        """``step(block (k, n) currents, state) -> (counts (k, n), state)`` over the pieces, ``every`` at a time; the
        gain of each piece's population from its brake, updated after each block from that block's share."""
        c = np.asarray(currents, np.float32)
        out, state = np.empty_like(c), None
        g = np.zeros(len(c), np.int64) if groups is None else np.asarray(groups)
        for a in range(0, len(c), every):
            blk, grp = c[a:a + every], g[a:a + every]
            if self.brake_on:
                gains = np.array([self.brake(int(x)).gain for x in grp], np.float32)[:, None]
                blk = blk * gains
            counts, state = step(blk + np.float32(offset), state)
            if self.brake_on:
                for x in np.unique(grp):
                    br = self.brake(int(x))
                    br.step(float((counts[grp == x] > 0).mean()))
                    br.trace.append(round(br.b, 4))
            if self.survival is not None:
                v, th = (state[0].reshape(-1), state[1].reshape(-1)) if state is not None else (None, None)
                counts = np.stack([self.survival.step(r, v, th) for r in counts])
            out[a:a + len(blk)] = counts
        return out

    def report(self) -> dict:
        rep = {}
        if self.brake_on:
            rep["brake"] = {str(k): {"b": round(b.b, 4), "gain": round(b.gain, 4), "a": round(b.a or 0.0, 5),
                                     "b_min_seen": min(b.trace) if b.trace else 0.0, "b_max_seen": max(b.trace) if b.trace else 0.0}
                            for k, b in self.brakes.items()}
        if self.survival is not None:
            rep["survival"] = self.survival.report()
        return rep


def after_turn(brain, rec: dict, amount: float = 0.05) -> bool:
    """A certified turn consolidates the text neurons that fired on it (the inlet's last input). -> whether it did."""
    from ..affect.outcomes import verdict
    got = getattr(brain, "_snn_inlet", None)
    inl = got[1] if got else None
    homeo = getattr(getattr(inl, "neurons", None), "homeo", None)
    if verdict(rec) != "certified" or homeo is None or homeo.survival is None or getattr(inl, "fired", None) is None:
        return False
    homeo.survival.consolidate(inl.fired, amount)
    return True


__all__ = ["Brake", "Homeostasis", "Survival", "after_turn", "brake_on", "on", "survival_on"]
