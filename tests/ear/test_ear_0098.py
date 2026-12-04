"""Order 0098: captions read, the chain's order, a silent clip gives no words, an engine's unsure words marked not
dropped, a failed engine gives no record, a folder done once, and every cue on exactly one scene of the eye."""
import shutil
import subprocess

import pytest

from cubbyllm.bridges.ear_runner import words_of
from cubbyllm.ear import captions as C, join as J, transcribe as T

SRT = """1
00:00:04,720 --> 00:00:10,160
The grizzly bear is <i>one</i> of the most powerful

2
00:00:01,000 --> 00:00:02,500
First words.
"""
VTT = """WEBVTT

00:01.000 --> 00:02.000
<v Narrator>Hello there

01:00:02.500 --> 01:00:03.000
an hour in
"""
FFMPEG = shutil.which("ffmpeg")


def test_captions_parse_srt_and_vtt():
    assert C.parse(SRT) == [{"start": 1.0, "end": 2.5, "text": "First words."},
                            {"start": 4.72, "end": 10.16, "text": "The grizzly bear is one of the most powerful"}]
    got = C.parse(VTT)
    assert got[0]["text"] == "Hello there" and got[1]["start"] == 3602.5


def _fake(words, ok=True):
    def listen(video, engine, lang="auto"):
        if not ok:
            return {"ok": False, "error": "could not listen: boom"}
        return {"ok": True, "words": words, "language": "en", "settings": {"threads": 6},
                "engine": {"name": "Fake engine", "licence": "MIT", "key": engine}}
    return listen


def test_captions_beside_win_and_engine_words_keep_their_doubt(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "has_sound", lambda v, ffprobe="ffprobe": True)
    v = tmp_path / "a.mp4"
    v.write_bytes(b"x")
    (tmp_path / "a.srt").write_text(SRT, encoding="utf-8")
    got = T.transcribe(v, listen=_fake([]))["record"]
    assert got["source"] == T.CAPTIONS and got["cues"][0]["source"] == T.CAPTIONS and got["words"] == 11
    words = [{"start": 0.5, "end": 0.9, "text": "hello", "logprob": -0.1},
             {"start": 0.9, "end": 1.2, "text": "wrld", "logprob": -2.5}]
    rec = T.transcribe(v, use_captions=False, listen=_fake(words))["record"]
    assert rec["source"] == "Fake engine" and [c["unsure"] for c in rec["cues"]] == [False, True]
    assert rec["engine"]["licence"] == "MIT" and rec["language"] == "en"
    assert not T.transcribe(v, use_captions=False, listen=_fake([], ok=False))["ok"]


def test_no_sound_no_words(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "has_sound", lambda v, ffprobe="ffprobe": False)
    monkeypatch.setattr(C, "tracks", lambda v, ffprobe="ffprobe": [])
    v = tmp_path / "still.mp4"
    v.write_bytes(b"x")
    rec = T.transcribe(v, listen=_fake([{"start": 0, "end": 1, "text": "never"}]))["record"]
    assert rec["source"] == T.SILENT and rec["cues"] == [] and rec["words"] == 0


@pytest.mark.skipif(FFMPEG is None, reason="no ffmpeg")
def test_a_silent_file_has_no_sound(tmp_path):
    v = tmp_path / "silent.mp4"
    subprocess.run([FFMPEG, "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1", str(v)], check=True,
                   timeout=60)
    assert C.has_sound(v) is False and T.transcribe(v)["record"]["cues"] == []


def test_a_folder_once(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "has_sound", lambda v, ffprobe="ffprobe": True)
    (tmp_path / "v").mkdir()
    (tmp_path / "v" / "a.mp4").write_bytes(b"a")
    keep = T.Store(tmp_path / "store")
    listen = _fake([{"start": 0.0, "end": 0.4, "text": "hi", "logprob": -0.1}])
    first = T.batch(tmp_path / "v", keep=keep, listen=listen)
    assert len(first) == 1 and first[0]["words"] == 1 and first[0]["engine"] == "Fake engine"
    assert T.batch(tmp_path / "v", keep=keep, listen=listen) == []


def test_every_cue_on_exactly_one_scene():
    watch = {"scenes": [{"start_s": 0.0, "end_s": 4.0}, {"start_s": 4.0, "end_s": 9.5}, {"start_s": 9.5, "end_s": 20.0}]}
    cues = [{"start": s, "end": s + 0.4, "text": t} for s, t in
            ((0.0, "a"), (3.99, "b"), (4.0, "c"), (9.49, "d"), (9.5, "e"), (19.9, "f"), (25.0, "g"))]
    got = J.join({"cues": cues}, watch)
    assert [s["text"] for s in got] == ["a b", "c d", "e f g"]
    assert sum(len(s["cues"]) for s in got) == len(cues)


def test_tokens_into_words():
    got = words_of(["▁The", "▁griz", "zly", "▁bear"], [0.1, 0.5, 0.7, 1.2], [-0.1, -0.2, -0.4, -0.05], 10.0, 12.0)
    assert [(w["text"], w["start"], w["end"]) for w in got] == [("The", 10.1, 10.5), ("grizzly", 10.5, 11.2),
                                                               ("bear", 11.2, 12.0)]
    assert got[1]["logprob"] == -0.3
