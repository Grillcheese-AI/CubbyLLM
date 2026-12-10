"""Order 0110, step 1: the timeline into the neurons (``CB_SNN_TIMELINE``).

- The eye's current: the same frames give the same current, byte for byte; the projection is fixed by its seed.
- The ear: each word of a cue at its place in the cue; no word, no row.
- One timeline: rows ordered by time, a frame before a word at a tie; the membrane carries across them (a word after a
  frame does not fire as it would alone).
- The record: bound by the watch record's scenes, frames and words side by side, no text.
- Off: the watch asks no frames and the record is the one it was; on: it asks them and the record carries ``snn``.
"""
from __future__ import annotations

import json

import numpy as np
import pytest

from cubbyllm.eye import record as R, watch as W
from cubbyllm.selfimprove.fastlearn import Settings
from cubbyllm.snn import timeline as TL
from cubbyllm.snn.afferent import Neurons
from cubbyllm.worlds.fast_words import FastWordEncoder, signal_code

N = 512
WORDS = "the bear walks into river and fish jumps out of water".split()


def _enc(k=8, l=16):
    vec = np.stack([signal_code(w, k, l) for w in WORDS]).astype(np.float32)
    return FastWordEncoder(list(WORDS), vec, {}, 1.0, k, l)


def _frames(n=40, cuts=(10, 25), step=0.1):
    rng = np.random.default_rng(0)
    return [{"t": round(k * step, 4), "change": 0.12 if k in cuts else float(rng.uniform(0.0, 0.01)),
             "spike_rate": 0.1, "valence": 0.1, "arousal": 0.3} for k in range(n)]


def test_the_eye_current_is_fixed_by_its_seed_and_byte_identical():
    fr = _frames()
    a, b = TL.Eye(N).current(fr), TL.Eye(N).current(fr)
    assert a.rows.tobytes() == b.rows.tobytes() and a.times == [f["t"] for f in fr] and a.rows.shape == (len(fr), N)
    assert TL.Eye(N, seed=1).current(fr).rows.tobytes() != a.rows.tobytes()
    big = int(np.argmax(np.abs(a.rows).sum(1)))
    assert big in (10, 25)                                      # a cut's change outweighs valence and arousal


def test_the_ear_puts_each_word_at_its_place_in_its_cue():
    cues = [{"start": 1.0, "end": 2.0, "text": "the bear walks"}, {"start": 3.0, "end": 3.0, "text": "!"},
            {"start": 4.0, "end": 5.0, "text": "fish jumps"}]
    c = TL.Ear(_enc(), N).current(cues)
    assert c.rows.shape == (5, N) and c.pieces == [0, 1, 2, 3, 4]
    assert c.times == pytest.approx([1 + 1 / 6, 1.5, 2 - 1 / 6, 4.25, 4.75], abs=1e-4)


def test_one_timeline_orders_by_time_a_frame_first_at_a_tie():
    eye = TL.Eye(N).current(_frames(n=5))                       # 0.0 .. 0.4
    ear = TL.Ear(_enc(), N).current([{"start": 0.1, "end": 0.3, "text": "bear river"}])   # 0.15, 0.25
    cur, senses = TL.merge(eye, ear)
    assert senses == ["eye", "eye", "ear", "eye", "ear", "eye", "eye"]
    assert cur.times == sorted(cur.times) and len(cur.rows) == 7
    tie = TL.merge(TL.Eye(N).current([{"t": 0.5, "change": 0.0}]), TL.Ear(_enc(), N).current(
        [{"start": 0.5, "end": 0.5, "text": "bear"}]))[1]
    assert tie == ["eye", "ear"]
    assert TL.merge(eye, None)[1] == ["eye"] * 5


def test_the_membrane_carries_across_the_senses():
    nrn = Neurons(Settings(neurons=N))
    word = TL.Ear(_enc(), N).current([{"start": 1.0, "end": 1.0, "text": "bear"}])
    frames = TL.Eye(N).current([{"t": 0.0, "change": 0.3, "valence": 0.0, "arousal": 0.0}] * 3)
    cur, _ = TL.merge(frames, word)
    together = nrn.run(cur.rows)[-1]
    alone = nrn.run(word.rows)[0]
    assert not np.array_equal(together, alone)


def test_the_record_binds_spikes_by_scene_and_holds_no_text():
    fr = _frames()
    scenes = [{"start_s": 0.0, "end_s": 1.0}, {"start_s": 1.0, "end_s": 2.5}, {"start_s": 2.5, "end_s": 4.0}]
    nrn = Neurons(Settings(neurons=N))
    eye = TL.Eye(N)
    TL.calibrated(fr, eye, nrn)
    cur, senses = TL.merge(eye.current(fr), TL.Ear(_enc(), N).current(
        [{"start": 1.2, "end": 1.4, "text": "the bear"}]))
    act, ms = TL.run(nrn, cur)
    rec = TL.record(act, cur, senses, scenes, nrn)
    assert [len(s["eye"]) for s in rec["scenes"]] == [10, 15, 15] and [len(s["ear"]) for s in rec["scenes"]] == [0, 2, 0]
    assert rec["rows"] == {"eye": 40, "ear": 2} and rec["spikes"] == int(act.sum())
    assert all(s["start_s"] <= e["t"] < s["end_s"] for s in rec["scenes"] for e in s["eye"])
    text = json.dumps(rec)
    assert "bear" not in text and "the" not in json.dumps([s["ear"] for s in rec["scenes"]])
    assert 0.0 < rec["share"] < 0.2                             # calibrated near 0097's 2% on its own frames


def test_the_dense_control_is_the_current_itself():
    fr = _frames()
    nrn = Neurons(Settings(neurons=N), dense=True)
    cur = TL.Eye(N).current(fr)
    assert TL.calibrated(fr, TL.Eye(N), nrn) == 0.0
    assert np.array_equal(TL.run(nrn, cur)[0], cur.rows)


def _result(frames=None):
    secs = 4.0
    segs = [{"start_s": 0.0, "end_s": 1.0, "reason": "start", "change": 0.01, "valence": 0.1, "arousal": 0.3},
            {"start_s": 1.0, "end_s": secs, "reason": "change:replaced", "change": 0.01, "valence": 0.1, "arousal": 0.3}]
    out = {"ok": True, "fps": 30.0, "duration_s": secs, "frames_read": 40, "segments": segs, "taste_score": 0.2,
           "fingerprint": "ab" * 8, "subsample": 3}
    if frames is not None:
        out["frames"] = frames
    return out


@pytest.fixture
def eye(tmp_path, monkeypatch):
    clips = tmp_path / "clips"
    clips.mkdir()
    monkeypatch.setenv("CUBBY_EYE_ALLOW", str(clips))
    monkeypatch.setenv("CUBBY_EYE_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("CUBBY_EAR_STORE", str(tmp_path / "ear"))
    clip = clips / "a.mp4"
    clip.write_bytes(b"not really a video")
    return clip


def test_off_the_watch_asks_no_frames_and_the_record_is_unchanged(eye, tmp_path, monkeypatch):
    monkeypatch.delenv("CB_SNN_TIMELINE", raising=False)
    calls = []
    got = W.watch(eye, run=lambda p, **k: calls.append(k) or _result(), commit=lambda: "x", today="2026-12-09")
    assert "frames" not in calls[0] and "snn" not in got["record"]
    plain = R.build(R.sha256(eye), _result(), dict(R.SETTINGS), "x", [])
    assert got["text"] == R.dumps(plain)


def test_on_the_watch_asks_frames_and_the_record_carries_the_timeline(eye, monkeypatch):
    monkeypatch.setenv("CB_SNN_TIMELINE", "1")
    calls = []
    got = W.watch(eye, run=lambda p, **k: calls.append(k) or _result(_frames()), commit=lambda: "x",
                  today="2026-12-09")
    assert calls[0]["frames"] is True and got["record"]["settings"]["frames"] is True
    snn = got["record"]["snn"]
    assert snn["rows"] == {"eye": 40, "ear": 0} and len(snn["scenes"]) == 2 and snn["neurons"] == Settings().neurons
    again = W.watch(eye, run=lambda p, **k: calls.append(k) or _result(_frames()), commit=lambda: "x",
                    today="2026-12-10")
    assert again["cached"] and again["text"] == got["text"] and len(calls) == 1


def test_the_read_counts_cuts_found_and_bursts_away():
    import importlib.util
    import pathlib
    path = pathlib.Path(__file__).resolve().parents[2] / "validation" / "exp_0110_read.py"
    spec = importlib.util.spec_from_file_location("exp_0110_read", path)
    X = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(X)
    share = np.array([0.0] * 10 + [0.3] + [0.0] * 9 + [0.01] + [0.0] * 9)
    assert X.bursts(share) == [10, 20]                           # the literal rule: any spike over a median of 0
    assert X.bursts(share, floor=0.02) == [10]                   # floored at the rest share: the cut only
    times = np.arange(30) * 0.1
    assert X.against(times, [10, 20], [1.05, 2.9]) == {"cuts": 2, "found": 1, "bursts": 2, "away": 1}
    fr = [{"t": k * 0.5, "change": 1.0 if k % 10 < 2 else 0.0} for k in range(100)]
    rate = np.array([5.0 if f["change"] else 0.0 for f in fr])
    ev = X.stillness(fr, rate, np.array([f["t"] for f in fr]))
    assert ev["ratio"] == 0.0 and ev["busy"] > 0


def test_a_long_timeline_runs_in_chunks_with_the_same_spikes():
    rows = TL.Eye(N).current(_frames(n=50)).rows
    nrn = Neurons(Settings(neurons=N), offset=0.4)
    assert np.array_equal(nrn.run(rows, chunk=7), nrn.run(rows, chunk=1000))


def test_the_words_are_scaled_to_the_rest_share_on_the_shared_membrane():
    fr = _frames()
    nrn, eye = Neurons(Settings(neurons=N)), TL.Eye(N)
    TL.calibrated(fr, eye, nrn)
    seen = eye.current(fr)
    ear = TL.Ear(_enc(), N).current([{"start": 0.5, "end": 3.5, "text": " ".join(WORDS * 3)}])
    g = TL.ear_scale(seen, ear, nrn)
    cur, senses = TL.merge(seen, ear._replace(rows=ear.rows * np.float32(g)))
    words = np.array([s == "ear" for s in senses])
    assert 0.0 < g < 4.0 and abs(float((nrn.run(cur.rows)[words] > 0).mean()) - Settings().rest) < 0.01
    assert TL.ear_scale(seen, ear, Neurons(Settings(neurons=N), dense=True)) == 1.0
