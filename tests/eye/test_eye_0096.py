"""Order 0096 (CB_EYE): the watch record, its store, the Watch: lines, the eye's guard, the mood's cap and the routes,
with the bridge's result handed in (no CubeMind needed). The real analyzer: test_eye_cubemind_0096.py."""
import json

import pytest

from cubbyllm.affect import mood
from cubbyllm.affect.neurochem import Neurochemistry
from cubbyllm.eye import guard, lines as L, react as RE, record as R, watch as W


def _result(cuts=(3.0, 7.5), secs=20.0, valence=0.1, arousal=0.4, taste=0.3, fp="ab" * 256):
    bounds = [0.0, *cuts, secs]
    segs = []
    for a, b in zip(bounds, bounds[1:]):
        t = a
        while b - t > 5.0:                                       # CubeMind's 5 s splits inside a scene
            segs.append({"start_s": t, "end_s": t + 5.0, "reason": "start" if t == 0 else "change:replaced" if t == a
                         else "time", "change": 0.01, "valence": valence, "arousal": arousal, "taste": taste})
            t += 5.0
        segs.append({"start_s": t, "end_s": b, "reason": "start" if t == 0 else "change:replaced" if t == a else "time",
                     "change": 0.01, "valence": valence, "arousal": arousal, "taste": taste})
    return {"ok": True, "fps": 30.0, "width": 320, "height": 240, "duration_s": secs, "covered_s": secs,
            "frames_read": int(secs * 10), "segments": segs, "taste_score": taste, "fingerprint": fp}


@pytest.fixture
def eye(tmp_path, monkeypatch):
    clips = tmp_path / "clips"
    clips.mkdir()
    monkeypatch.setenv("CUBBY_EYE_ALLOW", str(clips))
    monkeypatch.setenv("CUBBY_EYE_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("CB_EYE", "1")
    return clips


def test_time_splits_continue_a_scene():
    sc = R.scenes(_result(cuts=(3.0, 16.0))["segments"])
    assert [(s["start_s"], s["end_s"]) for s in sc] == [(0.0, 3.0), (3.0, 16.0), (16.0, 20.0)]


def test_the_same_file_twice_gives_the_same_record(eye, tmp_path):
    clip = eye / "a.mp4"
    clip.write_bytes(b"not really a video")
    calls = []
    run = lambda p, **k: calls.append(k) or _result()
    a = W.watch(clip, run=run, commit=lambda: "1bd3d06", today="2026-12-04")
    b = W.watch(clip, run=run, commit=lambda: "1bd3d06", today="2026-12-05")
    assert a["ok"] and b["ok"] and b["cached"] and a["text"] == b["text"] and len(calls) == 1
    fresh = W.watch(clip, keep=R.Store(tmp_path / "other"), run=run, commit=lambda: "1bd3d06", today="2026-12-09")
    assert fresh["text"] == a["text"]                            # no clock in the record
    rec = json.loads(a["text"])
    assert rec["cuts"] == 2 and rec["taste"] == 0.3 and rec["cubemind"] == "1bd3d06" and rec["sha256"]
    assert calls[0]["taste"].endswith("cubemind") and calls[0]["save"] is True


def test_nearest_earlier_watch_has_its_date(eye):
    for name, fp, day in (("a.mp4", "ab" * 256, "2026-12-01"), ("b.mp4", "00" * 256, "2026-12-02")):
        (eye / name).write_bytes(name.encode())
        W.watch(eye / name, run=lambda p, fp=fp, **k: _result(fp=fp), commit=lambda: "x", today=day)
    (eye / "c.mp4").write_bytes(b"c")
    got = W.watch(eye / "c.mp4", run=lambda p, **k: _result(fp="ab" * 255 + "aa"), commit=lambda: "x")
    assert got["record"]["nearest"][0]["date"] == "2026-12-01"


def test_no_record_without_a_watch(eye, tmp_path, monkeypatch):
    (eye / "a.mp4").write_bytes(b"x")
    bad = W.watch(eye / "a.mp4", run=lambda p, **k: {"ok": False, "error": "could not watch: could not decode"},
                  commit=lambda: "x")
    assert not bad["ok"] and "could not" in bad["error"] and "record" not in bad
    outside = tmp_path / "elsewhere.mp4"
    outside.write_bytes(b"x")
    assert W.watch(outside, run=lambda p, **k: _result(), commit=lambda: "x")["error"].startswith("not in the folders")
    from cubbyllm.bridges import eye_client
    monkeypatch.setenv("CUBBY_CUBEMIND", str(tmp_path / "no_checkout"))
    assert eye_client.run(str(eye / "a.mp4")) == {"ok": False, "error": "not connected"}


def test_watch_lines_hold_the_record():
    rec = R.build("0" * 64, _result(cuts=(3.0, 7.5, 12.0, 17.0, 18.0, 19.0), secs=192.0), R.SETTINGS, "x",
                  [{"date": "2026-12-01", "similarity": 0.9}])
    got = L.lines(rec, {"joy": 2, "anticipation": 1})
    assert got[0] == "The video lasts 3 min 12 s."
    assert got[1].startswith("7 scenes; the longest lasts 2 min 53 s")
    assert "While watching: joy +2, anticipation +1." in got and "Taste: liked." in got
    assert "Closest earlier watch: 2026-12-01." in got and got[-1] == L.LIMITS
    assert L.lines(R.build("0" * 64, _result(cuts=()), R.SETTINGS, "x", []))[1] == "1 scene, no cut."
    assert L.taste_word(-0.2) == "disliked" and L.taste_word(0.0) == "neither liked nor disliked"


@pytest.mark.parametrize("said", ["The man in the video is angry.", "It's about a dog.", "I loved the music.",
                                  "On y voit une femme qui rit.", "It says hello to everyone."])
def test_the_guard_refuses_what_the_eye_cannot_see(said):
    assert guard.check(said, {"taste": 0.5}).startswith("eye:")


@pytest.mark.parametrize("said", ["14 scenes, and the cutting speeds up at the end.", "The light changes a lot.",
                                  "I liked it.", "What was it about?", "I can't tell who is in it.",
                                  "Did your kid film it?"])
def test_the_guard_lets_the_watch_through(said):
    assert guard.check(said, {"taste": 0.5}) is None


def test_a_liking_needs_the_taste():
    assert guard.check("I liked it.", {"taste": 0.0}) and guard.check("I didn't like it.", {"taste": 0.5})
    assert guard.check("I didn't like it much.", {"taste": -0.4}) is None


def _move(signals):
    c = Neurochemistry()
    b = mood.scales(c)
    c.step_message(signals)
    a = mood.scales(c)
    return {p: a[p] - b[p] for p in mood.ORDER}


def test_a_watch_moves_the_mood_no_more_than_a_turn_and_settles():
    turns = [_move({"novelty": 1, "valence": 1, "social": 1, "surge": 1, "focus": 1}),
             _move({"novelty": 1, "threat": 1, "surge": 1, "focus": 1})]
    cap = {p: max(abs(t[p]) for t in turns) for p in mood.ORDER}
    for cuts in (0, 5, 40, 400):
        for v in (-1.0, 0.0, 1.0):
            for a in (0.0, 0.5, 1.0):
                c = Neurochemistry()
                got = RE.react(c, {"cuts": cuts, "covered_s": 60.0, "valence": v, "arousal": a})
                assert all(abs(got["after"][p] - got["before"][p]) <= cap[p] for p in mood.ORDER)
                assert all(0 <= d <= RE.CAP for k, d in got["drives"].items() if k != "valence")
                for _ in range(20):
                    c.step_message({})
                assert mood.scales(c) == got["before"]


def test_watch_lines_render_beside_the_facts(monkeypatch):
    from cubbyllm.emit import talk_format
    ctx = {"facts": ["a fact"], "turns": [("user", "did you like it?")]}
    plain = talk_format.render("", ctx)
    got = talk_format.render("", dict(ctx, watch=["The video lasts 45 s."]))
    assert "Watch:\n- The video lasts 45 s.\nUser: did you like it?" in got and got.replace(
        "Watch:\n- The video lasts 45 s.\n", "") == plain


class _H:
    def __init__(self, who):
        self.who = who

    def _who(self):
        return self.who


class _Chat:
    def __init__(self):
        self.chem = Neurochemistry()

    def _hormones(self):
        return {}


def test_a_watch_from_the_chat_reaches_the_talk_seat(eye):
    from cubby_serve import watch as SW
    clip = eye / "a.mp4"
    clip.write_bytes(b"x")
    brain = type("B", (), {})()
    brain.chat = _Chat()
    assert SW.chat_turn(_H("user"), brain, f"watch {clip}")["reply"] == SW.SAY["not owner"]
    assert SW.chat_turn(_H("audit"), brain, "how are you?") is None
    job = SW.start(brain, str(clip), watch_fn=lambda p: W.watch(p, run=lambda q, **k: _result(),
                                                                  commit=lambda: "x"), wait=True)
    assert job["status"] == "done" and brain.chat.watch["cuts"] == 2
    assert brain.chat.watch_lines[0] == "The video lasts 20 s."
    assert SW.get(_H("audit"), brain, job["id"])[1]["status"] == "done"
    assert SW.post(_H("user"), brain, {"path": str(clip)})[0] == 403
    assert SW.start(brain, str(eye.parent / "elsewhere.mp4"))["error"] == "not allowed"


def test_off_the_routes_do_nothing(monkeypatch, eye):
    from cubby_serve import watch as SW
    monkeypatch.setenv("CB_EYE", "0")
    assert SW.chat_turn(_H("audit"), object(), f"watch {eye / 'a.mp4'}") is None
    assert SW.post(_H("audit"), object(), {})[0] == 404
