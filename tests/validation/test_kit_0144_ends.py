"""How the rented box's kit ends (``validation/pod/kit_0144.py``, ``pod_train.Watcher``; Cowork, 2026-12-25 12:21).

- A kit that ends before ``done`` (a failed check, an exception, a phase that did not finish) leaves why in the state
  on the remote, sends its logs up and stops the box (the smoke only says the stop); the next box says the last end
  and keeps it in ``ends``. One that can't start stops the box too. A failing remote still gets the box stopped, the
  stop first.
- The watcher's uploads failing past ``give_up_s``, or its thread dying, end the trainer and leave a verdict that the
  arm's runner raises, so the kit's end takes it.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import time
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
POD = ROOT / "validation" / "pod"
sys.path.insert(0, str(POD))
KIT = POD / "kit_0144.py"

import kit_0144 as KIT_M  # noqa: E402
import pod_train as PT  # noqa: E402
from pod_remote import FolderRemote  # noqa: E402

GOOD = {"driver": "570.86.15", "name": "NVIDIA RTX PRO 6000 Blackwell Server Edition", "torch": "2.7.0+cu128",
        "cuda": "12.8", "capability": [12, 0], "arch_list": ["sm_90", "sm_100", "sm_120"], "gib": 94.97, "matmul": True}


def kit(tmp_path, *extra):
    cmd = [sys.executable, "-u", str(KIT), "--smoke", "--work", str(tmp_path / "work"), "--remote",
           f"folder:{tmp_path / 'remote'}", "--kernel-tests", *extra]
    return subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=600)


def state_of(tmp_path):
    return json.loads((tmp_path / "remote" / "pod_state.json").read_text(encoding="utf-8"))


def test_a_failed_build_leaves_why_on_the_remote_stops_the_box_and_the_next_box_says_it(tmp_path):
    p = kit(tmp_path, "--ceiling", "1", "--card", json.dumps(dict(GOOD, driver="550.54.15")))
    out = p.stdout + p.stderr
    assert p.returncode != 0 and "the box stops in 5 minutes (sudo shutdown -h +5)" in out, out[-2000:]
    st = state_of(tmp_path)
    e = st["ended"]
    assert e["phase"] == "build" and "the build check failed" in e["why"] and e["stop"] == "sudo shutdown -h +5"
    assert st["ends"] == [e] and "os_stop" not in st                  # the ceiling's stop was never scheduled
    assert "the build check failed" in (tmp_path / "remote" / "logs" / "run_pod.log").read_text(encoding="utf-8")
    p = kit(tmp_path, "--ceiling", "1", "--card", json.dumps(GOOD), "--until", "build")
    assert p.returncode == 0, (p.stdout + p.stderr)[-2000:]
    assert "the last box ended in phase build at " + e["at"] in p.stdout
    st = state_of(tmp_path)
    assert "ended" not in st and st["ends"] == [e] and st["done"] == ["build"]


def test_a_kit_that_cannot_start_stops_the_box(tmp_path):
    p = kit(tmp_path)                                                   # no ceiling: the plan's is Nick's, null
    assert p.returncode != 0
    assert "the kit could not start; the box stops in 5 minutes" in p.stdout and "the plan has no" in p.stdout


class _Down:
    """A remote that fails every upload."""

    def put(self, local, rel):
        raise OSError("the remote is down")


def _ctx(tmp_path, remote=None):
    clock = types.SimpleNamespace(tick=lambda: None)
    logs = tmp_path / "logs"
    logs.mkdir(exist_ok=True)
    (logs / "run_pod.log").write_text("", encoding="utf-8")
    return types.SimpleNamespace(state={"done": []}, remote=remote or _Down(), work=str(tmp_path / "work"),
                                 logs=str(logs), clock=clock, smoke=True, child=None,
                                 run_dir=lambda arm: str(tmp_path / "runs" / arm))


def test_a_remote_that_fails_still_gets_the_box_stopped_and_the_stop_comes_first(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(KIT_M.K, "schedule_os_stop", lambda minutes, dry: calls.append((minutes, dry)))
    real_write = KIT_M.write_state
    monkeypatch.setattr(KIT_M, "write_state", lambda *a: (calls.append("state"), real_write(*a)))
    ctx = _ctx(tmp_path)
    KIT_M.ended(ctx, "pair", "Traceback ...\nRuntimeError: boom")      # raises nothing
    assert calls == [(5, True), "state"]                                # the stop, then the state (whose put fails)
    assert ctx.state["ended"]["why"].endswith("RuntimeError: boom") and ctx.state["ended"]["phase"] == "pair"
    calls.clear()
    KIT_M.ended(ctx, "pair", "stopped by hand (Ctrl-C)", stop=False)   # Ctrl-C: someone is at the box
    assert calls == ["state"] and ctx.state["ended"]["stop"] is None and len(ctx.state["ends"]) == 2


def _slot(tmp_path, arm, step):
    d = tmp_path / "runs" / arm
    d.mkdir(parents=True, exist_ok=True)
    (d / "x_slot0.pt").write_bytes(b"0" * 10)
    (d / "x_slot0.pt.json").write_text(json.dumps({"step": step, "bytes": 10}), encoding="utf-8")


def _child():
    return subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])


def test_uploads_failing_past_the_give_up_end_the_trainer_and_the_arm_raises_why(tmp_path):
    ctx = _ctx(tmp_path)
    _slot(tmp_path, "a", 3)
    ctx.child = _child()
    w = PT.Watcher(ctx, "a", 0.05)
    w.give_up_s = 0.2
    w.start()
    ctx.child.wait(timeout=30)                                          # the watcher ended it
    w.stop.set()
    w.join(timeout=30)
    assert "uploads failed for" in w.verdict and "the remote is down" in w.verdict
    assert ctx.state["watcher"]["a"]["failed_passes"] >= 2 and "last_step_uploaded" not in ctx.state
    with pytest.raises(SystemExit, match="a: uploads failed"):
        PT.checked(w, "a")


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")   # it dies by design
def test_a_watcher_that_dies_ends_the_trainer_with_its_reason(tmp_path, monkeypatch):
    class Died(BaseException):
        pass

    ctx = _ctx(tmp_path, remote=FolderRemote(str(tmp_path / "remote")))
    ctx.child = _child()
    w = PT.Watcher(ctx, "a", 0.05)
    monkeypatch.setattr(w, "failed", lambda e, final=False: (_ for _ in ()).throw(Died("a full disk")))
    monkeypatch.setattr(w, "once", lambda: (_ for _ in ()).throw(OSError("no space left")))
    w.start()
    ctx.child.wait(timeout=30)
    w.join(timeout=30)
    assert not w.is_alive() and "the watcher died" in w.verdict and "a full disk" in w.verdict
    with pytest.raises(SystemExit, match="a: the watcher died"):
        PT.checked(w, "a")


def test_a_watcher_that_uploads_resets_its_failures_and_leaves_no_verdict(tmp_path):
    ctx = _ctx(tmp_path, remote=FolderRemote(str(tmp_path / "remote")))
    _slot(tmp_path, "a", 4)
    w = PT.Watcher(ctx, "a", 0.05)
    w.give_up_s = 0.0
    w.start()
    t = time.time()
    while "last_step_uploaded" not in ctx.state and time.time() - t < 20:
        time.sleep(0.05)
    w.stop.set()
    w.join(timeout=30)
    assert w.verdict is None and ctx.state["last_step_uploaded"]["a"]["step"] == 4
    PT.checked(w, "a")                                                  # no verdict: nothing raised
    assert os.path.exists(tmp_path / "remote" / "runs" / "a" / "x_slot0.pt")
