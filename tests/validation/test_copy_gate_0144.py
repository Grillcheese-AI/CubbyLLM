"""The trunk's copy gate (``validation/copy_gate.py``; order 0144, Cowork 2026-12-31 11:46) and its wiring: the gate
read on real curves (the 450M base's passes, pair's two base-v2 arms are stopped at step 750), each rule on a faked run,
the gate file across a resume, the trainer stopped by it at the smoke's shape with its slot saved, the kit's trunk not
running a stopped trunk again, the pair's separate arm ended at its step-1,000 slot, and item 4's reach.
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "validation"))
sys.path.insert(0, str(ROOT / "validation" / "pod"))

from copy_gate import CopyGate  # noqa: E402

GATE = {"bar": 11.5, "by_step": 1000, "every": 250, "rise_evals": 3}
#: the copy probe and the mix at 250, 500, 750 and 1,000: the 450M base (its own metrics) and pair's two arms (the box)
BASE = [(250, 12.613, 4.957), (500, 12.285, 4.055), (750, 9.913, 3.623), (1000, 6.840, 3.443)]
TIED = [(250, 12.471, 5.896), (500, 12.486, 5.023), (750, 12.794, 4.625), (1000, 12.600, 4.385)]
SEPARATE = [(250, 12.279, 5.158), (500, 13.316, 4.519), (750, 13.567, 4.310)]


def run(gate, rows):
    for step, copy, mix in rows:
        why = gate.see(step, copy, mix)
        if why:
            return step, why
    return None, None


def test_the_base_passes_and_both_small_arms_stop_at_750_on_the_rise():
    g = CopyGate(**GATE)
    assert run(g, BASE) == (None, None) and g.passed["step"] == 750 and g.stopped is None
    for rows in (TIED, SEPARATE):
        step, why = run(CopyGate(**GATE), rows)
        assert step == 750 and "rose across 3 evaluations" in why, why


def test_the_bar_the_finite_mix_and_the_rise_each_stop_a_faked_run_and_a_pass_is_never_read_again():
    step, why = run(CopyGate(**GATE), [(250, 12.6, 5.0), (500, 12.5, 4.5), (750, 12.6, 4.3), (1000, 12.4, 4.1)])
    assert step == 1000 and "no copy under 11.5 by step 1000" in why
    step, why = run(CopyGate(**GATE), [(250, 12.6, 5.0), (500, 12.5, math.nan)])
    assert step == 500 and "not finite" in why
    g = CopyGate(**GATE)
    assert run(g, [(250, 12.6, 5.0), (500, 11.4, 4.5), (750, 13.0, 4.3), (1000, 14.0, 4.1), (1250, math.inf, 4.0)]) == (None, None)
    assert g.passed["step"] == 500 and [r["step"] for r in g.seen] == [250, 500]
    # between the 250-step marks a rise is not read (the base's 10-step noise), and step 0 is never read
    g = CopyGate(**GATE)
    assert run(g, [(0, 11.0, 12.0), (10, 12.0, 9.0), (20, 12.1, 8.0), (30, 12.2, 7.0), (250, 12.5, 5.0)]) == (None, None)
    assert g.passed is None and g.seen[0]["step"] == 10


def test_the_gate_file_carries_the_history_across_a_resume_and_a_stopped_gate_stays_stopped(tmp_path):
    path = str(tmp_path / "k0144_trunk_gate.json")
    assert run(CopyGate(**GATE, path=path), SEPARATE[:2]) == (None, None)
    g = CopyGate(**GATE, path=path)                      # the trainer resumed: the same two evaluations behind it
    assert [r["step"] for r in g.seen] == [250, 500]
    step, why = run(g, SEPARATE[2:])
    assert step == 750 and json.load(open(path, encoding="utf-8"))["stopped"]["step"] == 750
    assert CopyGate(**GATE, path=path).stopped["why"] == why
    with pytest.raises(ValueError):
        CopyGate.from_env(json.dumps({"bar": 11.5, "by_step": 1000}))


def test_the_committed_gate_is_cowork_s():
    cfg = json.loads((ROOT / "validation" / "pod" / "trunk_0144.json").read_text(encoding="utf-8"))
    assert cfg["copy_gate"] == GATE and "11:46" in cfg["_copy_gate"]
    import kit_0144_trunk as KR
    assert json.loads(KR.gate_env(cfg)["CB_COPY_GATE"]) == GATE and KR.gate_env({}) == {}


def test_item_4_s_reach_at_the_approved_shape_is_the_three_anchors():
    import kit_0144_flex as KX
    plan = json.loads((ROOT / "validation" / "pod" / "kit_0144_plan_g6e.json").read_text(encoding="utf-8"))
    env = dict(plan["base"], **plan["fixed"], **plan["rate"]["shapes"]["approved_flex"])
    r = KX.reach(env)
    assert (r["S"], r["distance"], r["attending"], r["local"], r["anchors"], r["reach"]) == (2048, 1023, 10, 7, 3, 3)
    assert KX.reach({"CB_S": "1024", "CB_L": "32", "CB_WINDOW": "512"})["reach"] == 11     # the 450M base: all of them


def test_the_pair_s_separate_arm_is_ended_at_its_step_1000_slot_and_not_resumed(tmp_path, monkeypatch):
    import kit_0144_stop as KS
    from test_trunk_0144 import configure, smoke_ctx
    configure(monkeypatch, tmp_path)
    ctx = smoke_ctx(tmp_path / "w", tmp_path / "remote")
    pr = {"done": ["tied"]}
    ctx.state["last_step_uploaded"] = {"separate": {"step": 999}}
    assert KS.pair_ended(ctx, pr, "separate") is False and "separate" not in pr["done"]
    ctx.state["last_step_uploaded"] = {"separate": {"step": 1003}}
    assert KS.pair_ended(ctx, pr, "separate") is True and pr["done"] == ["tied", "separate"]
    assert pr["ended"]["separate"]["step"] == 1003 and KS.pair_ended(ctx, {}, "tied") is False


@pytest.mark.skipif(os.environ.get("CB_POD_TESTS") == "0", reason="CB_POD_TESTS=0")
def test_a_trunk_the_gate_stops_saves_its_slot_there_is_not_run_again_and_says_why(tmp_path, monkeypatch):
    import kit_0144_trunk as KR
    from test_trunk_0144 import HELD, configure, smoke_ctx, trunk_corpus
    configure(monkeypatch, tmp_path)
    cfg = json.loads((tmp_path / "trunk.json").read_text(encoding="utf-8"))
    cfg["env"].update(CB_EVAL="4", CB_CKPT_MIN="100000")         # the only slot is the one the gate's stop saves
    cfg["copy_gate"] = {"bar": 0.0, "by_step": 8, "every": 4, "rise_evals": 3}   # nothing copies under 0 by step 8
    (tmp_path / "trunk.json").write_text(json.dumps(cfg), encoding="utf-8")
    remote = tmp_path / "remote"
    ctx = smoke_ctx(tmp_path / "w", remote)
    trunk_corpus(remote)
    ctx.state["rate"] = {"approved": {"micro": 2}}
    ctx.state["trunk_step"] = {"grad": HELD}
    calls = []
    real = KR.train_one
    monkeypatch.setattr(KR, "train_one", lambda c, arm, env: calls.append(env.get("CB_COPY_GATE")) or real(c, arm, env))
    assert KR.trunk(ctx) is False and len(calls) == 1                    # not run again
    rec = ctx.state["trunk"]
    assert rec["gate"]["stopped"]["step"] == 8 and "no copy under 0 by step 8" in rec["stopped"], rec
    assert ctx.state["last_step_uploaded"]["trunk"]["step"] == 8         # the slot saved at the gate's evaluation, up
    assert (remote / "runs" / "trunk" / "k0144_trunk_gate.json").exists()
    assert not (remote / "runs" / "trunk" / "k0144_trunk_final.pt").exists()
    log = (tmp_path / "w" / "logs" / "train_trunk.log").read_text(encoding="utf-8", errors="replace")
    assert "the copy gate: no copy under 0 by step 8" in log, log[-2000:]
