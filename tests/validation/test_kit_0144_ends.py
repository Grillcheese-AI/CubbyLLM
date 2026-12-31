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
    assert st["ends"] == [e] and st["os_stop"]["minutes"] > 0 and st["done"] == ["self"]   # the ceiling's stop first
    assert "the build check failed" in (tmp_path / "remote" / "logs" / "run_pod.log").read_text(encoding="utf-8")
    p = kit(tmp_path, "--ceiling", "1", "--card", json.dumps(GOOD), "--until", "build")
    assert p.returncode == 0, (p.stdout + p.stderr)[-2000:]
    assert "the last box ended in phase build at " + e["at"] in p.stdout and "the box waits" in p.stdout
    st = state_of(tmp_path)
    assert "ended" not in st and st["ends"] == [e] and st["done"] == ["self", "build"]
    assert st["waiting"]["after"] == "build" and 0 < st["waiting"]["minutes"] <= 30   # --until: a wait, capped


def test_a_kit_that_cannot_start_stops_the_box(tmp_path):
    plan = json.loads((POD / "kit_0144_plan.json").read_text(encoding="utf-8"))
    plan["session_ceiling_usd"] = None                                  # its own plan: no ceiling, whatever Nick's is
    (tmp_path / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    p = kit(tmp_path, "--plan", str(tmp_path / "plan.json"))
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


# -- the box's own stops (kit_0144_stop; Cowork, 2026-12-25 12:39) --

import kit_0144_stop as S  # noqa: E402


class _Run:
    """``subprocess.run`` on a box: sudo answers ``sudo_rc``; shutdown keeps systemd's record of a pending stop, in
    ``scheduled`` or (``file=False``: an image that keeps it elsewhere) only in what ``shutdown --show`` says."""

    def __init__(self, scheduled, sudo_rc=0, cancels=True, file=True, show=True):
        self.scheduled, self.sudo_rc, self.cancels, self.file, self.show, self.calls = scheduled, sudo_rc, cancels, file, show, []
        self.pending = file and os.path.exists(scheduled)

    def __call__(self, cmd, **kw):
        self.calls.append(" ".join(cmd))
        if cmd[-2:] == ["shutdown", "--show"]:
            said = "Shutdown scheduled for Thu 2026-12-25 14:00:00 UTC" if self.pending else "No scheduled shutdown."
            return types.SimpleNamespace(returncode=0 if self.show else 1, stdout=said if self.show else "", stderr="")
        if cmd[:3] == ["sudo", "shutdown", "-c"] and self.cancels:
            self.pending = False
            if os.path.exists(self.scheduled):
                os.remove(self.scheduled)
        elif cmd[:3] == ["sudo", "shutdown", "-h"]:
            self.pending = True
            if self.file:
                open(self.scheduled, "w").write(cmd[3])
        return types.SimpleNamespace(returncode=self.sudo_rc if cmd[:2] == ["sudo", "-n"] else 0, stdout="", stderr="")


def test_the_first_stop_is_the_ceilings_whole_hours_and_a_box_without_sudo_refuses(monkeypatch):
    monkeypatch.delenv("CB_KIT_NO_SHUTDOWN", raising=False)
    got = []
    monkeypatch.setattr(S.K, "schedule_os_stop", lambda minutes, dry: got.append((minutes, dry)))
    plan = {"session_ceiling_usd": 10.0, "usd_per_hour": 2.0}
    assert S.first_stop(plan, smoke=False, run=_Run("x", sudo_rc=0)) is None and got == [(300, False)]
    why = S.first_stop(plan, smoke=False, run=_Run("x", sudo_rc=1))
    assert "can't schedule its own stop" in why and "no work starts" in why and got == [(300, False)]
    assert S.first_stop(plan, smoke=True) is None and got == [(300, False)]          # the smoke only says it


def test_a_box_without_sudo_starts_no_work_and_says_so_on_the_remote(tmp_path, monkeypatch):
    monkeypatch.delenv("CB_KIT_NO_SHUTDOWN", raising=False)
    plan = json.loads((POD / "kit_0144_plan.json").read_text(encoding="utf-8"))
    plan["session_ceiling_usd"] = 10.0
    (tmp_path / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    monkeypatch.setattr(S, "sudo_ok", lambda run=None: False)
    got = []
    monkeypatch.setattr(S.K, "schedule_os_stop", lambda minutes, dry: got.append(minutes))
    argv = ["--plan", str(tmp_path / "plan.json"), "--work", str(tmp_path / "work"), "--remote", f"folder:{tmp_path / 'remote'}"]
    with pytest.raises(S.Refused, match="can't schedule its own stop"):
        KIT_M.main(argv)
    st = state_of(tmp_path)
    assert st["ended"]["phase"] == "stop" and st["ended"]["stop"] is None and len(st["ends"]) == 1
    assert got == [] and st["done"] == [] and not (tmp_path / "work" / "inputs" / "pod_inputs.json").exists()


def test_the_stop_is_seen_scheduled_cancelled_and_scheduled_again(tmp_path):
    f = str(tmp_path / "scheduled")
    open(f, "w").write("+60")
    run = _Run(f)
    assert S.stop_check(55, run, f) == ([], f) and open(f).read() == "+55"
    assert run.calls == ["sudo shutdown -c", "sudo shutdown -h +55"]
    os.remove(f)
    bad, how = S.stop_check(55, _Run(f, show=False), f)                 # a box whose stop never took, shown nowhere
    assert how == "" and "isn't scheduled" in bad[0] and "`shutdown --show` doesn't show it" in bad[0]
    open(f, "w").write("+60")
    assert any("didn't cancel" in b for b in S.stop_check(55, _Run(f, cancels=False), f)[0])


def test_an_image_that_keeps_the_stop_elsewhere_is_seen_by_shutdown_show(tmp_path):
    f = str(tmp_path / "scheduled")                                     # never written on this image
    run = _Run(f, file=False)
    run.pending = True                                                  # the first stop took
    assert S.stop_check(55, run, f) == ([], "`shutdown --show`") and not os.path.exists(f)
    assert run.calls.count("sudo -n shutdown --show") == 3              # seen, cancelled, seen again
    run = _Run(f, file=False, cancels=False)
    run.pending = True
    bad, how = S.stop_check(55, run, f)
    assert how == "`shutdown --show`" and "didn't cancel the stop (`shutdown --show` still shows it)" in bad[0]
    run = _Run(f, file=False, show=False)                               # an old systemd: no --show, no file
    run.pending = True
    assert "isn't scheduled" in S.stop_check(55, run, f)[0][0]


class _Odd(FolderRemote):
    def get(self, rel, local):
        open(local, "w", encoding="utf-8").write("something else")
        return local


def test_the_self_check_fails_in_words_when_the_prefix_gives_back_another_object(tmp_path):
    ctx = _ctx(tmp_path, remote=_Odd(str(tmp_path / "remote")))
    with pytest.raises(SystemExit, match="the object read back from checks/self_.* differs"):
        S.self_check(ctx)
    ctx = _ctx(tmp_path, remote=FolderRemote(str(tmp_path / "remote2")))
    S.self_check(ctx)                                                   # the smoke: the remote and the state pass
    assert ctx.state["self_check"]["nonce"]


def test_until_is_a_capped_wait_and_a_box_past_the_cap_records_no_next_line(tmp_path, monkeypatch):
    got = []
    monkeypatch.setattr(S.K, "schedule_os_stop", lambda minutes, dry: got.append(minutes) or ["sudo", "shutdown", "-h", f"+{minutes}"])
    ctx = _ctx(tmp_path, remote=FolderRemote(str(tmp_path / "remote")))
    ctx.plan, ctx.clock.os_stop_minutes = {"until_wait_min": 30}, lambda: 500
    S.wait_after(ctx, "rate")
    w = state_of(tmp_path)["waiting"]
    assert got == [30] and w["after"] == "rate" and w["minutes"] == 30 and w["stop"] == "sudo shutdown -h +30"
    st = dict(ctx.state)
    assert "came within" in S.waited(st, now=w["deadline"] - 1) and "waiting" not in st and not st.get("ends")
    st = dict(ctx.state)
    assert "no next line within 30 minutes" in S.waited(st, now=w["deadline"] + 1)
    assert st["ends"][-1]["phase"] == "rate" and "no next line" in st["ends"][-1]["why"]
    ctx.clock.os_stop_minutes = lambda: 12                              # the ceiling's stop comes sooner: it wins
    S.wait_after(ctx, "rate")
    assert got[-1] == 12


def test_a_held_plan_keeps_the_box_to_its_ceiling_after_a_failure_and_after_until(tmp_path, monkeypatch):
    """Nick, 2026-12-31: "do not kill the machine hold on to it". With the plan's ``hold``, a kit that ends schedules
    the ceiling's own stop (not ``FAIL_STOP_MIN``), and the wait after ``--until`` is the ceiling's too. Without the
    key both are as they were: 5 minutes, and ``until_wait_min``."""
    got = []
    monkeypatch.setattr(S.K, "schedule_os_stop", lambda minutes, dry: got.append(minutes) or ["sudo", "shutdown", "-h", f"+{minutes}"])
    for plan, want_end, want_wait in (({"hold": True, "until_wait_min": 2}, 500, 500), ({"until_wait_min": 2}, 5, 2)):
        ctx = _ctx(tmp_path, remote=FolderRemote(str(tmp_path / f"remote_{len(plan)}")))
        ctx.plan, ctx.clock.os_stop_minutes = plan, lambda: 500
        KIT_M.ended(ctx, "rate", "Traceback ...\nAttributeError: made")
        assert got[-1] == want_end and ctx.state["ended"]["stop"] == f"sudo shutdown -h +{want_end}", plan
        S.wait_after(ctx, "rate")
        assert got[-1] == want_wait and ctx.state["waiting"]["minutes"] == want_wait, plan
