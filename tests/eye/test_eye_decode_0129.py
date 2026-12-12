"""Order 0129 (CB_EYE_DECODE=vulkan): the eye's frames decoded on the card. Off: the watch's settings and the runner's
command are what they were. On: the features computed with the frames reach the runner with the file's timeline, the
record has its own key and names the decoder, and a file the card refuses is read by OpenCV with the reason kept. The
grid statistics are CubeMind's (against its formula, on torch). The runner with a timeline opens no file: CubeMind's
own analyzer gives the same result on a path that does not exist (skipped where no checkout is configured)."""
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from cubbyllm.bridges import eye_client, eye_runner
from cubbyllm.eye import features as FE, record as R, watch as W
from cubbyllm.ops import grilly_video as GV
from test_eye_features_0125 import MAKE, _fake_runner

TIMELINE = {"fps": 30.0, "frames": 240, "width": 320, "height": 240}


def _clip(tmp_path, monkeypatch):
    clips = tmp_path / "clips"
    clips.mkdir()
    (clips / "a.mp4").write_bytes(b"x")
    monkeypatch.setenv("CUBBY_EYE_ALLOW", str(clips))
    return clips / "a.mp4"


def test_flag_off_leaves_the_watch_and_the_command_as_they_were(tmp_path, monkeypatch):
    for v in ("CB_EYE_DECODE", "CB_EYE_FEATURES", "CB_SNN_TIMELINE"):
        monkeypatch.delenv(v, raising=False)
    keep, seen = R.Store(tmp_path / "store"), []
    W.watch(_clip(tmp_path, monkeypatch), keep=keep, run=lambda p, **k: seen.append(k) or {"ok": False, "error": "x"},
            commit=lambda: "c")
    assert seen == [{"taste": keep.taste, "save": True, **R.SETTINGS}]
    cmds = _fake_runner(monkeypatch, {"ok": True})
    monkeypatch.setattr(FE, "run", lambda *a, **k: pytest.fail("the pre-pass ran with the flags off"))
    assert eye_client.run(str(tmp_path / "clips" / "a.mp4")) == {"ok": True}
    assert "--timeline" not in cmds[0] and "--features" not in cmds[0]


def test_flag_on_has_its_own_key_and_the_record_names_the_decoder(tmp_path, monkeypatch):
    monkeypatch.delenv("CB_SNN_TIMELINE", raising=False)
    monkeypatch.delenv("CB_EYE_FEATURES", raising=False)
    monkeypatch.setenv("CB_EYE_DECODE", "vulkan")
    keep, seen = R.Store(tmp_path / "store"), []
    result = {"ok": True, "duration_s": 8.0, "frames_read": 80, "segments": [], "taste_score": 0.0,
              "decoder": {"name": "vulkan"}}
    got = W.watch(_clip(tmp_path, monkeypatch), keep=keep, run=lambda p, **k: seen.append(k) or result,
                  commit=lambda: "c")
    assert seen[0]["decode"] == "vulkan" and seen[0]["taste"] == keep.taste       # grid statistics: the same taste
    assert got["record"]["decoder"] == {"name": "vulkan"} and got["record"]["settings"]["decode"] == "vulkan"
    assert keep.key("d", dict(R.SETTINGS, decode="vulkan"), "c") != keep.key("d", dict(R.SETTINGS), "c")
    assert "decoder" not in R.build("d", {k: v for k, v in result.items() if k != "decoder"}, R.SETTINGS, "c", [])


def test_client_on_hands_features_and_timeline_to_the_runner(tmp_path, monkeypatch):
    cmds, calls = _fake_runner(monkeypatch, {"ok": True}), []
    npy = tmp_path / "f.npy"
    np.save(npy, np.zeros((3, 104), np.float32))
    monkeypatch.setattr(FE, "run", lambda *a, **k: calls.append(k) or {
        "ok": True, "features": str(npy), "subsample": 3, "max_frames": 3, "n": 3, "decoder": "vulkan", "kind": "grid",
        "timeline": TIMELINE})
    clip = tmp_path / "a.mp4"
    clip.write_bytes(b"x")
    got = eye_client.run(str(clip), decode="vulkan")
    cmd = cmds[0]
    assert calls[0]["decode"] == "vulkan" and calls[0]["kind"] == "grid"
    assert cmd[cmd.index("--features") + 1] == str(npy) and json.loads(cmd[cmd.index("--timeline") + 1]) == TIMELINE
    assert got["decoder"] == {"name": "vulkan"} and "timeline" not in got["encoder"]
    assert not npy.exists()
    eye_client.run(str(clip), decode="vulkan", features="resnet18/grilly")
    assert calls[1]["kind"] == "resnet18"


def test_a_refused_file_is_read_by_opencv_and_says_why(tmp_path, monkeypatch):
    cmds, calls = _fake_runner(monkeypatch, {"ok": True}), []
    npy = tmp_path / "f.npy"
    np.save(npy, np.zeros((3, 512), np.float32))

    def fe_run(*a, **k):
        calls.append(k)
        if k.get("decode"):
            return {"ok": False, "refused": "mp4: the codec is 'mp4v' (MPEG-4 Part 2)", "error": "refused"}
        return {"ok": True, "features": str(npy), "subsample": 5, "max_frames": 3, "n": 3}
    monkeypatch.setattr(FE, "run", fe_run)
    clip = tmp_path / "a.mp4"
    clip.write_bytes(b"x")
    got = eye_client.run(str(clip), decode="vulkan")                 # grid statistics: CubeMind reads it as before
    assert got["decoder"] == {"name": "opencv", "refused": "mp4: the codec is 'mp4v' (MPEG-4 Part 2)"}
    assert cmds[0][4:] == ["--subsample", "0", "--max-frames", "0", "--cap-frames", "6000", "--seed", "42"]
    got = eye_client.run(str(clip), decode="vulkan", features="resnet18/torch")   # the ResNet: 0125's OpenCV pre-pass
    assert "decode" not in calls[-1] and "--features" in cmds[1] and "--timeline" not in cmds[1]
    assert got["decoder"]["name"] == "opencv"


def test_a_failed_card_pass_is_could_not_watch(tmp_path, monkeypatch):
    cmds = _fake_runner(monkeypatch, {"ok": True})
    monkeypatch.setattr(FE, "run", lambda *a, **k: {"ok": False, "error": "no frames"})
    clip = tmp_path / "a.mp4"
    clip.write_bytes(b"x")
    assert eye_client.run(str(clip), decode="vulkan") == {"ok": False, "error": "could not watch: no frames"}
    assert cmds == []


def cubemind_grid(frame_bgr: np.ndarray, dim: int = 104) -> np.ndarray:
    """`SceneAnalyzer._extract_frame_features` without a face (CubeMind's scene.py), as written there."""
    gray = np.dot(frame_bgr.astype(np.float32), [0.114, 0.587, 0.299]) / 255.0
    h, w = gray.shape[:2]
    g = max(2, int(np.sqrt(dim / 4)))
    ch, cw = max(1, h // g), max(1, w // g)
    out = []
    for i in range(g):
        for j in range(g):
            c = gray[i * ch:(i + 1) * ch, j * cw:(j + 1) * cw]
            out.extend([float(np.mean(c)), float(np.std(c)), float(np.max(c)), float(np.min(c))])
    feat = np.array(out[:dim], dtype=np.float32)
    return np.pad(feat, (0, dim - len(feat)))


def test_grid_is_cubeminds_statistics():
    torch = pytest.importorskip("torch")
    rng = np.random.default_rng(0)
    frames = rng.integers(0, 256, (3, 62, 81, 3), dtype=np.uint8)              # sizes the grid does not divide
    rgb = torch.from_numpy(frames[..., ::-1].transpose(0, 3, 1, 2).astype(np.float32) / 255.0)
    got = GV.grid(torch, rgb)
    want = np.stack([cubemind_grid(f) for f in frames])
    assert got.shape == (3, 104) and np.abs(got - want).max() < 2e-6 and not got[:, 100:].any()


class Reader:
    """A card reader's face: a timeline and numbered frames (each frame's pixels hold its display index / 255)."""
    width, height = 8, 6

    def __init__(self, n=50):
        self.n = n

    def isOpened(self):                                          # noqa: N802
        return True

    def get(self, prop):
        return {5: 30.0, 4: self.height, 7: self.n}.get(prop, 0)

    def timeline(self):
        return {"fps": 30.0, "frames": self.n, "width": self.width, "height": self.height}

    def rgb(self, subsample, max_frames):
        for k, i in enumerate(range(subsample - 1, self.n, subsample)):
            if k >= max_frames:
                return
            yield np.full((3, self.height, self.width), i / 255.0, np.float32)


def test_encode_card_writes_one_row_a_read_frame_and_the_timeline(tmp_path, monkeypatch):
    monkeypatch.setattr(GV, "grid_frames", lambda fs: np.stack([np.full(104, f[0, 0, 0] * 255, np.float32) for f in fs]))
    out = tmp_path / "f.npy"
    got = FE.encode_card("x", str(out), subsample=4, reader=Reader(50), batch=5)
    arr = np.load(out)
    assert got["ok"] and got["decoder"] == "vulkan" and got["timeline"]["frames"] == 50
    assert got["max_frames"] == 13 and got["n"] == 12 == arr.shape[0]
    assert np.round(arr[:, 0]).tolist() == [float(4 * k - 1) for k in range(1, 13)]   # the analyzer's frames, in order


def test_encode_card_says_when_the_decoder_refuses(monkeypatch):
    def refuse(path):
        raise RuntimeError("Invalid: mp4: the codec is 'hvc1' (H.265), not H.264")
    monkeypatch.setattr(GV, "Reader", refuse)
    monkeypatch.setattr(GV, "available", lambda: True)
    got = FE.encode_card("x.mp4", "unused.npy")
    assert not got["ok"] and "H.265" in got["refused"]
    monkeypatch.setattr(GV, "available", lambda: False)                     # grilly v1 here: OpenCV, and why
    assert "no hardware decoder" in FE.encode_card("x.mp4", "unused.npy")["refused"]


def test_the_timeline_capture_decodes_nothing():
    cap = eye_runner._Timeline(TIMELINE).VideoCapture("no such file")
    assert cap.isOpened() and cap.get(5) == 30.0 and cap.get(7) == 240
    assert sum(cap.grab() for _ in range(300)) == 240 and cap.retrieve() == (True, None)


cubemind = pytest.mark.skipif(eye_client.python() is None, reason="no CubeMind checkout configured (CUBBY_CUBEMIND)")


@cubemind
def test_runner_with_a_timeline_opens_no_file(tmp_path):
    clip = tmp_path / "c.mp4"
    subprocess.run([str(eye_client.python()), str(MAKE), str(clip), json.dumps({"secs": 8, "cuts": [4.0]})],
                   check=True, capture_output=True, timeout=120)
    f = tmp_path / "f.npy"
    np.save(f, np.random.default_rng(0).standard_normal((20, 104)).astype(np.float32))

    def runner(path, extra):
        out = tmp_path / f"r{len(extra)}.json"
        cmd = [str(eye_client.python()), str(eye_client.RUNNER), str(path), str(out), "--subsample", "3",
               "--max-frames", "20", "--features", str(f), "--frames"] + extra
        subprocess.run(cmd, cwd=str(eye_client.checkout()), capture_output=True, timeout=300,
                       env={**__import__("os").environ, "PYTHONPATH": str(eye_client.checkout())})
        return json.loads(out.read_text(encoding="utf-8"))
    opened = runner(clip, [])
    t = {"fps": opened["fps"], "frames": round(opened["duration_s"] * opened["fps"]), "width": opened["width"],
         "height": opened["height"]}
    blind = runner(tmp_path / "missing.mp4", ["--timeline", json.dumps(t)])
    assert opened["ok"] and blind == opened
