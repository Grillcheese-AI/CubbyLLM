"""A held box's ceiling moved by a line (``kit_0144_next.py``, ``launch_0161_next.py``; Nick, 2026-12-31: "let the
machine run until im back as I dont know if it will be monday or tuesday yet"). On a folder remote:

- a line with ``ceiling_usd`` and a phase to run moves the state's plan and clock to it before the kit runs again,
  each move kept in ``state['ceilings']``;
- a line with ``ceiling_usd`` and a phase already done only moves the ceiling: the OS stop is armed again from the
  new hours, the wait goes on and nothing runs;
- a ceiling over ``MAX_CEILING_USD``, not a number, or at or under what is spent with the reserve, is refused in words
  and the ceiling stays; the launcher refuses Nick's cap's breach before writing and lets a ceiling-only line up.
"""
from __future__ import annotations

import json
import sys
import types

import pytest

from test_next_0161 import BLOCK, BOX, C1, HELD, KEYS, PLAN, good, stage, write_line  # noqa: F401

import kit_0144_next as NX  # noqa: E402
import launch_0161_next as LN  # noqa: E402
from pod_remote import FolderRemote  # noqa: E402


class Clock:
    """The kit's clock as it reads the state: its hours from ``state['clock']['ceiling_usd']``."""

    def __init__(self, state, used_h=0.5):
        self.state, self.used = state, used_h

    def used_h(self):
        return self.used

    def os_stop_minutes(self):
        c = self.state["clock"]
        return max(1, int((c["ceiling_usd"] / c["usd_per_hour"] - self.used) * 60))

    def tick(self):
        pass


def setup(tmp_path, done=("self", "build", "fetch", "kernels", "rate", "flex", "pair", "trunk_step")):
    remote_dir = tmp_path / "remote"
    remote_dir.mkdir(parents=True)
    work = tmp_path / "box" / "kit"
    (work / "logs").mkdir(parents=True)
    state = {"done": list(done), "plan": {"hold": True, "session_ceiling_usd": 20.0, "usd_per_hour": 2.24208, "reserve_h": 0.5},
             "clock": {"used_h": 0.5, "ceiling_usd": 20.0, "usd_per_hour": 2.24208}, "waiting": {"after": "trunk_step"}}
    ctx = types.SimpleNamespace(plan=state["plan"], state=state, remote=FolderRemote(str(remote_dir)), work=str(work),
                                logs=str(work / "logs"), smoke=False)
    ctx.clock = Clock(state)
    a = types.SimpleNamespace(plan=PLAN, work=str(work), remote=f"folder:{remote_dir}", until="trunk_step", smoke=False)
    return remote_dir, ctx, a


def run(ctx, a, polls=3):
    execs, stops, n = [], [], [0]

    def sleep(_s):
        n[0] += 1
        if n[0] >= polls:
            ctx.clock.used = ctx.state["clock"]["ceiling_usd"] / ctx.state["clock"]["usd_per_hour"]   # the clock runs out

    how = NX.wait(ctx, a, exec_fn=lambda root, cmd: execs.append((root, cmd)), sleep=sleep, poll_s=0,
                  stop_run=lambda cmd, **k: stops.append(cmd))
    return how, execs, stops


def test_a_line_with_a_ceiling_and_a_phase_moves_the_plan_and_the_clock_before_the_kit_runs_again(tmp_path):
    remote_dir, ctx, a = setup(tmp_path)
    stage(remote_dir, C1)
    write_line(remote_dir, good(argv=["--until", "trunk"], ceiling_usd=330))
    how, execs, stops = run(ctx, a)
    assert how == "taken" and len(execs) == 1 and execs[0][1][-2:] == ["--until", "trunk"] and stops == []
    st = json.loads((remote_dir / "pod_state.json").read_text(encoding="utf-8"))
    assert st["plan"]["session_ceiling_usd"] == 330.0 and st["clock"]["ceiling_usd"] == 330.0
    assert st["ceilings"][-1]["from"] == 20.0 and st["ceilings"][-1]["to"] == 330.0
    assert st["next"]["last"]["taken"] is True and st["next"]["last"]["ceiling_usd"] == 330


def test_a_ceiling_with_a_phase_done_only_moves_the_ceiling_and_arms_the_stop_again(tmp_path):
    remote_dir, ctx, a = setup(tmp_path)
    stage(remote_dir, C1)
    write_line(remote_dir, good(argv=["--until", "trunk_step"], ceiling_usd=330))
    how, execs, stops = run(ctx, a)
    assert how == "ceiling" and execs == []                       # nothing ran; the wait went on to the (new) ceiling
    want = int((330 / 2.24208 - 0.5) * 60)
    assert stops == [["sudo", "shutdown", "-h", f"+{want}"]]
    st = json.loads((remote_dir / "pod_state.json").read_text(encoding="utf-8"))
    assert st["plan"]["session_ceiling_usd"] == 330.0 and st["next"]["last"]["ceiling_only"] is True
    assert st["next"]["last"]["os_stop_min"] == want and st["waiting"]["minutes"] == want


@pytest.mark.parametrize("ceiling, said", [
    (331, "ceiling_usd is not a number"),
    ("330", "ceiling_usd is not a number"),
    (True, "ceiling_usd is not a number"),
    (0, "ceiling_usd is not a number"),
    (2.0, "is not above"),
])
def test_a_ceiling_over_the_cap_not_a_number_or_under_the_spend_is_refused_and_the_ceiling_stays(tmp_path, ceiling, said):
    remote_dir, ctx, a = setup(tmp_path)
    stage(remote_dir, C1)
    write_line(remote_dir, good(argv=["--until", "trunk"], ceiling_usd=ceiling))
    how, execs, stops = run(ctx, a)
    assert how == "ceiling" and execs == [] and stops == []
    assert said in ctx.state["next"]["last"]["refused"]
    assert ctx.state["plan"]["session_ceiling_usd"] == 20.0 and ctx.state["clock"]["ceiling_usd"] == 20.0


def test_the_launcher_refuses_a_ceiling_over_nicks_cap_and_lets_a_ceiling_only_line_up():
    done = dict(HELD, done=["self", "build", "fetch", "kernels", "rate", "flex", "pair", "trunk_step"])
    assert any("is done" in b for b in LN.refusals(BLOCK, C1, "trunk_step", KEYS, [BOX], done))
    assert LN.refusals(BLOCK, C1, "trunk_step", KEYS, [BOX], done, ceiling_usd=330) == []
    line = LN.line_for(C1, "trunk_step", now=1767000000, ceiling_usd=330)
    assert NX.check(line) == (C1, ["--until", "trunk_step"]) and line["ceiling_usd"] == 330.0
    calls, said = [], []
    aws = types.SimpleNamespace(keys=lambda b, p: KEYS, instances=lambda tag: [BOX], state=lambda b, p: done,
                                call=lambda *x, **k: calls.append(x))
    blocks = {"tag": {}, "blocks": {"g6e": BLOCK}}
    a = types.SimpleNamespace(block="g6e", commit=C1, until="trunk_step", dry=False, ceiling_usd=NX.MAX_CEILING_USD + 1)
    assert LN.cmd_next(a, aws, {"bucket": "made-bucket"}, blocks, say=said.append) == 3 and calls == []
    a.ceiling_usd = 330
    assert LN.cmd_next(a, aws, {"bucket": "made-bucket"}, blocks, say=said.append) == 0 and len(calls) == 1
    assert '"ceiling_usd": 330.0' in said[-2]
