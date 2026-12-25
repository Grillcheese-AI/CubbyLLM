"""kit_0146_facts -- the rented session's 0146 arm B phase (``facts``), after ``qfhrr``: the plan's ``qfhrr_0146_b``.

Cowork, 2026-12-25 07:35 (in 0146, ``1386b0db``): arm B and arm B-D, at arm U's λ, seeds 0 and 1, at the qfhrr
block's shape and steps. The kit runs the block at the end of the first session when the ceiling leaves its minutes
after the reserve, and otherwise in a later session. Either way it runs only on Nick's go for that session.
- **Its go** is the block's ``go``, written in the plan before the launch (Nick's, with the date). With none, the block
  is skipped and the state says so.
- **Its time:** the block starts only when the clock leaves its ``minutes`` after the reserve. Before each run, a run
  that doesn't fit is dropped with every run after it, and the state lists them.
- **The steps and λ** are the qfhrr phase's when the state has them (the first session). A later session's plan names
  them: ``steps_fixed`` and a λ in place of ``<lambda_u>``. Otherwise the steps come from the trainer's bench, as the
  qfhrr phase's do, and a ``<lambda_u>`` with no arm U's λ in the state skips the block.
- **The targets** are item 3's folder rebuilt for arm B (``prop`` and ``subj`` beside the files the qfhrr block reads,
  which are byte-identical). A folder without them skips the block.
- **The reads,** after each run, on its final checkpoint: ``read_0146_slots.py`` (dev's thresholds, then held-out's
  line, a slot kind at a time) and ``read_0146_bpc.py``. Each read's seconds are kept, and the outputs go to the remote.

Wired: WIRED (``kit_0144.py``).
"""
from __future__ import annotations

import json
import os
import sys
import time

import pod_phases as P
from pod_remote import write_state

__wiring__ = "WIRED"


def skip(ctx, why: str) -> bool:
    P.say(ctx, f"facts: {why}; 0146's arm B block is skipped")
    ctx.state["facts"] = {**(ctx.state.get("facts") or {}), "skipped": why}
    write_state(ctx.remote, ctx.work, ctx.state)
    return True


def why_not(ctx, spec: dict | None) -> str | None:
    """Why the block can't start on this box, or None."""
    if not spec:
        return "the plan has no qfhrr_0146_b block"
    if not spec.get("go"):
        return "the block has no go for this session (Nick's, in the plan)"
    folder = ctx.path("qfhrr_targets") if "qfhrr_targets" in ctx.manifest["named"] else None
    if not folder or not os.path.exists(os.path.join(folder, "entities.qfhrr.prop.u8")):
        return "the inputs' item 3 folder isn't rebuilt for arm B (no entities.qfhrr.prop.u8)"
    return None


def setup(ctx, spec: dict) -> dict | None:
    """The block's settings and λ (``KQ.run_env``'s ``q``), or None when λ is asked and none is known."""
    import kit_0146_qfhrr as KQ
    f = ctx.state.setdefault("facts", {})
    if "settings" not in f:
        f["settings"] = (ctx.state.get("qfhrr") or {}).get("settings") or KQ.settings(ctx, spec)
    asks = any(v == "<lambda_u>" for r in spec["runs"] for v in (r.get("env") or {}).values())
    lam = (ctx.state.get("qfhrr") or {}).get("lambda_u")
    if asks and not lam:
        return None
    if lam:
        f["lambda_u"] = lam
    return f


def reads(ctx, spec: dict, name: str, ckpt: str, env: dict) -> dict:
    """The run's two reads into its folder, each kept once made; their seconds; the outputs to the remote."""
    folder, corpus = ctx.run_dir(name), ctx.path("corpus")
    tail = json.load(open(os.path.join(corpus, "_holdout.json"), encoding="utf-8"))["entities"]
    rd = spec.get("read_args") or {}
    jobs = {"slots.json": ["validation/read_0146_slots.py", "--targets", ctx.path("qfhrr_targets"),
                           "--shard", os.path.join(corpus, "entities.u32"), "--tail", str(tail),
                           "--max", str(rd.get("max", 20000)), "--seq", str(rd.get("seq", 2048))],
            "bpc.json": ["validation/read_0146_bpc.py", "--corpus", corpus, "--seq", str(rd.get("seq", 2048))] + (
                ["--tokenizer", ctx.path("tokenizer")] if ctx.manifest["named"].get("tokenizer") else [])}
    took = {}
    for out, cmd in jobs.items():
        path = os.path.join(folder, out)
        if not os.path.exists(path):
            t = time.time()
            P.run(ctx, [sys.executable, "-u", cmd[0], "--ckpt", ckpt, "--out", path, *cmd[1:]], env,
                  f"{name}_{out[:-5]}.log", check=False)
            took[out] = round(time.time() - t, 1)
        if os.path.exists(path):
            ctx.remote.put(path, f"runs/{name}/{out}")
    return took


def facts(ctx) -> bool:
    import kit_0144_train as KT
    import kit_0146_qfhrr as KQ
    spec = ctx.plan.get("qfhrr_0146_b")
    why = why_not(ctx, spec)
    if why:
        return skip(ctx, why)
    f = ctx.state.get("facts") or {}
    if "start" not in f and ctx.clock.left_h() * 60 < float(spec["minutes"]):
        return skip(ctx, f"the ceiling leaves {ctx.clock.left_h() * 60:.0f} min after the reserve, the block needs "
                         f"{spec['minutes']}: a later session")
    q = setup(ctx, spec)
    if q is None:
        return skip(ctx, "its runs ask for arm U's λ and this session has none: a later session's plan names it")
    q.setdefault("start", time.time())
    done, dropped, secs = q.setdefault("done", []), q.setdefault("dropped", []), q.setdefault("read_s", {})
    per = float(spec["minutes_each"])
    write_state(ctx.remote, ctx.work, ctx.state)
    for i, run in enumerate(spec["runs"]):
        name = run["name"]
        if name in done or name in dropped:
            continue
        if ctx.clock.left_h() * 60 < per and not os.path.exists(KQ.final(ctx, name)):
            dropped += [r["name"] for r in spec["runs"][i:] if r["name"] not in done]
            P.say(ctx, f"facts: {ctx.clock.left_h() * 60:.0f} min left after the reserve; dropped {dropped}")
            break
        ctx.state["arm"] = name
        write_state(ctx.remote, ctx.work, ctx.state)
        env = KQ.run_env(ctx, spec, run, q)
        if not KT.train_one(ctx, name, env):
            return False
        secs[name] = reads(ctx, spec, name, KQ.final(ctx, name), env)
        done.append(name)
        ctx.clock.tick()
        write_state(ctx.remote, ctx.work, ctx.state)
    return True


def smoke_block() -> dict:
    """The block at the smoke's tiny shape, with the smoke's go: arm B and arm B-D, one seed, at arm U's λ."""
    return {"go": "smoke", "minutes": 1, "minutes_each": 0.1, "steps_fixed": 6, "shape": {},
            "fixed": {"CB_S": "16", "CB_TOKENS_PER_STEP": "64", "CB_COMPILE": "0",
                      "CB_QFHRR_TARGETS": "<the box's copy of item 3's folder>"},
            "read_args": {"max": 40, "seq": 16},
            "runs": [{"name": f"q_{a.lower()}_s0", "seed": 0, "env": {"CB_QFHRR_HEAD": a, "CB_QFHRR_LAMBDA": "<lambda_u>"}}
                     for a in ("B", "BD")]}


__all__ = ["facts", "reads", "setup", "skip", "smoke_block", "why_not"]
