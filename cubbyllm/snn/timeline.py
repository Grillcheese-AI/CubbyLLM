"""The SNN timeline (order 0110, step 1, behind ``CB_SNN_TIMELINE=1``): what Cubby sees and what it hears, on one
timeline into 0097's neurons, bound by scene on the watch record.

- **The eye** (`Eye`): each frame the bridge read (`eye_runner.py --frames`: its time, its change, the valence and
  arousal the analyzer met) -> a row of currents through a fixed random up-projection (seeded; the same frames give the
  same current, byte for byte). The change is scaled by ``gain`` so a cut stands out of the valence and arousal, which
  move slowly.
- **The ear** (`Ear`): 0098's timed words through stage 1's W encoder (`afferent.TextW`), each word at its time (a
  cue's words spread evenly over the cue).
- **Each sense at the rest share** (`ear_scale`, 0110 step 2): the words' currents are scaled so that their rows fire
  at 0097's 2% on the merged run, the frames' offset kept. With the frames' offset alone the hour's words fired at
  8.4% against the frames' 1.5%. A lower offset for the words (`ear_offset`), alone or bisected jointly with the
  frames', reached 2% too, but it pulled the shared membrane down and the cuts were missed (calibration clips: 69/78
  and 62/78 found, against 76/78 scaled).
- **One timeline** (`merge`): the rows of both, ordered by time (a frame before a word at the same time), into one
  `afferent.Neurons` run, so a word lands on the membrane the frames before it left. Gaps between rows are not
  modelled: a row is a row, wherever it sits in time.
- **The record** (`bind`): between two cuts of the watch record, each frame's and each word's spike count and the
  neurons it fired, with its time. No text: a word is its index in the transcript record.

Off (the flag unset) nothing here runs and the watch record is byte-identical. The neurons run in numpy on the CPU:
grilly2's LIF step fires one spike a step against a fixed threshold and cannot match 0053's GIF.

Wired: WIRED (`cubbyllm.eye.watch`, when ``CB_SNN_TIMELINE=1``).
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import numpy as np

from .afferent import Current, Neurons, TextW, words

__wiring__ = "WIRED"

VERSION = 2           # 2: the words scaled to fire at the rest share on the shared membrane (0110 step 2)
GAIN = 10.0           # the change's scale against valence and arousal (set on synthetic calibration clips only)
SEED = 110
FROZEN = -0.306755    # under 0130's brake: the offset calibrated once on 0110's calibration clip cal0, then frozen


def on() -> bool:
    return os.environ.get("CB_SNN_TIMELINE", "0") == "1"


class Eye:
    """A frame -> (change * gain, valence, arousal) -> a fixed random projection onto the neurons."""
    name = "eye"

    def __init__(self, neurons: int = 8192, gain: float = GAIN, seed: int = SEED) -> None:
        rng = np.random.default_rng(seed)
        self.P = (rng.standard_normal((3, neurons)) / np.sqrt(3.0)).astype(np.float32)
        self.gain, self.neurons = float(gain), neurons

    def inputs(self, frames: list[dict]) -> np.ndarray:
        return np.array([[float(f["change"]) * self.gain, float(f.get("valence", 0.0)), float(f.get("arousal", 0.0))]
                         for f in frames], np.float32).reshape(-1, 3)

    def current(self, frames: list[dict]) -> Current:
        return Current(self.inputs(frames) @ self.P, list(range(len(frames))), [float(f["t"]) for f in frames])


class Ear:
    """0098's cues -> one row a word (stage 1's W encoder), each at its place in its cue."""
    name = "ear"

    def __init__(self, enc, neurons: int = 8192, seed: int = 97) -> None:
        self.w = TextW(enc, neurons=neurons, seed=seed)

    def current(self, cues: list[dict]) -> Current:
        rows, pieces, times = [], [], []
        k = 0
        for c in cues:
            ws = words(c.get("text", ""))
            if not ws:
                continue
            got = self.w.current(" ".join(ws)).rows
            a, b = float(c["start"]), float(c.get("end", c["start"]))
            step = max(0.0, b - a) / len(ws)
            for i in range(len(ws)):
                rows.append(got[i])
                pieces.append(k)
                times.append(round(a + (i + 0.5) * step, 4))
                k += 1
        R = np.stack(rows).astype(np.float32) if rows else np.zeros((0, self.w.neurons), np.float32)
        return Current(R, pieces, times)


def merge(eye: Current, ear: Current | None) -> tuple[Current, list[str]]:
    """-> one Current ordered by time (a frame first at a tie, then input order) and each row's sense."""
    parts = [(eye, "eye")] + ([(ear, "ear")] if ear is not None and len(ear.rows) else [])
    keyed = [(t, j, i, s) for j, (cur, s) in enumerate(parts) for i, t in enumerate(cur.times)]
    keyed.sort(key=lambda x: (x[0], x[1], x[2]))
    if not keyed:
        return Current(np.zeros((0, eye.rows.shape[1]), np.float32), [], []), []
    rows = np.stack([parts[j][0].rows[i] for _, j, i, _ in keyed]).astype(np.float32)
    return (Current(rows, [parts[j][0].pieces[i] for _, j, i, _ in keyed], [t for t, *_ in keyed]),
            [s for *_, s in keyed])


def run(neurons: Neurons, cur: Current, chem=None, senses: list[str] | None = None) -> tuple[np.ndarray, float]:
    """The whole timeline through the neurons -> (activity, ms). Under 0130's brake each sense is its own population
    (``senses``: the eye's rows one, the ear's the other)."""
    t0 = time.perf_counter()
    groups = None if senses is None else [0 if s == "eye" else 1 for s in senses]
    act = neurons.run(cur.rows, chem, groups=groups)
    return act, (time.perf_counter() - t0) * 1000.0


def bind(act: np.ndarray, cur: Current, senses: list[str], scenes: list[dict], top: int = 16) -> list[dict]:
    """-> one entry a scene of the watch record: its span and, side by side, the frames' and the words' spikes with
    their times (a row before the first scene goes to the first; one at or after the last scene's end, to the last)."""
    out = [{"start_s": s["start_s"], "end_s": s["end_s"], "eye": [], "ear": []} for s in scenes]
    if not out:
        return []
    starts = np.array([s["start_s"] for s in scenes])
    for row, piece, t, sense in zip(act, cur.pieces, cur.times, senses):
        k = int(np.clip(np.searchsorted(starts, t, side="right") - 1, 0, len(out) - 1))
        fired = np.flatnonzero(row > 0)
        best = fired[np.argsort(-row[fired], kind="stable")][:top]
        out[k][sense].append({"i": int(piece), "t": round(float(t), 4), "spikes": int(row.sum()),
                              "fired": int(len(fired)), "neurons": [int(x) for x in best]})
    return out


def record(act: np.ndarray, cur: Current, senses: list[str], scenes: list[dict], neurons: Neurons,
           gain: float = GAIN) -> dict:
    """The timeline record kept on the watch record under ``"snn"`` (no clock in it, like the watch record: the
    cost is the read's to measure, `run`'s ms)."""
    fired = act > 0
    n_eye = sum(s == "eye" for s in senses)
    return {"version": VERSION, "neurons": int(act.shape[-1]) if act.ndim == 2 else 0, "offset": round(neurons.offset, 6),
            "gain": gain, "rows": {"eye": n_eye, "ear": len(senses) - n_eye}, "spikes": int(act.sum()),
            "share": round(float(fired.mean()), 4) if act.size else 0.0,
            "scenes": bind(act, cur, senses, scenes)}


def transcript(digest: str, folder: str | None = None) -> dict | None:
    """0098's transcript record of the same file (by its SHA-256) in the ear's store, if there is one (the first by
    name when there are several: one per engine and language)."""
    if folder is None:
        from .. import local_paths
        folder = local_paths.value("CUBBY_EAR_STORE")
    if not folder:
        return None
    got = sorted((Path(folder) / "records").glob(f"{digest[:24]}_*.json"))
    return json.loads(got[0].read_text(encoding="utf-8")) if got else None


def calibrated(frames: list[dict], eye: Eye, neurons: Neurons) -> float:
    """The neurons' offset so that ``rest`` of the (frame, neuron) pairs fire over this file's frames (0097's rule),
    unless one was given; the dense control keeps 0."""
    if neurons.dense or neurons.offset:
        return neurons.offset
    neurons.calibrate([eye.current(frames).rows])
    return neurons.offset


def ear_offset(ear: Current, neurons: Neurons) -> float:
    """The offset at which ``rest`` of the (word, neuron) pairs fire over the words alone (0097's rule)."""
    if neurons.dense or not len(ear.rows):
        return neurons.offset
    own = Neurons(neurons.s)
    own.calibrate([ear.rows])
    return own.offset


def ear_scale(eye: Current, ear: Current, neurons: Neurons, iters: int = 14, hi: float = 4.0) -> float:
    """A gain on the words' currents, the frames' offset kept, so that the words' rows fire at ``rest`` in the
    merged run: the words are made quieter, not shifted down, so they do not drag the shared membrane below where
    the frames left it."""
    if neurons.dense or not len(ear.rows):
        return 1.0
    lo = 0.0
    for _ in range(iters):
        g = (lo + hi) / 2
        cur, senses = merge(eye, ear._replace(rows=ear.rows * np.float32(g)))
        act = neurons.run(cur.rows, balance=False) > 0      # a calibration: no brake (order 0130)
        got = float(act[np.array([x == "ear" for x in senses])].mean())
        lo, hi = (lo, g) if got > neurons.s.rest else (g, hi)
    return (lo + hi) / 2


def shifted(cur: Current, delta: float) -> Current:
    """The same rows plus `delta` (an offset of the sense's own, on top of the neurons' shared one)."""
    return cur._replace(rows=cur.rows + np.float32(delta)) if delta else cur


def attach(rec: dict, frames: list[dict], enc=None, *, neurons: Neurons | None = None, gain: float = GAIN,
           ear_store: str | None = None, chem=None) -> dict:
    """The watch record `rec` -> the same with ``"snn"``: the frames (and, with a word table `enc` and a transcript
    in the ear's store, the words) through the neurons, bound by the record's scenes."""
    from ..selfimprove.fastlearn import Settings
    from . import homeostasis as H
    neurons = neurons or Neurons(Settings())
    eye = Eye(neurons.s.neurons, gain)
    if H.brake_on() and not neurons.offset and not neurons.dense:
        neurons.offset = FROZEN                          # the brake in place of the per-file calibration (0130)
    calibrated(frames, eye, neurons)
    tr = transcript(rec["sha256"], ear_store) if enc is not None else None
    ear = Ear(enc, neurons.s.neurons).current(tr.get("cues") or []) if tr else None
    seen = eye.current(frames)
    g = ear_scale(seen, ear, neurons) if ear is not None else None
    cur, senses = merge(seen, ear._replace(rows=ear.rows * np.float32(g)) if ear is not None else None)
    act, _ = run(neurons, cur, chem, senses)
    out = record(act, cur, senses, rec.get("scenes") or [], neurons, gain)
    out["ear_gain"] = round(g, 4) if g is not None else None
    if getattr(neurons, "homeo", None) is not None:
        out["balance"] = neurons.homeo.report()          # 0130: the brake's state, units retired and revived
    return {**rec, "snn": out}
