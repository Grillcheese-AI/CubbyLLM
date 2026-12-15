"""Order 0130, step 3 (H-S17): the brake keeps a population in band, catches a surge fast and releases a lull slowly;
units retire to latent and revive, never deleted; off, nothing changes."""
from __future__ import annotations

import json

import numpy as np
import pytest

from cubbyllm.selfimprove.fastlearn import Settings
from cubbyllm.snn import homeostasis as H
from cubbyllm.snn.afferent import Neurons

N = 512


@pytest.fixture(autouse=True)
def _flags(monkeypatch):
    monkeypatch.delenv("CB_SNN_HOMEOSTASIS", raising=False)
    monkeypatch.delenv("CB_UNIT_SURVIVAL", raising=False)
    monkeypatch.delenv("CB_GIF_CARD", raising=False)


def _rows(k: int, seed: int = 0, scale: float = 1.0) -> np.ndarray:
    return (np.random.default_rng(seed).standard_normal((k, N)) * scale).astype(np.float32)


def _calibrated(rows: np.ndarray) -> Neurons:
    n = Neurons(Settings(neurons=N))
    n.calibrate([rows])
    return n


def _share(act: np.ndarray) -> np.ndarray:
    return (act > 0).mean(1)


def test_off_is_unchanged_and_calibration_never_sees_the_brake(monkeypatch):
    rows = _rows(120)
    n = _calibrated(rows)
    off = n.run(rows)
    assert not hasattr(n, "homeo") or n.homeo is None
    monkeypatch.setenv("CB_SNN_HOMEOSTASIS", "1")
    assert np.array_equal(n.run(rows, balance=False), off)
    m = _calibrated(rows)                                # calibrating with the flag on: the same offset
    assert m.offset == n.offset


def test_inside_the_band_the_brake_moves_nothing(monkeypatch):
    rows = _rows(200, seed=1)
    n = _calibrated(rows)                                # the rest share (2%), inside the band from the start
    off = n.run(rows)
    monkeypatch.setenv("CB_SNN_HOMEOSTASIS", "1")
    on = n.run(rows)
    br = n.homeo.brakes[0]
    assert max(br.trace) == min(br.trace) == 0.0         # the receptor never left the band
    assert np.array_equal(on, off)                       # gain exactly 1: piece by piece is the chunked run


def test_a_drift_up_is_brought_back_into_band(monkeypatch):
    cal = _rows(200, seed=2)
    n = _calibrated(cal)                                 # the offset frozen on one input
    loud = _rows(1500, seed=3, scale=3.0)                # then the input grows threefold
    frozen = _share(n.run(loud)).mean()
    monkeypatch.setenv("CB_SNN_HOMEOSTASIS", "1")
    braked = _share(n.run(loud))
    assert frozen > 0.06                                 # the frozen offset alone leaves the band
    assert 0.01 <= braked[-500:].mean() <= 0.04          # the brake brings it back
    assert n.homeo.brakes[0].b > 0


def test_a_lull_is_released_toward_the_band(monkeypatch):
    cal = _rows(200, seed=4)
    n = _calibrated(cal)
    quiet = _rows(3000, seed=5, scale=0.5)
    frozen = _share(n.run(quiet)).mean()
    monkeypatch.setenv("CB_SNN_HOMEOSTASIS", "1")
    braked = _share(n.run(quiet))
    assert frozen < 0.01
    assert braked[-500:].mean() > 2 * frozen
    assert n.homeo.brakes[0].b < 0                       # the tonic brake released


def test_the_brake_catches_a_surge_fast_and_releases_a_lull_slowly():
    up, down = H.Brake(), H.Brake()
    up.step(0.02)
    down.step(0.02)
    for _ in range(20):
        up.step(3 * up.hi)
        down.step(0.0)
    assert up.b > 0 > down.b
    assert up.b > 2 * abs(down.b)
    # the binding strengthens with its own activation: the same overshoot binds more on an engaged brake
    a, b = H.Brake(b=0.0, a=0.06), H.Brake(b=2.0, a=0.06)
    a0, b0 = a.b, b.b
    a.step(0.06)
    b.step(0.06)
    assert (b.b - b0) > (a.b - a0) > 0


def test_a_burst_of_a_few_frames_barely_moves_the_brake():
    br = H.Brake()
    for _ in range(50):
        br.step(0.02)
    for _ in range(3):
        br.step(0.4)                                     # a cut: three frames at 40%
    assert br.gain > 0.95


def test_units_retire_to_latent_and_revive_never_deleted(tmp_path):
    sv = H.Survival(4, L=16, T=8, sat=2, silent=3, loss=0.3, floor=0.2, revive=2, revived=0.5)
    sat, mid, quiet = 128.0, 5.0, 0.0
    for _ in range(8):                                   # unit 0 saturated, unit 1 silent, 2 and 3 working
        out = sv.step(np.array([sat, quiet, mid, mid], np.float32), v=np.zeros(4), theta=np.ones(4))
    assert sv.latent.tolist() == [True, True, False, False]
    assert out.tolist() == [0.0, 0.0, mid, mid]          # out of the readout
    st = sv.latent_state()
    assert st["latent"] == [0, 1] and set(st["state"]) == {"0", "1"}
    sv.save(str(tmp_path / "shadow.json"))
    assert json.loads((tmp_path / "shadow.json").read_text())["latent"] == [0, 1]
    for _ in range(2):                                   # unit 1's input returns, in the working range
        out = sv.step(np.array([sat, mid, mid, mid], np.float32))
    assert sv.latent.tolist() == [True, False, False, False]
    assert sv.balance[1] == pytest.approx(0.5) and out[1] == mid
    rep = sv.report()
    assert rep["retired"] == 2 and rep["revived"] == 1 and rep["latent"] == 1


def test_consolidation_lifts_the_units_that_fired():
    sv = H.Survival(3)
    sv.balance[:] = 0.5
    sv.consolidate(np.array([True, False, True]), 0.1)
    assert sv.balance.tolist() == pytest.approx([0.6, 0.5, 0.6])


def test_a_certified_turn_consolidates_the_text_neurons(monkeypatch):
    monkeypatch.setenv("CB_UNIT_SURVIVAL", "1")
    rows = _rows(40, seed=6)
    n = _calibrated(rows)
    n.run(rows)
    n.homeo.survival.balance[:] = 0.5

    class Inl:
        neurons, fired = n, np.arange(N) % 2 == 0

    class Brain:
        _snn_inlet = (("w", ""), Inl())

    cert = {"kind": "task", "reply": "Paris", "task": {"speak_ok": True, "vm_answer": "Paris"}}
    refused = {"kind": "task", "reply": "I don't know", "dont_know": True, "task": {"speak_ok": False}}
    assert not H.after_turn(Brain(), refused)
    assert H.after_turn(Brain(), cert)
    assert n.homeo.survival.balance[0] > 0.5 and n.homeo.survival.balance[1] == 0.5
    assert not H.after_turn(object(), cert)              # no inlet: nothing to do


def test_each_sense_is_its_own_population(monkeypatch):
    monkeypatch.setenv("CB_SNN_HOMEOSTASIS", "1")
    rows = _rows(100, seed=7)
    n = _calibrated(rows)
    groups = [0] * 50 + [1] * 50
    n.run(np.concatenate([rows[:50], rows[50:] * 4]), groups=groups)
    assert set(n.homeo.brakes) == {0, 1}
    assert n.homeo.brakes[1].b > n.homeo.brakes[0].b


def test_the_served_watch_takes_the_frozen_offset_and_keys_the_braked_record_apart(tmp_path, monkeypatch):
    from cubbyllm.eye import watch as W
    from cubbyllm.snn import timeline as TL
    clips = tmp_path / "clips"
    clips.mkdir()
    monkeypatch.setenv("CUBBY_EYE_ALLOW", str(clips))
    monkeypatch.setenv("CUBBY_EYE_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("CUBBY_EAR_STORE", str(tmp_path / "ear"))
    monkeypatch.setenv("CB_SNN_TIMELINE", "1")
    clip = clips / "a.mp4"
    clip.write_bytes(b"not really a video")
    rng = np.random.default_rng(0)
    frames = [{"t": round(k * 0.1, 4), "change": 0.12 if k in (10, 25) else float(rng.uniform(0.0, 0.01)),
               "valence": 0.1, "arousal": 0.3} for k in range(40)]
    segs = [{"start_s": 0.0, "end_s": 1.0, "reason": "start", "change": 0.01, "valence": 0.1, "arousal": 0.3},
            {"start_s": 1.0, "end_s": 4.0, "reason": "change:replaced", "change": 0.01, "valence": 0.1, "arousal": 0.3}]
    res = {"ok": True, "fps": 30.0, "duration_s": 4.0, "frames_read": 40, "segments": segs, "taste_score": 0.2,
           "fingerprint": "ab" * 8, "subsample": 3, "frames": frames}
    calls = []

    def run(p, **k):
        calls.append(k)
        return dict(res)

    plain = W.watch(clip, run=run, commit=lambda: "x", today="2026-12-11")
    assert "balance" not in plain["record"]["snn"] and plain["record"]["snn"]["offset"] != TL.FROZEN
    monkeypatch.setenv("CB_SNN_HOMEOSTASIS", "1")
    braked = W.watch(clip, run=run, commit=lambda: "x", today="2026-12-11")
    assert not braked["cached"] and len(calls) == 2      # not the plain record from the cache
    assert "snn_balance" not in calls[1]                 # the bridge is asked as before
    snn = braked["record"]["snn"]
    assert snn["offset"] == pytest.approx(TL.FROZEN) and "brake" in snn["balance"]
