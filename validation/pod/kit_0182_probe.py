"""kit_0182_probe -- order 0182's rulings A and B in the rate phase (Cowork, 2026-12-31 00:47).

After the resume check passes, ``timed`` runs ``validation/time_probe_0182.py`` on the resume run's final checkpoint
(60 steps, the approved shape): the small set and the full set, once each, appended to that run's metrics, so the
box's page shows the generations. From their seconds and the bench's tokens a second at the resume's micro it plans a
long run's probes (``gen_probe_0182.plan``): the small set's interval, the full set's ``k`` (every k-th checkpoint at
the plan's ``CB_CKPT_MIN``) and the share of the wall time they take together, at most 3%. ``rate.json`` gets the
rate both ways: without the probes (the bench's) and with them (that rate less the share). A ``gen_every`` record
with ``full_every`` goes to the same metrics, so the page says which ``k``. A failure is recorded and the rate phase
goes on: the probes' seconds are a finding, not a guard.

Wired: WIRED (``kit_0144_train.rate``).
"""
from __future__ import annotations

import glob
import json
import os
import sys

import pod_phases as P

VALIDATION = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # gen_probe_0182 lives beside the trainer
if VALIDATION not in sys.path:
    sys.path.insert(0, VALIDATION)
import gen_probe_0182 as G  # noqa: E402

__wiring__ = "WIRED"


def plan_of(ctx, bench: dict, secs: dict) -> dict:
    """The long run's probe plan and the rate both ways, from the bench at the resume's micro and the two sets'
    seconds."""
    base = ctx.plan.get("base") or {}
    tps = int(ctx.plan["fixed"]["CB_TOKENS_PER_STEP"])
    tok_s = float(bench["tok_s"])
    step_s = tps / tok_s
    pl = G.plan(secs["small_s"], secs["full_s"], step_s, float(base.get("CB_CKPT_MIN", 30)),
                every=int(base.get("CB_GEN", 500)) or 500)
    return {"step_s": round(step_s, 3), "plan": pl, "tok_s_without": round(tok_s),
            "tok_s_with": round(tok_s * (1 - pl["share_pct"] / 100)) if pl["fits"] else None}


def timed(ctx, first: str, shape: dict, r: dict) -> dict:
    import kit_0144_train as KT
    base = ctx.plan.get("base") or {}
    if not base.get("CB_GEN_SET") or not ctx.manifest["named"].get("tokenizer"):
        return {"skipped": "no CB_GEN_SET in the plan's base, or no tokenizer in the manifest"}
    name = f"resume_{first}"
    run = ctx.run_dir(name)
    ckpt = os.path.join(run, f"k0144_{name}_final.pt")
    metrics = sorted(glob.glob(os.path.join(run, "*_metrics.jsonl")))
    if not os.path.exists(ckpt) or not metrics:
        return {"failed": f"the resume run left no final checkpoint or metrics in {os.path.basename(run)}"}
    out = os.path.join(ctx.runs, "probe_time.json")
    env = KT.env_for(ctx, "probe_time", shape)
    steps = str(ctx.plan["rate"]["resume"]["steps"])
    P.run(ctx, [sys.executable, "-u", "validation/time_probe_0182.py", "--ckpt", ckpt, "--step", steps,
                "--metrics", metrics[-1], "--out", out, "--set", base["CB_GEN_SET"]], env, "probe_time.log", check=False)
    if not os.path.exists(out):
        return {"failed": "time_probe_0182 wrote nothing (logs/probe_time.log)"}
    rec = json.load(open(out, encoding="utf-8"))
    rec |= plan_of(ctx, r[first], rec)
    pl = rec["plan"]
    if not pl["fits"]:
        return rec                                   # said in rate.json; the page keeps the trainer's own line
    with open(metrics[-1], "a", encoding="utf-8") as f:
        f.write(json.dumps({"event": "gen_every", "step": int(steps), "every": pl["every"],
                            "share_pct": pl["share_pct"], "widened": pl["widened"], "full_every": pl["full_every"],
                            "planned": True}) + "\n")
    return rec
