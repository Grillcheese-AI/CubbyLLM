"""Order 0130 step 1: the SAM and HPA axes on real time. The dynamics pins are the order's Acceptance, one acute
stressor at t = 0 (or ten, 5 minutes apart), read on simulated seconds."""
import math

import pytest

from cubbyllm.affect import stress_axis as S

DT = 5.0


def run(brake=True, until=3 * 3600, threat=1.0):
    ax = S.StressAxes(now=0.0, brake=brake)
    ax.feel(threat=threat)
    t, out = 0.0, []
    while t <= until:
        out.append((t, ax.levels()))
        t += DT
        ax.advance(t)
    return out


def series(out, k):
    return [(t, lv[k]) for t, lv in out]


def peak(s):
    return max(s, key=lambda x: x[1])


def back_within(s, frac=0.1):
    """The first time after the peak at which the level is within `frac` of its baseline (1.0)."""
    tp = peak(s)[0]
    return next(t for t, v in s if t > tp and v - 1.0 <= frac)


def at(s, t):
    return dict(s)[float(t)]


@pytest.fixture(scope="module")
def one():
    return run()


def test_the_fast_arm_peaks_within_six_minutes_and_adrenaline_is_back_by_fifteen(one):
    for k in ("adrenaline", "noradrenaline"):
        t, v = peak(series(one, k))
        assert v > 1.2 and t <= 6 * 60, k
    assert back_within(series(one, "adrenaline")) <= 15 * 60


def test_acth_rises_within_the_first_minute_and_peaks_before_cortisol(one):
    acth, cort = series(one, "acth"), series(one, "cortisol")
    tp, vp = peak(acth)
    assert at(acth, 60) - 1.0 >= 0.1 * (vp - 1.0)
    assert tp < peak(cort)[0]


def test_cortisol_peaks_at_15_to_30_minutes_2_to_4_fold_falls_by_90_and_is_back_by_120(one):
    cort = series(one, "cortisol")
    tp, vp = peak(cort)
    assert 15 * 60 <= tp <= 30 * 60
    assert 2.0 <= vp <= 4.0
    assert at(cort, 90 * 60) < vp and at(cort, 90 * 60 + DT) < at(cort, 90 * 60)
    assert at(cort, 120 * 60) - 1.0 <= 0.1


def test_ten_stressors_five_minutes_apart_blunt_the_tenth_acth_peak():
    ax, t, peaks = S.StressAxes(now=0.0), 0.0, []
    for _ in range(10):
        ax.feel(threat=1.0)
        m = 0.0
        for _ in range(60):
            t += DT
            ax.advance(t)
            m = max(m, ax.levels()["acth"])
        peaks.append(m)
    assert peaks[-1] <= 0.8 * peaks[0]


def test_the_parasympathetic_brake_brings_the_fast_arm_back_sooner(one):
    off = run(brake=False)
    for k in ("adrenaline", "noradrenaline"):
        assert back_within(series(one, k)) < back_within(series(off, k)), k


def test_no_threat_no_change_and_a_frame_twice_is_felt_once():
    ax = S.StressAxes(now=0.0)
    ax.advance(3600.0)
    assert all(v == 1.0 for k, v in ax.levels().items() if k not in ("threat", "load"))
    a, b = S.StressAxes(now=0.0), S.StressAxes(now=0.0)
    a.feel(threat=0.6)
    b.feel(threat=0.6)
    b.feel(threat=0.6)
    b.feel(surge=0.3, pain=0.2)
    a.advance(1800.0)
    b.advance(1800.0)
    assert a.levels() == b.levels()


def test_one_long_gap_equals_many_short_calls():
    a, b = S.StressAxes(now=0.0), S.StressAxes(now=0.0)
    a.feel(threat=1.0)
    b.feel(threat=1.0)
    a.advance(7200.0)
    for i in range(1, 7201):
        b.advance(float(i))
    for k, v in a.levels().items():
        assert v == pytest.approx(b.levels()[k], rel=3e-2 if k == "load" else 2e-3, abs=1e-5), k   # the load's threshold


def test_a_day_away_settles_in_closed_form_and_the_load_fades():
    ax = S.StressAxes(now=0.0)
    t = 0.0
    for _ in range(48):                                  # four hours of a threat every five minutes
        ax.feel(threat=1.0)
        t += 300.0
        ax.advance(t)
    load = ax.L
    assert load > 0                                      # the allostatic load built
    assert ax.levels()["cortisol"] > 1.0
    ax.advance(t + 86400.0)
    lv = ax.levels()
    assert lv["adrenaline"] == lv["acth"] == 1.0
    assert ax.L == pytest.approx(load * math.exp(-86400.0 / S.TAU_L), rel=0.1)   # it fades over the day


def test_cortisol_reaches_the_ode_through_a_saturating_curve():
    ax = S.StressAxes(now=0.0)
    assert ax.cortisol_01(0.15) == 0.15
    ax.C = 2.0
    hi = ax.cortisol_01(0.15)
    ax.C = 50.0
    assert 0.15 < hi < ax.cortisol_01(0.15) < 0.80


def test_events_read_a_caught_program_and_a_timeout():
    assert S.events({"kind": "task", "task": {"program": "p", "vm_answer": "x", "speak_ok": False}}) == ["caught"]
    assert S.events({"kind": "task", "task": {"program": "p", "vm_error": "e", "speak_ok": False}}) == ["caught"]
    assert S.events({"kind": "task", "task": {"program": "p", "vm_answer": "x", "speak_ok": True}}) == []
    assert S.events({"kind": "task", "task": {"program": None, "speak_ok": False}}) == []   # no plan: not a catch
    assert S.events({"plan": "p", "verified": False, "reason": "contradiction"}) == ["caught"]
    assert S.events({"plan": "p", "verified": False, "reason": "no_fact"}) == []
    assert S.events({"budget": {"over": True}}) == ["timeout"]
    assert S.events({"budget_bound": ["wall_s"]}) == ["timeout"]
