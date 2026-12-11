"""cubbyllm/affect/outcomes.py -- Cubby feels its own outcomes (order 0127, ``CB_MOOD_OUTCOMES=1``; off by default).

Until now the hormones moved only with the user's words (`ChatState.nudge`). With the flag on, after each turn's verdict
the host sends the chemistry one OUTCOME FRAME, built from the striatum's prediction error for that turn (delta = the
reward minus what it expected, `reasoning/striatum.py`'s reward rule: certified +1, refused 0, wrong -5). No new
hormone:
- **certified:** ``reward`` = max(0, delta). A surprise success is the bigger hit, tolerance builds as the ODE builds
  it, and the reward meets the curiosity a surprise left.
- **refused:** never pain and never threat (the striatum's rule: a "don't know" costs nothing). A negative delta (it
  expected to certify) enters as ``curiosity`` = |delta|: Nick, 2026-12-11, "a surprise should not be anger but
  excitement", "surprise should push the model dopamine and make it want to fulfill the curiosity". Curiosity is the
  ODE's one new input (`NeuroUpdate.update`): it lingers, drives dopamine with serotonin and a little noradrenaline
  (Lövheim's interest/excitement corner), and a reward meets it. The order's first frame, ``novelty``, read as anger
  (novelty lifts noradrenaline as much as dopamine). Otherwise the frame is empty and time passes.
- **wrong** (an audited answer): ``pain`` 1.0, the full blow; the ODE makes it linger.
The want is also met in behaviour: `GapFinder` probes first the signatures whose refusals surprised most, and the
striatum's lowered expectation makes the answer, once learned, the bigger hit.
Every outcome runs the same number of frames (`FRAMES`, as a message's appraisal does), so outcomes from the same state
compare like for like.

The turn's expectation is the host's own `Striatum` (`striatum_of`), keyed by the proposer that answered and the
question's shape; it is separate from the ask loop's striatum, which orders proposers within a try (order 0083), so no
try is rewarded twice. A turn with no verdict (a chat turn, help) gets no frame; its record still carries the scales.

What Cubby says does not change: the mood moves the chemistry, the record and the probing order (`GapFinder`), never
what is certified or refused.

Wired: WIRED (``CubbyBrain._turn`` calls ``after_turn`` when ``on()``).
"""
from __future__ import annotations

import os

__wiring__ = "WIRED"

FRAMES = 2                      # as `Neurochemistry.step_message` runs a message
OUTCOMES = ("certified", "refused", "wrong")
SPOKEN_KINDS = ("task", "math")  # the turns the VM certifies or refuses


def on() -> bool:
    return os.environ.get("CB_MOOD_OUTCOMES") == "1"


def frame(outcome: str, delta: float) -> dict:
    """The update inputs for one outcome and its prediction error."""
    if outcome == "certified":
        return {"reward": max(0.0, float(delta))}
    if outcome == "refused":
        return {"curiosity": min(1.0, -float(delta))} if delta < 0 else {}
    if outcome == "wrong":
        return {"pain": 1.0}
    raise ValueError(f"outcome {outcome!r}: one of {OUTCOMES}")


def surprise(outcome: str, delta: float) -> float:
    """The surprise a refusal caused: |delta| when it expected to certify (delta < 0); else 0."""
    return round(-float(delta), 4) if outcome == "refused" and delta < 0 else 0.0


def feel(chem, outcome: str, delta: float, frames: int = FRAMES) -> dict:
    """Run the outcome frame on `chem`; -> what the record carries: the outcome, delta, the surprise and the eight
    Plutchik scales after the frame (`mood.scales`, -10 to +10)."""
    from . import mood
    f = frame(outcome, delta)
    for _ in range(frames):
        chem.update(**f)
    return {"outcome": outcome, "delta": round(float(delta), 4), "surprise": surprise(outcome, delta),
            "curiosity": round(float(chem.curiosity), 4), "scales": mood.scales(chem)}


def verdict(rec: dict) -> str | None:
    """A turn's verdict from its record: certified when the VM's answer was spoken, refused when a factual turn was
    not; None for a turn with no verdict. "wrong" never comes from a turn: only an audit says it (`audit`)."""
    if rec.get("kind") not in SPOKEN_KINDS:
        return None
    task = rec.get("task") or {}
    spoken = bool(task.get("speak_ok")) and not rec.get("dont_know") and rec.get("reply") == task.get("vm_answer")
    return "certified" if spoken else "refused"


def proposer(rec: dict) -> str:
    return str((rec.get("task") or {}).get("proposer") or rec.get("kind") or "host")


def striatum_of(brain):
    from ..reasoning.striatum import Striatum
    st = brain.__dict__.get("outcome_striatum")
    if st is None:
        st = brain.__dict__["outcome_striatum"] = Striatum()
    return st


def _settle(chat) -> None:
    chat.state = chat._hormones()                # the serving state follows the outcome (`ChatState._modulation`)


def after_turn(brain, question: str, rec: dict) -> None:
    """The turn's outcome frame, on: ``rec["mood"]`` = `feel`'s record, or the scales alone for a turn with no
    verdict."""
    from . import mood
    v = verdict(rec)
    chem = brain.chat.chem
    if v is None:
        rec["mood"] = {"scales": mood.scales(chem)}
        return
    delta = striatum_of(brain).reward(question, proposer(rec), v, source="gate")
    rec["mood"] = feel(chem, v, delta)
    _settle(brain.chat)


def audit(brain, question: str, who: str = "host") -> dict:
    """An answer spoken earlier was audited wrong (against gold, or the user's explicit correction): the striatum's -5
    and the pain frame. -> the mood record."""
    delta = striatum_of(brain).reward(question, who, "wrong", source="audit")
    out = feel(brain.chat.chem, "wrong", delta)
    _settle(brain.chat)
    return out


__all__ = ["FRAMES", "OUTCOMES", "after_turn", "audit", "feel", "frame", "on", "surprise", "verdict"]
