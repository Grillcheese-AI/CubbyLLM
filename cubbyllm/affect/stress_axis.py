"""cubbyllm/affect/stress_axis.py -- order 0130 step 1: the two stress axes, on real time (``CB_HPA=1``; off by default).

A model after the biology, named as such; never a claim that Cubby feels. Nick's notes (2026-12-10) give the pathways
and their timings, and the order's Acceptance pins them:

- **Threat detection** (the amygdala's part) is the appraisal: the user's threat words, pain (0127's audited wrong
  answer), a program the VM caught, a turn that ran out of its wall time. It is one drive ``T`` in [0, 1] that a new
  threat raises (to the larger of the two, so a message's two frames do not count twice) and that fades with
  ``TAU_T`` once nothing renews it. The hypothalamus reads it and drives both axes.
- **SAM (seconds to minutes):** the adrenal medulla's adrenaline ``A`` (plasma half-life ``HL_A``, 2.5 minutes) and
  plasma noradrenaline ``N``, which clears faster by reuptake (``HL_N``). The medulla releases about 80% adrenaline
  and 20% noradrenaline (``G_A`` against ``G_N``). The ODE's own noradrenaline stays the brain's (the locus
  coeruleus): adrenaline does not cross into the brain, so nothing here writes it.
- **The parasympathetic brake:** once the threat has passed (``T`` under ``BRAKE_BELOW``), a vagal decay term
  ``K_BRAKE`` adds to the SAM arm's clearance.
- **HPA (minutes to hours):** CRH (``R``), then ACTH (``H``), then cortisol (``C``), each a first-order stage with its
  own time constant. Cortisol inhibits CRH and ACTH (glucocorticoid feedback: both inputs divided by
  ``1 + FB * cortisol``), so one threat rises, peaks and returns on its own, and repeated threats habituate.
- **Allostatic load** (``L``): cortisol above ``L_ABOVE`` for long builds it at ``L_RATE``; it raises cortisol's
  baseline by ``L`` and weakens the feedback by ``1 / (1 + L_WEAKEN * L)``, and fades with ``TAU_L`` (a day).
  Stated parameters, none of them fitted to a measurement.

Levels are fold changes over each hormone's own baseline (1.0 = baseline; the state holds the excess). Absolute
concentrations and the daily cycle are not modelled. Cortisol reaches the ODE through ``cortisol_01``, a saturating
curve onto its [0, 1] scale; the ODE's couplings then read it as before.

Cortisol's clearance here (``TAU_C``, about a 17-minute half-life) is faster than plasma cortisol's (60 to 90 minutes):
the timings Nick sent (peak at 15 to 30 minutes, back by 90 to 120) are the pinned behaviour, and a single first-order
stage cannot meet both with the textbook half-life.

Time is seconds: ``advance(now)`` integrates from the last call to ``now`` (the host's ``time.monotonic`` by default)
in sub-steps of at most ``STEP_S``, each exact for its linear decay (an exponential update, stable at any step). A gap
past ``SETTLED_S`` with nothing left to integrate jumps in closed form.

Wired: WIRED (``Neurochemistry.update`` reads cortisol from it and feeds it the frame's threat, surge and pain when a
chemistry carries one; ``ChatState.nudge`` attaches and advances it when ``on()``).
"""
from __future__ import annotations

import math
import os
import time

__wiring__ = "WIRED"

# the appraisal
TAU_T = 120.0            # s: a threat fades over minutes once nothing renews it
BRAKE_BELOW = 0.2        # the threat has passed: the vagal brake turns on
# SAM
HL_A, HL_N = 150.0, 60.0  # s: adrenaline's plasma half-life (2 to 3 minutes); noradrenaline's (reuptake, faster)
G_A, G_N = 0.040, 0.025   # /s: release at full threat (the medulla's 80:20, plus the sympathetic nerves' noradrenaline)
K_BRAKE = math.log(2) / 90.0   # /s: the brake's extra clearance
# HPA
TAU_R, TAU_H, TAU_C = 120.0, 600.0, 1500.0   # s: CRH, ACTH (about plasma ACTH's), cortisol
G_R, G_H, G_C = 0.020, 0.020, 0.0025          # /s: each stage's drive from the one before
FB = 2.0                 # glucocorticoid feedback on CRH and ACTH, per unit of cortisol excess
# allostatic load
L_ABOVE, L_RATE, L_WEAKEN = 1.0, 2e-6, 1.0     # excess cortisol over which it builds; its rate (/s); feedback lost
TAU_L = 86400.0          # s: it fades over a day
# integration
STEP_S = 5.0
SETTLED_S = 4 * 3600.0
EPS = 1e-6

NAMES = ("threat", "adrenaline", "noradrenaline", "crh", "acth", "cortisol", "load")


def on() -> bool:
    """``CB_HPA=1``: the chat's chemistry runs the two axes on real time."""
    return os.environ.get("CB_HPA") == "1"


def _relax(x: float, drive: float, k: float, h: float) -> float:
    """dx/dt = drive - k x over h seconds, drive held: exact for the linear part, stable at any h."""
    if k <= 0:
        return x + drive * h
    e = math.exp(-k * h)
    return x * e + (drive / k) * (1.0 - e)


class StressAxes:
    """The SAM and HPA axes (fold-change excesses over baseline) and the appraisal that drives them."""

    def __init__(self, now: float | None = None, brake: bool = True) -> None:
        self.t = time.monotonic() if now is None else float(now)
        self.brake = brake
        self.T = self.A = self.N = self.R = self.H = self.C = self.L = 0.0

    # -- input ---------------------------------------------------------------------------------------------------
    def feel(self, threat: float = 0.0, surge: float = 0.0, pain: float = 0.0) -> None:
        """A frame's appraisal: the drive rises to the strongest of them (a message's frames do not count twice)."""
        s = max(0.0, min(1.0, max(float(threat), float(surge), float(pain))))
        self.T = max(self.T, s)

    # -- time ----------------------------------------------------------------------------------------------------
    def advance(self, now: float | None = None) -> float:
        """Integrate to ``now`` (seconds; the host's monotonic clock by default); returns the seconds integrated."""
        now = time.monotonic() if now is None else float(now)
        gap = max(0.0, now - self.t)
        left = gap
        while left > 0:
            if left > SETTLED_S and self._quiet():
                self._jump(left)
                break
            h = min(STEP_S, left)
            self._step(h)
            left -= h
        self.t = max(self.t, now)
        return gap

    def _quiet(self) -> bool:
        return max(self.T, self.A, self.N, self.R, self.H, abs(self.C)) < EPS

    def _jump(self, h: float) -> None:
        """Closed form when only the allostatic load is left: it fades."""
        self.L *= math.exp(-h / TAU_L)
        self.T = self.A = self.N = self.R = self.H = self.C = 0.0

    def _step(self, h: float) -> None:
        """One sub-step: each stage relaxes exactly toward its drive, the drive taken as the step's mean of what feeds
        it (the threat's exact mean, the upstream stage's old and new values averaged), so the result hardly depends on
        how a gap is cut into calls."""
        T0, C = self.T, max(0.0, self.C)
        T1 = T0 * math.exp(-h / TAU_T)
        T = T0 * TAU_T * (1.0 - math.exp(-h / TAU_T)) / h      # the threat's mean over the step
        fb = 1.0 / (1.0 + FB * C / (1.0 + L_WEAKEN * self.L))
        vagal = K_BRAKE if (self.brake and T0 < BRAKE_BELOW) else 0.0
        self.A = _relax(self.A, G_A * T, math.log(2) / HL_A + vagal, h)
        self.N = _relax(self.N, G_N * T, math.log(2) / HL_N + vagal, h)
        R0, H0, C0 = self.R, self.H, self.C
        self.R = _relax(R0, G_R * T * fb, 1.0 / TAU_R, h)
        self.H = _relax(H0, G_H * 0.5 * (R0 + self.R) * fb, 1.0 / TAU_H, h)
        self.C = _relax(C0, G_C * 0.5 * (H0 + self.H), 1.0 / TAU_C, h)
        self.L = _relax(self.L, L_RATE * max(0.0, 0.5 * (C0 + self.C) - L_ABOVE), 1.0 / TAU_L, h)
        self.T = T1

    # -- readouts ------------------------------------------------------------------------------------------------
    def levels(self) -> dict:
        """Fold changes over baseline (cortisol over the day's baseline raised by the allostatic load)."""
        return {"threat": round(self.T, 4), "adrenaline": round(1.0 + self.A, 4), "noradrenaline": round(1.0 + self.N, 4),
                "crh": round(1.0 + self.R, 4), "acth": round(1.0 + self.H, 4),
                "cortisol": round(1.0 + self.L + self.C, 4), "load": round(self.L, 6)}

    def cortisol_01(self, rest: float, top: float = 0.80, half: float = 1.5) -> float:
        """Cortisol on the ODE's [0, 1] scale: its rest at baseline, saturating toward ``top`` (half way at
        ``half`` fold above baseline)."""
        x = max(0.0, self.L + self.C)
        return rest + (top - rest) * x / (x + half)

    def arms(self, a_half: float = 1.0, c_half: float = 1.0) -> dict:
        """Each arm's load in [0, 1): the SAM arm from adrenaline and plasma noradrenaline, the HPA arm from cortisol's
        excess (saturating, half at ``a_half`` / ``c_half`` fold above baseline)."""
        sam = max(self.A, self.N)
        hpa = max(0.0, self.L + self.C)
        return {"sam": sam / (sam + a_half), "hpa": hpa / (hpa + c_half)}


# ── on a chat's chemistry ───────────────────────────────────────────────────────────────────────────────────────────
FRAME_S = 30.0           # s: one ODE frame of an idle gap (the fast hormones step on real time too)
MAX_IDLE = 240           # frames: two hours; past that the fast hormones are at rest. Tolerance's recovery (per frame
                         # of abstinence) stops counting there: a stated cut, not a measurement
CAUGHT = 0.5             # the appraisal a program the VM caught raises (a near miss: the threat of having been wrong)
TIMEOUT = 0.4            # and a turn that ran out of its wall time
CAUGHT_REASONS = frozenset({"contradiction", "class_mismatch", "impossible", "time_mismatch", "not_what_was_asked"})


def tick(chem, now: float | None = None) -> int:
    """Before a message's frames (``on()``): attach the axes to ``chem`` at its first message; after that, integrate
    the gap since the last call, one idle ODE frame per ``FRAME_S`` of it (at most ``MAX_IDLE``), the axes advanced
    frame by frame. -> the idle frames run."""
    now = time.monotonic() if now is None else float(now)
    axis = getattr(chem, "axis", None)
    if axis is None:
        chem.axis = StressAxes(now=now)
        return 0
    n = min(int(max(0.0, now - axis.t) // FRAME_S), MAX_IDLE)
    for _ in range(n):
        axis.advance(axis.t + FRAME_S)
        chem.update()
    axis.advance(now)
    return n


def events(rec: dict) -> list[str]:
    """What in a turn's record raises the axes: ``caught`` (a program the VM or the gate refused: the task path's
    ``vm_error`` or an ungrounded / disagreeing VM answer; the ask loop's plan refused for one of ``CAUGHT_REASONS``)
    and ``timeout`` (the ask's budget ran out, or the harness bound ``wall_s``)."""
    out = []
    task = rec.get("task") if isinstance(rec.get("task"), dict) else {}
    if (task.get("program") is not None and not task.get("speak_ok")
            and (task.get("vm_error") or task.get("vm_answer") is not None)) \
            or (rec.get("plan") and not rec.get("verified") and rec.get("reason") in CAUGHT_REASONS):
        out.append("caught")
    if (rec.get("budget") or {}).get("over") or "wall_s" in (rec.get("budget_bound") or []):
        out.append("timeout")
    return out


def after_turn(chem, rec: dict) -> dict | None:
    """After a turn (``on()`` and ``chem`` carries the axes): feel what its record shows (``events``), once per event
    and record (a record seen twice, by the brain then the board, feels each event once). ``rec["stress"]`` = the
    events felt and the levels after. None when off."""
    if not on() or getattr(chem, "axis", None) is None:
        return None
    axis = chem.axis
    st = rec.setdefault("stress", {"felt": []})
    for ev in events(rec):
        if ev not in st["felt"]:
            axis.feel(threat=CAUGHT if ev == "caught" else TIMEOUT)
            st["felt"].append(ev)
    st["levels"] = axis.levels()
    return st
