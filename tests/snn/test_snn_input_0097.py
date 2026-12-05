"""Order 0097, stage 1: the SNN input (``CB_SNN_INPUT``).

- Off: ``route`` builds no neurons and gives what today's router gives, with no ``afferent``.
- The neurons: at the resting body they are exactly the unmodulated ones; cortisol raises the threshold (fewer spikes);
  the calibration reaches its 2%; the dense control is the currents themselves.
- The record: which neurons fired, by piece, the share, the time, and none of the input's words.
- The readout: fit on a teacher, its line set on a split, saved and loaded the same; under the line it decides nothing.
- On: every input fires and carries its record; the spikes decide facts or talk above the line, today's router below
  it and for the reflexes ("remember that ...", the help line).
"""
from __future__ import annotations

import json

import numpy as np
import pytest

from cubbyllm.affect.neurochem import Neurochemistry
from cubbyllm.brain import CubbyBrain
from cubbyllm.selfimprove.fastlearn import Settings
from cubbyllm.snn import afferent as A
from cubbyllm.snn import inlet
from cubbyllm.snn.readout import Readout
from cubbyllm.worlds.fast_words import FastWordEncoder, signal_code

WORDS = ("who what when where capital born country river city hello thanks love feel great day joke weather today "
         "how are you doing tell me about the of is was in").split()
FACTS_Q = ["who was born in paris", "what is the capital of france", "when was the river named", "where is the city",
           "what is the country of the river", "who is the capital city of germany"]
TALK = ["hello how are you doing", "thanks i love it", "tell me a joke", "i feel great today", "how was your day",
        "you are doing great thanks"]


class _Emitter:
    name = "fake"

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        return "Hey!"


class _World:
    def __init__(self, enc):
        self.enc = enc

    def __call__(self, q, k=3):
        return []


def _enc(k=8, l=16):
    vec = np.stack([signal_code(w, k, l) for w in WORDS]).astype(np.float32)
    return FastWordEncoder(list(WORDS), vec, {}, 1.0, k, l)


def _brain():
    b = CubbyBrain(_Emitter(), lambda q, k=3: [], ["berlin is the capital of germany"], route_tau=0.3)
    b.worlds["facts"] = _World(_enc())
    return b


def _readout(path, line=None, neurons=1024):
    sense, nrn = A.TextW(_enc(), neurons=neurons), A.Neurons(Settings(neurons=neurons))
    nrn.calibrate([sense.current(t).rows for t in FACTS_Q + TALK], iters=12)
    X = np.stack([A.fire(sense, nrn, t)[0] for t in FACTS_Q + TALK])
    y = np.array([1] * len(FACTS_Q) + [0] * len(TALK))
    r = Readout.fit(X, y, steps=200)
    r.set_line(X, y, agree=1.0)
    if line is not None:
        r.line = line
    r.save(str(path), sense="w", offset=nrn.offset, dense=False, seed=97, neurons=neurons)
    return r


def test_off_builds_nothing_and_routes_as_today(monkeypatch):
    monkeypatch.delenv("CB_SNN_INPUT", raising=False)
    b = _brain()
    for t in FACTS_Q + TALK + ["remember that oslo is the capital of norway", "help"]:
        r = b.route(t)
        assert "afferent" not in r and r == b._route(t, None)
    assert not hasattr(b, "_snn_inlet")


def test_resting_hormones_leave_the_neurons_unmodulated_and_cortisol_raises_the_threshold():
    rows = A.TextW(_enc(), neurons=512).current("what is the capital of france").rows
    nrn = A.Neurons(Settings(neurons=512), offset=0.5)
    assert nrn.modulation(Neurochemistry()) == (1.0, Settings().gif_tau)
    assert np.array_equal(nrn.run(rows, Neurochemistry()), nrn.run(rows))
    stressed = Neurochemistry()
    stressed.cortisol = 0.9
    th, _ = nrn.modulation(stressed)
    assert th > 1.0 and nrn.run(rows, stressed).sum() < nrn.run(rows).sum()


def test_the_calibration_reaches_two_percent_and_the_dense_control_is_the_currents():
    sense = A.TextW(_enc(), neurons=2048)
    turns = [sense.current(t).rows for t in FACTS_Q + TALK]
    nrn = A.Neurons(Settings(neurons=2048))
    share = nrn.calibrate(turns)
    assert abs(share - 0.02) < 0.005
    dense = A.Neurons(Settings(neurons=2048), dense=True)
    assert np.array_equal(dense.run(turns[0]), turns[0])


def test_the_record_says_what_fired_and_holds_no_text():
    sense, nrn = A.TextW(_enc(), neurons=1024), A.Neurons(Settings(neurons=1024), offset=0.8)
    text = "where is the capital city"
    x, rec, act = A.fire(sense, nrn, text)
    assert rec["pieces"] == 5 and len(rec["by_piece"]) == 5 and rec["spikes"] == int(act.sum()) > 0
    assert 0 < rec["share"] <= 1 and rec["ms"] >= 0 and x.shape == (1024,)
    blob = json.dumps(rec)
    assert not any(w in blob for w in ("where", "capital", "city"))


def test_the_readout_fits_draws_its_line_and_saves(tmp_path):
    r = _readout(tmp_path / "r.npz")
    back, n = Readout.load(str(tmp_path / "r.npz"))
    assert np.array_equal(back.w, r.w) and back.line == r.line and n["sense"] == "w" and n["seed"] == 97
    assert back.decide(np.zeros_like(r.mu))[0] in (True, False, None)
    back.line = float("inf")
    assert back.decide(r.mu)[0] is None


def test_on_the_spikes_decide_and_every_input_carries_its_record(tmp_path, monkeypatch):
    _readout(tmp_path / "r.npz", line=0.0)
    monkeypatch.setenv("CB_SNN_INPUT", "w")
    monkeypatch.setenv("CB_SNN_READOUT", str(tmp_path / "r.npz"))
    b = _brain()
    for t in FACTS_Q + TALK:
        r = b.route(t)
        assert r["afferent"]["decided"] == "spikes" and r["afferent"]["pieces"] == len(A.words(t))
        assert r["why"].startswith("the spikes") or r["why"] == "about Cubby himself"   # the identity reflex
    assert sum(b.route(t)["needs_facts"] for t in FACTS_Q) >= 5 and not any(b.route(t)["needs_facts"] for t in TALK)
    mem = b.route("remember that oslo is the capital of norway")
    assert mem["cortex"] == "memory" and mem["afferent"]["spikes"] >= 0


def test_under_the_line_today_s_router_decides(tmp_path, monkeypatch):
    _readout(tmp_path / "r.npz", line=float("inf"))
    monkeypatch.setenv("CB_SNN_INPUT", "1")
    monkeypatch.setenv("CB_SNN_READOUT", str(tmp_path / "r.npz"))
    b = _brain()
    for t in FACTS_Q + TALK:
        r = b.route(t)
        assert r["afferent"]["decided"] == "fallback"
        assert {k: v for k, v in r.items() if k != "afferent"} == b._route(t, None)


def test_the_trunk_sense_reads_the_heads_input(monkeypatch):
    pytest.importorskip("grilly.infer.models")
    import grilly as g
    from grilly.infer.models import CubbyConfig, CubbyForCausalLM
    from cubbyllm.ops import grilly_seats as ops
    model = CubbyForCausalLM(CubbyConfig(vocab_size=64, hidden_size=32, num_hidden_layers=3, num_attention_heads=2,
                                         window=8))
    ids = [3, 9, 14, 2, 7]
    H = ops.hidden(model, ids, g)
    with g.no_grad():
        want = model(g.tensor([ids])).logits.numpy()[0]
    W = model.lm_head.weight.detach().numpy()
    assert H.shape == (5, 32) and np.allclose(H @ W.T, want, atol=1e-4, rtol=1e-4)
