"""Order 0130 step 1: the axes' dynamics against the Acceptance's pins (``pins``: one stressor at t = 0, ten 5 minutes
apart, the brake on and off, 5 s steps), and, reported, the hormones' traces on 0104's development turns, with the
stress axes off and on.

Each of the 40 conversations is a fresh chat; its user turns go through ``ChatState.nudge`` (the lexical appraisal, no
model, so no card), ``--gap`` seconds apart (the set has no timestamps), with ``CB_HPA`` unset and then ``1``. The log
holds numbers only: per arm, the ODE's cortisol and noradrenaline, the axes' fold levels and the budget's two arms,
summarised over the turns, and the off arm's sha256 over every turn's hormones (unchanged from before 0130 when it
equals ``--off-sha``).

  python validation/stress_trace_0130.py --out validation/logs/stress_trace_0130_<date>.json [--gap 30] [--off-sha X]
  python validation/stress_trace_0130.py --off-only --root <a checkout before 0130> --dev <dev_set.jsonl>   (X)

Wired: STANDALONE (a measurement).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import statistics as st
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

__wiring__ = "STANDALONE"


class Quiet:
    name = "quiet"

    def emit(self, prompt, **kw):
        return "neutral"


def conversations(dev: str | None) -> list:
    if dev is None:
        from cubbyllm.local_paths import data_dir
        dev = data_dir("chat_0079_dev/dev_set.jsonl")
    rows = [json.loads(x) for x in open(dev, encoding="utf-8")]
    return [[t["text"] if isinstance(t, dict) else str(t) for t in r["turns"]] for r in rows]


def arm(convs: list, hpa: bool, gap: float) -> dict:
    from cubbyllm.speech.chat import CubbyChat
    from cubbyllm.speech.identity import load_facts
    os.environ.pop("CB_HPA", None)
    if hpa:
        os.environ["CB_HPA"] = "1"
    facts, rows, clock = load_facts(), [], [0.0]
    real = time.monotonic
    time.monotonic = lambda: clock[0]                 # the turns' own clock: --gap seconds apart
    try:
        for turns in convs:
            chat = CubbyChat(Quiet(), facts)
            clock[0] += 3600.0
            for text in turns:
                clock[0] += gap
                chat.nudge(text)
                ax = getattr(chat.chem, "axis", None)
                rows.append({"C": chat.chem.cortisol, "NE": chat.chem.noradrenaline, "appraised": chat.signals.get("threat", 0.0),
                             **(ax.levels() if ax is not None else {}), **(budget_arms(chat.chem) if hpa else {})})
    finally:
        time.monotonic = real
        os.environ.pop("CB_HPA", None)
    sha = hashlib.sha256(json.dumps([{k: r[k] for k in ("C", "NE")} for r in rows]).encode()).hexdigest()

    def summ(k):
        v = [r[k] for r in rows if k in r]
        return {"mean": round(st.mean(v), 4), "max": round(max(v), 4), "min": round(min(v), 4)} if v else None
    keys = ["C", "NE", "adrenaline", "noradrenaline", "acth", "cortisol", "sam", "hpa"]
    out = {"turns": len(rows), "appraised_threat": sum(r["appraised"] > 0 for r in rows), "sha256_C_NE": sha,
           **{k: summ(k) for k in keys if summ(k) is not None}}
    if hpa:
        from cubbyllm.affect import stress_budget as B
        out["turns_at_lean"] = sum(r["sam"] >= B.LEAN for r in rows)
    return out


def pins(dt: float = 5.0) -> dict:
    """The Acceptance's dynamics, measured (the same pins as `tests/affect/test_stress_axis_0130.py`)."""
    from cubbyllm.affect import stress_axis as S

    def run(brake=True):
        ax, t, out = S.StressAxes(now=0.0, brake=brake), 0.0, []
        ax.feel(threat=1.0)
        while t <= 3 * 3600:
            out.append((t, ax.levels()))
            t += dt
            ax.advance(t)
        return out

    def stats(out, k):
        s = [(t, lv[k]) for t, lv in out]
        tp, vp = max(s, key=lambda x: x[1])
        back = next((t for t, v in s if t > tp and v - 1.0 <= 0.1), None)
        return {"peak_fold": round(vp, 3), "peak_min": round(tp / 60, 1),
                "back_within_10pct_min": None if back is None else round(back / 60, 1), "at": dict(s)}
    on, off = run(), run(brake=False)
    res = {}
    for k in ("adrenaline", "noradrenaline", "acth", "cortisol"):
        m = stats(on, k)
        at = m.pop("at")
        res[k] = m
        if k == "acth":
            m["fold_at_60s"] = round(at[60.0], 3)
        if k == "cortisol":
            m.update({f"fold_at_{x}min": round(at[x * 60.0], 3) for x in (60, 90, 120)})
        if k in ("adrenaline", "noradrenaline"):
            m["no_brake_back_within_10pct_min"] = stats(off, k)["back_within_10pct_min"]
    ax, t, peaks = S.StressAxes(now=0.0), 0.0, []
    for _ in range(10):
        ax.feel(threat=1.0)
        m = 0.0
        for _ in range(int(300 / dt)):
            t += dt
            ax.advance(t)
            m = max(m, ax.levels()["acth"])
        peaks.append(round(m, 3))
    res["ten_stressors_5min_apart"] = {"acth_peaks_fold": peaks, "tenth_over_first": round(peaks[-1] / peaks[0], 3)}
    return res


def budget_arms(chem) -> dict:
    from cubbyllm.affect import stress_budget as B
    return B.arms(chem)


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--off-only", action="store_true", help="print the off arm's sha256 (for a checkout before 0130)")
    ap.add_argument("--root", default=None, help="import cubbyllm from this checkout")
    ap.add_argument("--dev", default=None, help="the development set (default: the data root's)")
    ap.add_argument("--gap", type=float, default=30.0)
    ap.add_argument("--off-sha", default=None, help="the off arm's sha256 before 0130 (from the same script at HEAD)")
    a = ap.parse_args(argv)
    if a.root:
        sys.path.insert(0, a.root)
    convs = conversations(a.dev)
    if a.off_only:
        print(arm(convs, False, a.gap)["sha256_C_NE"])
        return {}
    res = {"order": "0130", "step": 1, "what": "hormones on 0104's development turns", "date": time.strftime("%Y-%m-%d"),
           "pins": pins(), "conversations": len(convs), "gap_s": a.gap, "off": arm(convs, False, a.gap),
           "on": arm(convs, True, a.gap)}
    if a.off_sha:
        res["off_unchanged"] = res["off"]["sha256_C_NE"] == a.off_sha
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    main()
