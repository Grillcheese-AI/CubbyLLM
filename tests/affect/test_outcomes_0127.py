"""Order 0127: Cubby feels its own outcomes (``CB_MOOD_OUTCOMES=1``).

Pinned: a refusal never brings pain or threat; from the same state the ODE's valence after a wrong answer is below the
valence after a refusal, which is at most the valence after a certified answer; a refusal's surprise is |delta| only
when the striatum expected to certify; the turn's record carries the eight scales; the gap finder orders by salience
only when on; off, a turn's record and the hormones are what they were.
"""
from __future__ import annotations

import copy
import random

import pytest

from cubbyllm.affect import mood, outcomes as O
from cubbyllm.affect.neurochem import Neurochemistry
from cubbyllm.reasoning.striatum import REWARD
from cubbyllm.selfimprove.gaps import GapFinder, Rule
from cubbyllm.selfimprove.ledger import Ledger


def _states(n=40, seed=0):
    """Neurochemistries driven to varied states (pain, rewards and threat included)."""
    rng = random.Random(seed)
    for _ in range(n):
        c = Neurochemistry()
        for _ in range(rng.randint(0, 12)):
            c.update(novelty=rng.random(), threat=rng.random() * rng.choice([0, 1]), focus=rng.random(),
                     valence=rng.uniform(-1, 1), social=rng.random(), pain=rng.choice([0, 0, 0.6, 1.0]),
                     reward=rng.choice([0, 0, 0.8]))
        yield c


def test_the_frames():
    for d in (-1.0, -0.3, 0.0, 0.4, 5.0):
        f = O.frame("refused", d)
        assert "pain" not in f and "threat" not in f
        assert f == ({"curiosity": min(1.0, -d)} if d < 0 else {})
        assert O.frame("certified", d) == {"reward": max(0.0, d)}
        assert O.frame("wrong", d) == {"pain": 1.0}
    assert O.surprise("refused", -0.7) == 0.7 and O.surprise("refused", 0.2) == 0.0 and O.surprise("certified", -1) == 0
    with pytest.raises(ValueError):
        O.frame("maybe", 0.0)


@pytest.mark.parametrize("v", [-5.0, -1.0, 0.0, 0.3, 0.9, 1.0])
def test_the_invariants_from_the_same_state(v):
    for c in _states():
        after = {}
        for o in O.OUTCOMES:
            x = copy.deepcopy(c)
            O.feel(x, o, REWARD[o] - v)
            after[o] = x
        assert after["refused"].pain <= c.pain                               # a refusal never hurts
        assert after["wrong"].valence < after["refused"].valence <= after["certified"].valence


def test_a_surprise_is_excitement_not_anger_and_a_reward_meets_it():
    """Nick, 2026-12-11: "a surprise should not be anger but excitement"; "surprise should push the model dopamine and
    make it want to fulfill the curiosity"."""
    pain_free = [c for c in _states(200, seed=3) if c.pain < 0.3]     # after a wrong answer, pain pins serotonin at its
    assert len(pain_free) > 20                                       # floor, and a dopamine push reads as anger there
    for c in pain_free:
        s, idle = copy.deepcopy(c), copy.deepcopy(c)
        O.feel(s, "refused", -0.8)
        O.feel(idle, "refused", 0.0)                                         # the same frames, no surprise
        a, b = mood.scales(s), mood.scales(idle)
        assert s.dopamine > idle.dopamine and s.serotonin > idle.serotonin and s.curiosity > 0
        assert a["anticipation"] >= b["anticipation"] and a["anger"] <= b["anger"]
    c = Neurochemistry()
    O.feel(c, "refused", -0.8)
    left = c.curiosity
    for _ in range(4):
        c.update()
    assert 0 < c.curiosity < left                                            # the want lingers, fading
    O.feel(c, "certified", 1.0)
    assert c.curiosity == 0.0                                                # a full reward meets it


def test_the_record_carries_the_scales():
    c = Neurochemistry()
    out = O.feel(c, "refused", -0.8)
    assert out["outcome"] == "refused" and out["surprise"] == 0.8 and set(out["scales"]) == set(mood.ORDER)
    assert out["curiosity"] > 0
    assert all(-10 <= s <= 10 for s in out["scales"].values())


class _Chat:
    def __init__(self):
        self.chem, self.state = Neurochemistry(), {}

    def _hormones(self):
        return {h: round(v, 3) for h, v in self.chem.to_dict().items()
                if h in ("dopamine", "serotonin", "cortisol", "oxytocin", "noradrenaline")}


class _Brain:
    def __init__(self):
        self.chat = _Chat()


def _task(spoken):
    return {"kind": "task", "reply": "Paris" if spoken else "I don't know.", "dont_know": not spoken,
            "task": {"speak_ok": spoken, "vm_answer": "Paris" if spoken else None}}


def test_after_turn_and_the_striatum():
    b = _Brain()
    chat = {"kind": "chat", "reply": "hi", "dont_know": False}
    before = b.chat.chem.to_dict()
    O.after_turn(b, "hello", chat)
    assert set(chat["mood"]) == {"scales"} and b.chat.chem.to_dict() == before      # no verdict, no frame
    r1, r2 = _task(True), _task(True)
    O.after_turn(b, "what is the capital of france", r1)
    O.after_turn(b, "what is the capital of france", r2)
    assert r1["mood"]["outcome"] == "certified" and r1["mood"]["delta"] == 1.0
    assert 0 < r2["mood"]["delta"] < r1["mood"]["delta"]                              # expected now: a smaller hit
    r3 = _task(False)
    O.after_turn(b, "what is the capital of france", r3)
    assert r3["mood"]["outcome"] == "refused" and r3["mood"]["surprise"] > 0           # it expected to certify
    assert b.chat.state == b.chat._hormones()
    w = O.audit(b, "what is the capital of france", "task")
    assert w["outcome"] == "wrong" and w["delta"] < 0 and b.chat.chem.pain > 0.5


def test_the_ledger_salience_and_the_gap_order(monkeypatch):
    led = Ledger()
    for _ in range(3):
        led.add("a", "refused")                                               # refused, no surprise
    for s in (0.9, 0.8, 0.7):
        led.add("b", "refused", surprise=s, mood={"joy": 0})
    led.add("c", "refused", surprise=0.1)
    led.add("c", "refused")
    led.add("c", "refused")
    assert led.salience() == {"b": pytest.approx(2.4), "c": pytest.approx(0.1)}
    gf = GapFinder(Rule(min_failures=3))
    monkeypatch.delenv("CB_MOOD_OUTCOMES", raising=False)
    assert gf.candidates(led) == ["a", "b", "c"]                              # off: by name, as before
    monkeypatch.setenv("CB_MOOD_OUTCOMES", "1")
    assert gf.candidates(led) == ["b", "c", "a"]


class _Talk:
    name = "fake"

    def emit(self, prompt, max_new_tokens=160, system=None, **kw):
        return "Nice to hear from you."

    def emit_samples(self, prompt, n, max_new_tokens=160, system=None, **kw):
        return ["Nice to hear from you."] * n


def _brain():
    from cubbyllm.brain import CubbyBrain
    return CubbyBrain(_Talk(), lambda q, k=3: [(0.0, "berlin is the capital of germany")],
                      ["berlin is the capital of germany"], route_tau=0.9)


def test_off_the_turn_is_unchanged_and_on_it_carries_the_scales(monkeypatch):
    monkeypatch.delenv("CB_MOOD_OUTCOMES", raising=False)
    a = _brain().turn("hello, how are you?")
    assert "mood" not in a
    monkeypatch.setenv("CB_MOOD_OUTCOMES", "1")
    b2 = _brain()
    b = b2.turn("hello, how are you?")
    assert b["kind"] == "chat" and set(b["mood"]) == {"scales"}
    assert {k: v for k, v in b.items() if k != "mood"} == a                   # a chat turn: no frame, same record
