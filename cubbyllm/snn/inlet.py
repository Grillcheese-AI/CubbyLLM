"""cubbyllm/snn/inlet.py -- what the brain calls: every input fires the neurons first (order 0097, stage 1; H-S13).

``CB_SNN_INPUT`` (off by default; read here, by ``brain_route.BrainRoute.route`` and the server's ``/ask``): ``1`` or
``w`` fires the neurons from the word code W, ``t`` from the trunk's state T. On, every ``/turn`` and ``/ask`` input
fires them before the route, and the afferent record (which neurons fired and how often, by piece; the share; the time;
no text) goes on the route as ``afferent``, so on the turn's record. The readout of the spikes then decides what
``needs_facts`` (and the retrieval rule beside it) decided: facts or talk. Under its margin line, or with no readout
file, today's router decides and the record says ``fallback``. Exact reflexes on the text stay before it (``route``'s
"remember that ...", the help line, the identity check, a plugin's own words; here, a yes to the offer to look
something up and "look up X", which read the last reply): they fire the neurons and write the record like any turn.
Off: nothing here runs and every route is as before.

``CB_SNN_READOUT``: the readout file (default ``$CUBBY_MODELS/snn_input/readout_<w|t>.npz``, written by
``validation/exp_0097_train.py``); it carries the neurons' offset and seeds.

Wired: WIRED (``brain_route.BrainRoute.route``; ``cubby_serve/post.py``'s ``/ask``).
"""
from __future__ import annotations

import os
from typing import NamedTuple

import numpy as np

from .afferent import Neurons, TextT, TextW, fire
from .readout import Readout
from ..selfimprove.fastlearn import Settings

__wiring__ = "WIRED"


def on() -> bool:
    return os.environ.get("CB_SNN_INPUT", "").strip().lower() in ("1", "w", "t")


def arm() -> str:
    return "t" if os.environ.get("CB_SNN_INPUT", "").strip().lower() == "t" else "w"


def readout_path(a: str) -> str:
    p = os.environ.get("CB_SNN_READOUT")
    if p:
        return p
    from ..local_paths import expand
    return os.path.join(expand("$CUBBY_MODELS"), "snn_input", f"readout_{a}.npz")


def word_code(brain):
    """The word table the retrieval read uses: the first mounted world's ``enc`` (the served ``FactStore``'s)."""
    for w in getattr(brain, "worlds", {}).values():
        if getattr(w, "enc", None) is not None:
            return w.enc
    raise ValueError("CB_SNN_INPUT=w needs a world with a word table (FactStore.enc); none is mounted")


def trunk_of(brain):
    """The 450M trunk under the talk seat (``Cubby450mTalk.trunk``; else any seat's)."""
    seats = getattr(getattr(brain, "emitter", None), "adapters", {}) or {}
    for name in ("talk", *seats):
        t = getattr(seats.get(name), "trunk", None)
        if t is not None and hasattr(t, "hidden"):
            return t
    raise ValueError("CB_SNN_INPUT=t needs the 450M trunk (Cubby450mTrunk) under a seat; none is mounted")


class Inlet:
    def __init__(self, sense, neurons: Neurons, readout: Readout | None = None) -> None:
        self.sense, self.neurons, self.readout = sense, neurons, readout
        self.fired = None                                # the units that fired on the last input (order 0130, step 3)

    def fire(self, text: str, chem=None) -> tuple[np.ndarray, dict]:
        x, rec, _ = fire(self.sense, self.neurons, text, chem)
        self.fired = x > 0
        return x, rec

    def decide(self, x: np.ndarray) -> tuple[bool | None, float]:
        return self.readout.decide(x) if self.readout is not None else (None, 0.0)


def build(brain, a: str | None = None, path: str | None = None) -> Inlet:
    a = a or arm()
    path = path or readout_path(a)
    readout, n = Readout.load(path) if os.path.exists(path) else (None, {})
    k = int(n.get("neurons", Settings().neurons))
    if a == "t":
        sense = TextT(trunk_of(brain), role=str(n.get("role", "talk")), neurons=k, seed=int(n.get("seed", 0)))
    else:
        sense = TextW(word_code(brain), neurons=k, seed=int(n.get("seed", 97)))
    return Inlet(sense, Neurons(Settings(neurons=k), dense=bool(n.get("dense", False)),
                                offset=float(n.get("offset", 0.0))), readout)


def of(brain) -> Inlet:
    """The brain's inlet for the flag's arm and file, built once."""
    key = (arm(), readout_path(arm()))
    got = getattr(brain, "_snn_inlet", None)
    if got is None or got[0] != key:
        got = (key, build(brain, *key))
        brain._snn_inlet = got
    return got[1]


class Sensed(NamedTuple):
    record: dict
    facts: bool | None               # the readout's decision; None under the line or with no readout
    margin: float


def sense(brain, text: str) -> Sensed:
    """The input fires the neurons (the hormones on them); the record, and the readout's decision."""
    inl = of(brain)
    x, rec = inl.fire(text, getattr(getattr(brain, "chat", None), "chem", None))
    facts, z = inl.decide(x)
    rec.update(margin=round(z, 3), line=(round(inl.readout.line, 3) if inl.readout is not None else None),
               decided="spikes" if facts is not None else ("fallback" if inl.readout is not None else "no readout"))
    return Sensed(rec, facts, z)


def thalamus(brain, text: str, s: Sensed) -> tuple[bool, str, bool]:
    """(facts?, why, decided by the spikes?): the readout, else today's ``needs_facts`` (the reflexes that read the
    last reply first; then the fallback under the line)."""
    from ..reasoning import ask_commands
    kept = getattr(brain, "lookup_offer", None)
    if ask_commands.on() and (ask_commands.answer_to(kept, text) or ask_commands.is_command(text)):
        s.record["decided"] = "reflex"
        return (*brain.needs_facts(text), False)
    if s.facts is None:
        return (*brain.needs_facts(text), False)
    return s.facts, ("the spikes: facts" if s.facts else "the spikes: talk"), True


__all__ = ["Inlet", "Sensed", "arm", "build", "of", "on", "readout_path", "sense", "thalamus"]
