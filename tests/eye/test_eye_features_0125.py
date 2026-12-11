"""Order 0125 (CB_EYE_FEATURES=resnet18): the eye's frames through ResNet-18. Off: the watch's settings, its taste and
the runner's command are what they were. On: the frames the analyzer reads are the ones encoded, their features reach
the runner, the record has its own key and taste, and a failure is "could not watch". The runner with CubeMind's own
analyzer: skipped where no checkout is configured."""
import json
import subprocess
from pathlib import Path

import numpy as np
import pytest

from cubbyllm.bridges import eye_client, eye_runner
from cubbyllm.eye import features as FE, record as R, watch as W

MAKE = Path(__file__).with_name("make_clip.py")


class Cap:
    """A capture of `n` numbered frames (each frame's pixels hold its 1-based index)."""

    def __init__(self, n=100, fps=30.0, height=240):
        self.n, self.i, self.props, self.released = n, 0, {FE._FPS: fps, FE._HEIGHT: height, FE._COUNT: n}, False

    def isOpened(self):                                          # noqa: N802 -- OpenCV's name
        return True

    def get(self, prop):
        return self.props.get(prop, 0)

    def grab(self):
        self.i += 1
        return self.i <= self.n

    def retrieve(self):
        return True, np.full((4, 6, 3), self.i % 256, np.uint8)

    def release(self):
        self.released = True


class Enc:
    backend = "fake"

    def encode(self, frames):
        return np.stack([np.full(512, float(f[0, 0, 0]), np.float32) for f in frames])


def test_read_takes_the_analyzers_frames():
    got = [int(f[0, 0, 0]) for f in FE.read(Cap(20), 3, 4)]
    assert got == [3, 6, 9, 12]                                  # its 1-based count divisible by the step
    assert [int(f[0, 0, 0]) for f in FE.read(Cap(10), 3, 99)] == [3, 6, 9]


def test_plan_is_the_runners():
    assert FE.plan(Cap(900, 30.0, 720), 0, 0, 6000) == (eye_runner.auto_subsample(720, 30.0), 180)
    assert FE.plan(Cap(900, 30.0, 720), 2, 0, 100) == (2, 100)
    assert FE.plan(Cap(900, 0.0), 0, 0, 6000) is None


def test_encode_file_writes_one_row_a_read_frame(tmp_path):
    out = tmp_path / "f.npy"
    cap = Cap(50)
    got = FE.encode_file("x", str(out), subsample=4, max_frames=0, batch=5, cap=cap, encoder=Enc())
    arr = np.load(out)
    assert got["ok"] and got["subsample"] == 4 and got["max_frames"] == 13    # ceil(50 / 4), as the runner plans
    assert got["n"] == 12 == arr.shape[0]                                     # the file ends at frame 50
    assert arr[:, 0].tolist() == [float(4 * k) for k in range(1, 13)]         # batches of 5 keep the order
    assert cap.released


def test_flag_off_leaves_the_watch_as_it_was(tmp_path, monkeypatch):
    monkeypatch.delenv("CB_EYE_FEATURES", raising=False)
    monkeypatch.delenv("CB_SNN_TIMELINE", raising=False)
    clips = tmp_path / "clips"
    clips.mkdir()
    (clips / "a.mp4").write_bytes(b"x")
    monkeypatch.setenv("CUBBY_EYE_ALLOW", str(clips))
    keep, seen = R.Store(tmp_path / "store"), []
    W.watch(clips / "a.mp4", keep=keep, run=lambda p, **k: seen.append(k) or {"ok": False, "error": "x"},
            commit=lambda: "c")
    assert seen == [{"taste": keep.taste, "save": True, **R.SETTINGS}]


def test_flag_on_has_its_own_key_and_taste(tmp_path, monkeypatch):
    monkeypatch.delenv("CB_SNN_TIMELINE", raising=False)
    monkeypatch.setenv("CB_EYE_FEATURES", "resnet18")
    clips = tmp_path / "clips"
    clips.mkdir()
    (clips / "a.mp4").write_bytes(b"x")
    monkeypatch.setenv("CUBBY_EYE_ALLOW", str(clips))
    keep, seen = R.Store(tmp_path / "store"), []
    W.watch(clips / "a.mp4", keep=keep, run=lambda p, **k: seen.append(k) or {"ok": False, "error": "x"},
            commit=lambda: "c")
    k = seen[0]
    assert k["features"] == FE.tag() and k["features"].startswith("resnet18/")
    assert k["taste"] == keep.taste + "_resnet18"
    assert keep.key("d", dict(R.SETTINGS, features=k["features"]), "c") != keep.key("d", dict(R.SETTINGS), "c")


def _fake_runner(monkeypatch, result):
    cmds = []

    def run(cmd, **kw):
        cmds.append(cmd)
        Path(cmd[3]).write_text(json.dumps(result), encoding="utf-8")
        return subprocess.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(eye_client, "checkout", lambda: Path("."))
    monkeypatch.setattr(eye_client, "python", lambda: Path("py"))
    monkeypatch.setattr(eye_client.subprocess, "run", run)
    return cmds


def test_client_off_runs_the_same_command(tmp_path, monkeypatch):
    cmds = _fake_runner(monkeypatch, {"ok": True})
    monkeypatch.setattr(FE, "run", lambda *a, **k: pytest.fail("the pre-pass ran with the flag off"))
    clip = tmp_path / "a.mp4"
    clip.write_bytes(b"x")
    assert eye_client.run(str(clip)) == {"ok": True}
    assert cmds[0][4:] == ["--subsample", "0", "--max-frames", "0", "--cap-frames", "6000", "--seed", "42"]


def test_client_on_hands_the_features_to_the_runner(tmp_path, monkeypatch):
    cmds = _fake_runner(monkeypatch, {"ok": True})
    npy = tmp_path / "f.npy"
    np.save(npy, np.zeros((3, 512), np.float32))
    monkeypatch.setattr(FE, "run", lambda *a, **k: {"ok": True, "features": str(npy), "subsample": 5, "max_frames": 3,
                                                    "n": 3, "backend": "torch", "encode_s": 0.1})
    clip = tmp_path / "a.mp4"
    clip.write_bytes(b"x")
    got = eye_client.run(str(clip), features="resnet18/torch")
    cmd = cmds[0]
    assert cmd[cmd.index("--features") + 1] == str(npy)
    assert cmd[cmd.index("--subsample") + 1] == "5" and cmd[cmd.index("--max-frames") + 1] == "3"
    assert got["encoder"] == {"subsample": 5, "max_frames": 3, "n": 3, "backend": "torch", "encode_s": 0.1}
    assert not npy.exists()                                      # the features file goes with the watch


def test_client_on_a_failed_pre_pass_is_could_not_watch(tmp_path, monkeypatch):
    cmds = _fake_runner(monkeypatch, {"ok": True})
    monkeypatch.setattr(FE, "run", lambda *a, **k: {"ok": False, "error": "features: no frames"})
    clip = tmp_path / "a.mp4"
    clip.write_bytes(b"x")
    assert eye_client.run(str(clip), features="resnet18/torch") == {"ok": False,
                                                                     "error": "could not watch: features: no frames"}
    assert cmds == []


def test_runner_hands_the_rows_in_order():
    class An:
        _extract_frame_features = None
    an, feats = An(), np.arange(6, dtype=np.float32).reshape(3, 2)
    k = eye_runner._fed(an, feats)
    assert [an._extract_frame_features(None)[0].tolist() for _ in range(3)] == feats.tolist() and k == [3]
    with pytest.raises(RuntimeError):
        an._extract_frame_features(None)


cubemind = pytest.mark.skipif(eye_client.python() is None, reason="no CubeMind checkout configured (CUBBY_CUBEMIND)")


@cubemind
def test_runner_with_cubemind_reads_the_features(tmp_path):
    clip = tmp_path / "c.mp4"
    subprocess.run([str(eye_client.python()), str(MAKE), str(clip), json.dumps({"secs": 8, "cuts": [4.0]})],
                   check=True, capture_output=True, timeout=120)
    rng = np.random.default_rng(0)

    def runner(rows, frames=True):
        f = tmp_path / f"f{rows}.npy"
        np.save(f, rng.standard_normal((rows, 512)).astype(np.float32))
        out = tmp_path / f"r{rows}.json"
        cmd = [str(eye_client.python()), str(eye_client.RUNNER), str(clip), str(out), "--subsample", "3",
               "--max-frames", "20", "--features", str(f)] + (["--frames"] if frames else [])
        subprocess.run(cmd, cwd=str(eye_client.checkout()), capture_output=True, timeout=300,
                       env={**__import__("os").environ, "PYTHONPATH": str(eye_client.checkout())})
        return json.loads(out.read_text(encoding="utf-8")), np.load(f)
    res, feats = runner(20)
    assert res["ok"] and res["frames_read"] == 20
    want = [0.0] + [round(float(np.mean(np.abs(feats[k] - feats[k - 1]))), 6) for k in range(1, 20)]
    assert [fr["change"] for fr in res["frames"]] == want      # 0110's change, read off the given features
    assert not runner(19)[0]["ok"] and not runner(25)[0]["ok"]  # a count that differs is an error
