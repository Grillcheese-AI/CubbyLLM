"""The kit's ``flex`` phase, between ``rate`` and ``pair``: flex attention against the reference, on the box's card
(order 0144; Cowork 2026-12-31 06:26, 0161's ruling 11, after the g6e's rate showed the approved shape fits the L40S only
with flex on; Nick: "with flex attention is the way I think"). It runs ``flex_check_0144.py`` once at the rate's first
shape (the approved one) with the plan's base and fixed keys, and records what it wrote in the state (``flex``) and in
``runs/flex.json``.

It is a check, not a gate: it never stops the session. A session whose rate has no flex shape that benched records
why it is skipped; a check that fails or finds no S that fits is recorded as that, and ``pair`` goes on (the pair runs
with ``CB_NO_FLEX=1``, as every plan's base holds it). Done once a session, like any phase.

``trunk_step``, after ``pair`` (Cowork 2026-12-31 07:14: "the gradients through it ... and the trunk's own step", for
the line after ``pair``; a new phase because ``flex`` is done in a session that has run it): the gradient check
(``flex_check_0144.py --grad``, ``runs/flex_grad.json``), then, if the clock leaves room, a short real run at the
approved shape with flex on, at the plan's tokens a step and rate's micro for the flex shape (so its accumulation),
long enough to time the steps, two validations and the slot checkpoints. Its seconds go in the state
(``trunk_step``) so the trunk's estimate counts them instead of guessing. With too little left on the clock, the
gradient check alone; it never stops the session. Its record also holds item 4 (Cowork 2026-12-31 10:10): the copy
probe and the mix at each of the run's evaluations (``evals``), and how many attending layers' windows reach the probe's
repeat at the run's S (``reach``: 7 local at 512 and 3 anchors at 2,048 at the approved shape, the repeat 1,023 back),
with the run's metrics on the remote.
"""
from __future__ import annotations

import glob
import json
import os
import sys
import time

import pod_phases as P
from kit_0144_train import _metrics, env_for
from pod_remote import write_state

SCRIPT = "validation/pod/flex_check_0144.py"
STEP = {"steps": 40, "eval": 20, "ckpt_min": 3, "log": 5}     # about 6 min of steps on the L40S at 14,608 tok/s
STEP_H = 0.35                                                 # the step's hours with its build, kept clear of the reserve


def flex(ctx) -> None:
    rate = ctx.state.get("rate") or {}
    flexed = [n for n, r in rate.items() if isinstance(r, dict) and "micro" in r and n.endswith("_flex")]
    shapes = (ctx.plan.get("rate") or {}).get("shapes") or {}
    if not flexed or not shapes:
        ctx.state["flex"] = {"skipped": "this session's rate has no flex shape that benched"}
        P.say(ctx, "flex: skipped (no flex shape benched in rate)")
        write_state(ctx.remote, ctx.work, ctx.state)
        return
    first = next(iter(shapes))
    out = os.path.join(ctx.runs, "flex.json")
    env = env_for(ctx, "flex_check", shapes[first])
    env.pop("CB_NO_FLEX", None)                          # the script sets it per pass
    code = P.run(ctx, [sys.executable, "-u", SCRIPT, "--out", out], env, "flex_check.log", check=False)
    rec = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
    rec.update(shape=first, flex_shape=flexed[0], exit=code, card=rec.get("card") or rate.get("card"))
    if code not in (0, 3):
        rec["failed"] = f"flex_check_0144.py exited {code}: logs/flex_check.log says why"
    json.dump(rec, open(out, "w", encoding="utf-8"), indent=1)
    ctx.remote.put(out, "runs/flex.json")
    ctx.state["flex"] = {k: rec.get(k) for k in ("shape", "S", "did_not_fit", "flex_calls", "reference_flex_calls",
                                                 "attn_max_abs", "attn_rel", "attn_worst_layer", "loss_flex",
                                                 "loss_reference", "loss_diff", "finite", "exit", "failed") if k in rec}
    P.say(ctx, f"flex: {json.dumps(ctx.state['flex'])[:400]}")
    write_state(ctx.remote, ctx.work, ctx.state)


def _flex_shape(ctx):
    rate = ctx.state.get("rate") or {}
    shapes = (ctx.plan.get("rate") or {}).get("shapes") or {}
    flexed = [n for n, r in rate.items() if isinstance(r, dict) and "micro" in r and n.endswith("_flex") and n in shapes]
    return (flexed[0], shapes[flexed[0]], int(rate[flexed[0]]["micro"])) if flexed else (None, None, None)


def timings(rows: list[dict]) -> dict:
    """The short run's records as seconds: tok/s per logged window (the first holds the compile), validations, saves."""
    steps = [r for r in rows if "loss" in r and "step" in r]
    tok = [float(r["tok_s"]) for r in steps[1:] if r.get("tok_s")]
    return {"steps": steps[-1]["step"] if steps else 0, "tok_s": [round(float(r.get("tok_s", 0))) for r in steps],
            "tok_s_after_first": round(sorted(tok)[len(tok) // 2]) if tok else None,
            "mfu": [round(r["mfu"], 4) for r in steps if isinstance(r.get("mfu"), (int, float))],
            "val_s": [r["val_s"] for r in rows if isinstance(r.get("val"), dict) and "val_s" in r],
            "ckpt_save_s": [r["save_s"] for r in rows if r.get("event") == "ckpt"],
            "loss": [round(r["loss"], 4) for r in steps]}


def reach(env: dict) -> dict:
    """The copy probe's repeat (``S // 2 - 1`` back) against the attending layers' windows: the layers ``i %
    CB_ATTN_EVERY == 0``; an anchor (every ``CB_ANCHOR_EVERY``-th of them, ``gqa_attn.is_anchor``) sees
    ``CB_ANCHOR_WINDOW`` back, the others ``CB_WINDOW``; a key ``d`` back is seen when ``d < window``. The trainer's
    defaults where the env has none."""
    S, L, every = int(env.get("CB_S") or 1024), int(env.get("CB_L") or 32), int(env.get("CB_ATTN_EVERY") or 3)
    win, a_every, a_win = (int(env.get("CB_WINDOW") or 512), int(env.get("CB_ANCHOR_EVERY") or 0),
                           int(env.get("CB_ANCHOR_WINDOW") or 2048))
    d = S // 2 - 1
    wins = [a_win if a_every > 0 and (r + 1) % a_every == 0 else win for r in range(len(range(0, L, every)))]
    anchors = sum(1 for r in range(len(wins)) if a_every > 0 and (r + 1) % a_every == 0)
    return {"S": S, "distance": d, "attending": len(wins), "anchors": anchors, "local": len(wins) - anchors,
            "window": win, "anchor_window": a_win, "reach": sum(1 for w in wins if d < w)}


def trunk_step(ctx) -> None:
    name, shape, micro = _flex_shape(ctx)
    if name is None:
        ctx.state["trunk_step"] = {"skipped": "this session's rate has no flex shape that benched"}
        P.say(ctx, "trunk_step: skipped (no flex shape benched in rate)")
        write_state(ctx.remote, ctx.work, ctx.state)
        return
    rec: dict = {"shape": name}
    out = os.path.join(ctx.runs, "flex_grad.json")
    env = env_for(ctx, "flex_grad", shape)
    env.pop("CB_NO_FLEX", None)
    code = P.run(ctx, [sys.executable, "-u", SCRIPT, "--grad", "--out", out], env, "flex_grad.log", check=False)
    g = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
    g["exit"] = code
    json.dump(g, open(out, "w", encoding="utf-8"), indent=1)
    ctx.remote.put(out, "runs/flex_grad.json")
    rec["grad"] = {k: g.get(k) for k in ("S", "did_not_fit", "flex_calls", "reference_flex_calls", "grad_worst_layer",
                                         "grad_worst_rel", "grad_worst_max_abs", "grad_max_abs", "gnorm_flex",
                                         "gnorm_reference", "gnorm_rel_diff", "loss_diff", "finite", "exit") if k in g}
    left = ctx.clock.left_h()
    if left < STEP_H:
        rec["step"] = {"skipped": f"{left:.2f} h left on the clock, under the {STEP_H} h the step needs: the gradient check alone"}
    else:
        run = "trunk_step"
        env = env_for(ctx, run, shape, {"CB_STEPS": str(STEP["steps"]), "CB_EVAL": str(STEP["eval"]), "CB_MICRO": str(micro),
                                        "CB_CKPT_MIN": str(STEP["ckpt_min"]), "CB_LOG": str(STEP["log"]),
                                        "CB_STABLE_END": "0", "CB_GEN": "0", "CB_NO_FLEX": "0"})
        t0 = time.time()
        code = P.run(ctx, [sys.executable, "-u", "validation/train_base.py"], env, f"train_{run}.log", check=False)
        t = timings(_metrics(ctx.run_dir(run)))
        tps = int(env.get("CB_TOKENS_PER_STEP") or 0)
        rec["step"] = dict(t, exit=code, wall_s=round(time.time() - t0, 1), micro=micro,
                           accumulation=tps // (micro * int(env.get("CB_S") or 1)) if tps else None)
        rows = _metrics(ctx.run_dir(run))
        rec["step"]["evals"] = [{"step": r["step"], "copy": r["val"].get("_copy"), "mix": r["val"].get("_mix")}
                                for r in rows if isinstance(r.get("val"), dict)]
        rec["reach"] = reach(env)
        for f in glob.glob(os.path.join(ctx.run_dir(run), "*_metrics.jsonl")):
            ctx.remote.put(f, f"runs/{run}/{os.path.basename(f)}")
    ctx.state["trunk_step"] = rec
    P.say(ctx, f"trunk_step: {json.dumps(rec)[:500]}")
    write_state(ctx.remote, ctx.work, ctx.state)


__wiring__ = "WIRED"
