"""The kit's ``trunk`` phase, after ``trunk_step``: the 1B trunk's first leg on the held g6e (order 0144; Nick,
2026-12-31: "continue running on the box until I ocme back", "Start the 1B trunk"; Cowork 07:30, 0161's ruling 12).

What it runs is ``trunk_0144.json`` (this commit's): the rate's flex shape, ``CB_STEPS`` sized to the full run (so the
leg's last checkpoint is a mid-run slot a later session resumes), the plan's fixed keys, and the corpus of the leg
(``mix_0144.json``'s ``leg_1``: ``CB_MIX=pinned`` with a sources file whose weights are its shares; the corpus folder
holds only those shards, since ``pinned`` gives an unlisted shard weight 1).

Before it trains, three checks, each recorded and none a stop of the session (a trunk that does not start leaves the
box to the next phases, as Nick's answer allows):
- flex's gradients held at Cowork's bar (``trunk_step``'s record: every layer's largest difference at or under 5% of
  that layer's largest reference gradient, the two norms within 1%, flex called in the flex pass and never in the
  reference's);
- the leg's corpus fetched whole (each file's sha256, from ``inputs/<corpus>/trunk_inputs.json``);
- the clock leaves an hour.

It trains through ``train_one`` (the slot watcher: every slot to S3 as it lands, ``last_step_uploaded`` for a new
box's fetch) with the clock's hours as its wall. A trainer that stops early is run again from its newest slot while
the clock allows and each run moved the step on (``RETRIES``); a non-finite loss is not retried (the trainer saves
nothing then, and the same slot would fail again). The phase ends at the wall: ``False`` (not finished), so the kit
says so and the clock ends the session.

The copy gate (Cowork 2026-12-31 11:46, ``copy_gate`` in ``trunk_0144.json``, ``validation/copy_gate.py``): the trainer
reads the copy probe at each evaluation and stops at the one that fails the gate, saving its slot there (no copy under
11.5 by step 1,000; the mix not finite; the copy rising across three evaluations at 250-step marks while the mix
falls). A trunk the gate stopped is not run again: its gate file and metrics go to the remote, the state says why
(``trunk.gate``, ``trunk.stopped``), and the phase ends unfinished, so a held box waits for a line. A passed gate is
recorded in ``trunk.gate`` and not read again.
"""
from __future__ import annotations

import glob
import json
import os
import time

import pod_phases as P
from kit_0144_train import env_for, train_one
from pod_remote import fetch, write_state

__wiring__ = "WIRED"

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "trunk_0144.json")
MIX = os.path.join(os.path.dirname(HERE), "builders", "mix_0144.json")
RETRIES = 3
MIN_H = 1.0


def flex_held(grad: dict, bar: dict) -> str | None:
    """Why flex's gradients do not hold at the bar, or None."""
    if not grad or grad.get("exit") not in (0, None) or not grad.get("finite"):
        return f"the gradient check did not run whole: {json.dumps(grad)[:300]}"
    if not grad.get("flex_calls") or grad.get("reference_flex_calls"):
        return f"flex calls {grad.get('flex_calls')} in the flex pass, {grad.get('reference_flex_calls')} in the reference's"
    rel, gn = grad.get("grad_worst_rel"), grad.get("gnorm_rel_diff")
    if rel is None or rel > bar["layer_rel"]:
        return f"the worst layer ({grad.get('grad_worst_layer')}) differs by {rel} of its largest gradient (bar {bar['layer_rel']})"
    if gn is None or gn > bar["gnorm_rel"]:
        return f"the gradient norms differ by {gn} (bar {bar['gnorm_rel']})"
    return None


def sources_file(dest: str, leg: str = "leg_1") -> dict:
    """The leg's shares as train_base's ``CB_SOURCES`` (``{"sources": [{"name", "weight"}]}``)."""
    m = json.load(open(MIX, encoding="utf-8"))[leg]
    src = {"leg": leg, "sources": [{"name": s["name"], "weight": s["share"]} for s in m["sources"] if s["share"] > 0]}
    json.dump(src, open(dest, "w", encoding="utf-8"), indent=1)
    return src


def stray_shards(corpus: str, src: dict) -> list[str]:
    """The shards in the corpus folder the sources file does not name (``pinned`` would read each at weight 1), and
    the ones it names that are not there: either refuses the trunk (Cowork 2026-12-31 07:45)."""
    have = {f[:-4] for f in os.listdir(corpus) if f.endswith(".u32")}
    named = {s["name"] for s in src["sources"]}
    return sorted(f"{n} (not in the sources)" for n in have - named) + sorted(f"{n} (missing)" for n in named - have)


def fetch_corpus(ctx, cfg: dict) -> str:
    """The leg's corpus into ``inputs/<corpus>/``, every file checked; only the files the leg reads."""
    rel = cfg["corpus"]
    local = os.path.join(ctx.inputs, rel)
    os.makedirs(local, exist_ok=True)
    man = json.load(open(fetch(ctx.remote, f"inputs/{rel}/trunk_inputs.json", os.path.join(local, "trunk_inputs.json")),
                         encoding="utf-8"))
    for name, f in sorted(man["files"].items()):
        fetch(ctx.remote, f"inputs/{rel}/{name}", os.path.join(local, name), f["sha256"])
    P.say(ctx, f"trunk: the corpus {rel}: {len(man['files'])} files, {sum(f['bytes'] for f in man['files'].values()) / 1e9:.2f} GB, checked")
    return local


def gate_env(cfg: dict) -> dict:
    """``CB_COPY_GATE`` from the config's ``copy_gate`` (its numbers only), or nothing."""
    g = cfg.get("copy_gate")
    return {"CB_COPY_GATE": json.dumps({k: g[k] for k in ("bar", "by_step", "every", "rise_evals")})} if g else {}


def gate_seen(ctx, arm: str, rec: dict) -> dict:
    """The trainer's gate file, into ``rec['gate']`` and to the remote with the metrics; {} when there is none."""
    path = os.path.join(ctx.run_dir(arm), f"k0144_{arm}_gate.json")
    if not os.path.exists(path):
        return {}
    g = json.load(open(path, encoding="utf-8"))
    rec["gate"] = {k: g.get(k) for k in ("gate", "passed", "stopped")}
    for f in [path, *glob.glob(os.path.join(ctx.run_dir(arm), "*_metrics.jsonl"))]:
        ctx.remote.put(f, f"runs/{arm}/{os.path.basename(f)}")
    return g


def trunk(ctx):
    cfg = json.load(open(CONFIG, encoding="utf-8"))
    rec = ctx.state.setdefault("trunk", {})
    why = flex_held((ctx.state.get("trunk_step") or {}).get("grad") or {}, cfg["flex_bar"])
    if why is None and ctx.clock.left_h() < MIN_H:
        why = f"{ctx.clock.left_h():.2f} h left on the clock, under {MIN_H} h"
    rate = (ctx.state.get("rate") or {}).get(cfg["shape"]) or {}
    shape = ((ctx.plan.get("rate") or {}).get("shapes") or {}).get(cfg["shape"])
    if why is None and (not shape or "micro" not in rate):
        why = f"the rate has no benched {cfg['shape']}"
    if why:
        rec["skipped"] = why
        P.say(ctx, f"trunk: not started: {why}")
        write_state(ctx.remote, ctx.work, ctx.state)
        return None
    corpus = fetch_corpus(ctx, cfg)
    src = sources_file(os.path.join(ctx.run_dir("trunk"), "trunk_sources.json"), cfg["leg"])
    stray = stray_shards(corpus, src)
    if stray:
        rec["skipped"] = f"the corpus folder and the sources file differ: {', '.join(stray)}"
        P.say(ctx, f"trunk: not started: {rec['skipped']}")
        write_state(ctx.remote, ctx.work, ctx.state)
        return None
    arm = "trunk"
    for attempt in range(1, RETRIES + 1):
        env = env_for(ctx, arm, shape, {**cfg["env"], "CB_CORPUS": corpus, "CB_MIX": "pinned",
                                        "CB_SOURCES": os.path.join(ctx.run_dir(arm), "trunk_sources.json"),
                                        **gate_env(cfg), "CB_STEPS": str(cfg["steps"]), "CB_MICRO": str(rate["micro"]),
                                        "CB_WALL_H": f"{max(ctx.clock.left_h(), 0.01):.4f}"})
        before = ((ctx.state.get("last_step_uploaded") or {}).get(arm) or {}).get("step", -1)
        rec.update(started=rec.get("started") or time.strftime("%F %T"), attempts=attempt, leg=src["leg"],
                   steps=cfg["steps"], micro=rate["micro"], shape=cfg["shape"])
        ctx.state["arm"] = arm
        write_state(ctx.remote, ctx.work, ctx.state)
        done = train_one(ctx, arm, env)
        g = gate_seen(ctx, arm, rec)
        if done:
            write_state(ctx.remote, ctx.work, ctx.state)
            return True
        if (g.get("stopped") or {}).get("why"):
            rec["stopped"] = (f"the copy gate at step {g['stopped']['step']}: {g['stopped']['why']}; its slot is saved "
                              f"and up; not run again (a new line decides)")
            P.say(ctx, f"trunk: {rec['stopped']}")
            break
        log = os.path.join(ctx.logs, f"train_{arm}.log")
        text = open(log, encoding="utf-8", errors="replace").read()[-20000:] if os.path.exists(log) else ""
        after = ((ctx.state.get("last_step_uploaded") or {}).get(arm) or {}).get("step", -1)
        if "NON-FINITE" in text:
            rec["stopped"] = f"a non-finite loss after step {after}: not retried (the same slot would fail again)"
            break
        if ctx.clock.left_h() < 0.25 or after <= before:
            rec["stopped"] = (f"the wall: {ctx.clock.left_h():.2f} h left" if ctx.clock.left_h() < 0.25
                              else f"run {attempt} moved no step on (newest slot {after})")
            break
        P.say(ctx, f"trunk: the trainer stopped at slot {after} with {ctx.clock.left_h():.1f} h left; run {attempt + 1} resumes")
    write_state(ctx.remote, ctx.work, ctx.state)
    return False
