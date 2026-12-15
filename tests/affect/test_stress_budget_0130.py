"""Order 0130 step 1, on the chemistry and the turn: the axes on a chat's chemistry (``CB_HPA=1``), and the stress budget
(``CB_STRESS_BUDGET=1``). Pinned: off, nothing is attached and every part returns what it was given; on, the gap
between messages is integrated, cortisol rises minutes after a threat and comes back, a caught program and a timeout
raise the axes once per record, the budget scales the lines down by at most half and keeps each at least 1, and a
forced load never changes what the ask loop certifies or refuses."""
from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
for p in (ROOT, ROOT / "standin", ROOT / "validation", ROOT / "tests" / "reasoning"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from cubbyllm.affect import stress_axis as S, stress_budget as B  # noqa: E402
from cubbyllm.affect.neurochem import Neurochemistry  # noqa: E402
from cubbyllm.reasoning import ask_budget  # noqa: E402
from cubbyllm.speech import talk_mode  # noqa: E402

FLAGS = ("CB_HPA", "CB_STRESS_BUDGET", "CB_STRESS_LOAD", "CB_TALK_MODE", "CB_ASK_BUDGET")


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    for f in FLAGS:
        monkeypatch.delenv(f, raising=False)
    B.watch(None)
    yield
    B.watch(None)


class Chat:
    def __init__(self, chem=None, mode=None):
        self.chem, self.talk_mode = chem or Neurochemistry(), mode


# -- off -------------------------------------------------------------------------------------------------------------
def test_off_nothing_is_attached_and_every_part_returns_what_it_was_given(monkeypatch):
    from cubbyllm.speech.chat import CubbyChat
    from cubbyllm.speech.identity import load_facts

    class Quiet:
        name = "quiet"

        def emit(self, prompt, **kw):
            return "neutral — neutral"
    c = CubbyChat(Quiet(), load_facts())
    c.nudge("this is urgent, a dangerous fire!")
    assert not hasattr(c.chem, "axis") and B.current() is None
    base = {"tool_calls": 8, "vm_runs": 16, "wall_s": 10.0, "reads": 256}
    assert B.budget(base) == base
    assert B.fast_first(["emitter", "hippocampus"], {"hippocampus": 0.05, "emitter": 1.0}) == ["emitter", "hippocampus"]
    assert talk_mode.lean(Chat()) is None and talk_mode.of(Chat()) is None
    rec = {"plan": "p", "verified": False, "reason": "contradiction"}
    assert S.after_turn(c.chem, rec) is None and "stress" not in rec
    monkeypatch.setenv("CB_ASK_BUDGET", "6")
    assert ask_budget.budget_s() == 6.0


# -- the axes on a chat's chemistry -----------------------------------------------------------------------------------
def test_tick_attaches_then_integrates_the_gap_in_idle_frames(monkeypatch):
    monkeypatch.setenv("CB_HPA", "1")
    chem = Neurochemistry()
    assert S.tick(chem, now=0.0) == 0 and chem.axis.t == 0.0
    assert S.tick(chem, now=600.0) == 20 and chem.axis.t == 600.0          # ten minutes: 20 frames of 30 s
    assert S.tick(chem, now=600.0 + 6 * 3600) == S.MAX_IDLE                 # six hours: capped at two
    assert chem.axis.t == 600.0 + 6 * 3600


def test_cortisol_rises_minutes_after_a_threat_and_comes_back(monkeypatch):
    monkeypatch.setenv("CB_HPA", "1")
    chem = Neurochemistry()
    rest = chem.quiescent()["C"]
    S.tick(chem, now=0.0)
    chem.step_message({"threat": 1.0})
    assert chem.cortisol == pytest.approx(rest)                 # the cascade takes minutes, not a frame
    S.tick(chem, now=18 * 60.0)
    chem.step_message({})
    risen = chem.cortisol
    assert risen > rest + 0.2
    S.tick(chem, now=150 * 60.0)
    chem.step_message({})
    assert chem.cortisol < rest + 0.1 * (risen - rest) + 1e-3


def test_pain_and_surge_through_the_ode_drive_the_axes(monkeypatch):
    monkeypatch.setenv("CB_HPA", "1")
    for frame in ({"pain": 1.0}, {"surge": 0.8}, {"threat": 0.7}):
        chem = Neurochemistry()
        S.tick(chem, now=0.0)
        chem.step_message(frame)
        assert chem.axis.T == pytest.approx(max(frame.values()))


def test_a_caught_program_and_a_timeout_are_felt_once_per_record(monkeypatch):
    monkeypatch.setenv("CB_HPA", "1")
    chem = Neurochemistry()
    S.tick(chem, now=0.0)
    rec = {"plan": "p", "verified": False, "reason": "contradiction", "budget": {"over": True}}
    st = S.after_turn(chem, rec)
    assert st["felt"] == ["caught", "timeout"] and chem.axis.T == pytest.approx(S.CAUGHT)
    chem.axis.T = 0.0
    S.after_turn(chem, rec)                                    # the board sees the brain's record again
    assert chem.axis.T == 0.0 and rec["stress"]["felt"] == ["caught", "timeout"]


# -- the budget ------------------------------------------------------------------------------------------------------
def test_the_arms_read_the_axes_or_the_ode_and_a_forced_load_wins(monkeypatch):
    monkeypatch.setenv("CB_STRESS_BUDGET", "1")
    chem = Neurochemistry()
    assert B.arms(chem) == {"sam": 0.0, "hpa": 0.0, "load": 0.0}
    chem.noradrenaline, chem.cortisol = 0.90, 0.80
    assert B.arms(chem) == {"sam": 1.0, "hpa": 1.0, "load": 1.0}
    chem.axis = S.StressAxes(now=0.0)
    chem.axis.A, chem.axis.C = 1.0, 3.0
    a = B.arms(chem)
    assert a["sam"] == pytest.approx(0.5) and a["hpa"] == pytest.approx(0.75) and a["load"] == a["hpa"]
    monkeypatch.setenv("CB_STRESS_LOAD", "0")
    assert B.arms(chem)["load"] == 0.0


def test_the_budget_halves_at_most_and_keeps_every_line_at_least_one(monkeypatch):
    monkeypatch.setenv("CB_STRESS_BUDGET", "1")
    base = {"tool_calls": 8, "vm_runs": 1, "wall_s": 10.0, "reads": 256, "fetches": 2}
    monkeypatch.setenv("CB_STRESS_LOAD", "1")
    full = B.budget(base)
    assert full == {"tool_calls": 4, "vm_runs": 1, "wall_s": 5.0, "reads": 256, "fetches": 2}
    monkeypatch.setenv("CB_STRESS_LOAD", "0")
    assert B.budget(base) == base
    monkeypatch.setenv("CB_STRESS_LOAD", "0.5")
    assert B.budget(base)["tool_calls"] == 6 and B.budget(base)["wall_s"] == 7.5


def test_stress_never_cuts_the_wait_for_facts(monkeypatch):
    """Cowork's ruling after the cold read (2026-12-14): the ask's deadline (0092) is the same at load 0 and load 1,
    and so is the clock an ask runs under, while the harness's wall time still shrinks."""
    monkeypatch.setenv("CB_STRESS_BUDGET", "1")
    monkeypatch.setenv("CB_ASK_BUDGET", "6")
    seen = {}
    for load in ("0", "1"):
        monkeypatch.setenv("CB_STRESS_LOAD", load)
        with ask_budget.clock() as c:
            seen[load] = (ask_budget.budget_s(), c is not None and not ask_budget.over())
        seen[load] += (B.budget({"wall_s": 10.0})["wall_s"],)
    assert seen["0"][:2] == seen["1"][:2] == (6.0, True)
    assert (seen["0"][2], seen["1"][2]) == (10.0, 5.0)


def test_the_harness_frame_takes_the_scaled_budget(monkeypatch):
    from cubby_serve.harness import Harness
    monkeypatch.setenv("CB_STRESS_BUDGET", "1")
    monkeypatch.setenv("CB_STRESS_LOAD", "1")
    h = Harness.__new__(Harness)
    h.config, h.generation = {"budget": {"tool_calls": 6}}, "g"
    f = h.frame_for("fact", "q", "t1", hormones={})
    assert (f.budget.tool_calls, f.budget.vm_runs, f.budget.wall_s) == (3, 8, 5.0)
    monkeypatch.delenv("CB_STRESS_BUDGET")
    f = h.frame_for("fact", "q", "t1", hormones={})
    assert (f.budget.tool_calls, f.budget.vm_runs, f.budget.wall_s) == (6, 16, 10.0)


def test_stressed_talk_leans_direct_unless_the_user_chose_chatty(monkeypatch):
    monkeypatch.setenv("CB_STRESS_BUDGET", "1")
    monkeypatch.setenv("CB_STRESS_LOAD", "1")
    assert talk_mode.lean(Chat()) == talk_mode.DIRECT
    assert talk_mode.lean(Chat(mode=talk_mode.CHATTY)) is None
    monkeypatch.setenv("CB_TALK_MODE", "chatty")
    assert talk_mode.of(Chat()) == talk_mode.DIRECT and talk_mode.of(Chat(mode=talk_mode.CHATTY)) == talk_mode.CHATTY
    monkeypatch.setenv("CB_STRESS_LOAD", "0.2")
    assert talk_mode.of(Chat()) == talk_mode.CHATTY


def test_stressed_the_fast_proposer_goes_first_and_none_is_dropped(monkeypatch):
    monkeypatch.setenv("CB_STRESS_BUDGET", "1")
    monkeypatch.setenv("CB_STRESS_LOAD", "1")
    costs = {"hippocampus": 0.05, "emitter": 1.0}
    assert B.fast_first(["emitter", "hippocampus"], costs) == ["hippocampus", "emitter"]
    monkeypatch.setenv("CB_STRESS_LOAD", "0")
    assert B.fast_first(["emitter", "hippocampus"], costs) == ["emitter", "hippocampus"]


def test_a_forced_load_never_changes_what_the_ask_loop_certifies_or_refuses(monkeypatch):
    from cubbyllm.reasoning import ask_recall as R
    from cubbyllm.reasoning.striatum import question_shape
    from test_ask_recall import QH, QJ, loop
    monkeypatch.setenv("CB_ASK_MEMORY", "1")
    monkeypatch.setenv("CB_ASK_MEMORY_WRITE", "1")
    monkeypatch.setenv("CB_STRESS_BUDGET", "1")
    asks = (QJ, QJ, QH, QH, "Tell me something about Marie", QJ)
    got, first = {}, {}
    for load in ("0", "1"):
        monkeypatch.setenv("CB_STRESS_LOAD", load)
        lp = loop()
        R.mount(lp)
        lp.hippocampus.write(QJ, ["country of citizenship", "capital"], "jean", [], "paris")
        for q in asks:                                     # the striatum would ask the emitter first on every shape
            lp.striatum.expected[lp.striatum.key("emitter", question_shape(q))] = 5.0
        recs = [lp.ask(q) for q in asks]
        got[load] = [(r["verified"], r["answer"], r["reason"]) for r in recs]
        first[load] = [(r.get("memory") or {}).get("order", [None])[0] for r in recs]
    assert first["0"][0] == "emitter" and first["1"][0] == "hippocampus"   # the load moved the order ...
    assert got["0"] == got["1"]                                            # ... and nothing certified or refused
    assert any(v for v, _a, _r in got["1"]) and any(not v for v, _a, _r in got["1"])
