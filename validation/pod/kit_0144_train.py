"""kit_0144_train -- the rented session's two training phases (order 0144): ``rate`` (step 4a) and ``pair``.

- ``rate``: the trainer's bench (``CB_MODE=bench``, 0045's ``bench_arm``) at each of the plan's rate shapes -- the
  approved shape and the fallback -- for tokens a second and the largest micro-batch under 92% of the card. Then, at the
  first shape, a short run hard-killed once its first checkpoint slot is whole and run again: it must resume from that
  slot, every loss finite, the last losses under the first (guard 3: no NaN, the loss falling, a resume).
- ``pair``: the plan's arms (tied and separate tables) with **one** set of run settings, recorded once and reused by a
  restarted box: ``CB_STEPS`` (from the slower arm's measured rate and the hours each, unless the plan fixes it),
  ``CB_MICRO`` (the smaller of the two arms' best), and the plan's fixed keys (seed, tokens a step, S, the schedule),
  the same corpus. A batch is a function of the seed, the step, the micro and the phase, and the held-out windows are
  fixed (``tests/validation/test_pair_batches_0144.py``), so the two arms read the same batches and the same held-out.
  Each arm's slots go to the remote as they land (0045's ``Watcher``); the clock's hours left are its wall limit.

Wired: WIRED (``kit_0144.py``).
"""
from __future__ import annotations

import glob
import json
import math
import os
import re
import subprocess
import sys
import time

import kit_0144_stop as KS
import pod_phases as P
from pod_remote import STATE_LOCK, sha256, write_state
from pod_train import Watcher, checked

__wiring__ = "WIRED"

SAME = ("CB_STEPS", "CB_SEED", "CB_MICRO", "CB_TOKENS_PER_STEP", "CB_S", "CB_CORPUS")   # the pair's shared settings


def env_for(ctx, name: str, shape: dict, extra: dict | None = None) -> dict:
    """A run's environment: the plan's base and fixed keys, the shape, the inputs, its own run folder; no card lock (a
    rented box shares its card with no one); a kernel the kernels phase turned off stays off."""
    env = dict(os.environ)
    env.update(ctx.plan.get("base") or {})
    env.update(ctx.plan.get("fixed") or {})
    env.update(shape)
    env.update(CB_CORPUS=ctx.path("corpus"), CB_DRIVE_DIR=ctx.run_dir(name), CB_LOCAL_DIR=os.path.join(ctx.run_dir(name), "local"),
               CB_NAME=f"k0144_{name}", CB_CARD_LOCK="0")
    if ctx.manifest["named"].get("tokenizer"):
        env["CUBBY_SPM"] = ctx.path("tokenizer")
    for flag, verdict in (ctx.state.get("kernels") or {}).items():
        if str(verdict).startswith("off"):
            env[flag] = "0"
    env.update(extra or {})
    return env


def _metrics(run_dir: str) -> list[dict]:
    rows = []
    for f in glob.glob(os.path.join(run_dir, "*_metrics.jsonl")):
        rows += [json.loads(x) for x in open(f, encoding="utf-8") if x.strip()]
    return rows


def resume_check(ctx, shape_name: str, shape: dict, micro: int) -> dict:
    """A short run killed (SIGKILL, as a lost box) once its first slot is whole, then run again to its end."""
    spec = ctx.plan["rate"]["resume"]
    name = f"resume_{shape_name}"
    env = env_for(ctx, name, shape, {"CB_STEPS": str(spec["steps"]), "CB_WARMUP": str(spec["warmup"]),
                                     "CB_CKPT_MIN": str(spec["ckpt_min"]), "CB_MICRO": str(micro), "CB_EVAL": "100000000",
                                     "CB_STABLE_END": "0", "CB_GEN": "0"})
    cmd = [sys.executable, "-u", "validation/train_base.py"]
    watch = Watcher(ctx, name, 0)
    killed_at = None
    with open(os.path.join(ctx.logs, f"train_{name}_1.log"), "w", encoding="utf-8") as log:
        p = subprocess.Popen(cmd, cwd=P.REPO, env=env, stdout=log, stderr=subprocess.STDOUT)
        while p.poll() is None:
            slots = [s for s in watch.slots() if s[0] >= 2]
            if slots:
                killed_at = slots[-1][0]
                p.kill()
                p.wait()
                break
            time.sleep(0.2)
    if killed_at is None:
        return {"passed": False, "why": f"the run ended (exit {p.returncode}) before a slot to kill at"}
    P.run(ctx, cmd, env, f"train_{name}_2.log", check=False)
    second = open(os.path.join(ctx.logs, f"train_{name}_2.log"), encoding="utf-8").read()
    losses = [(r["step"], r["loss"]) for r in _metrics(ctx.run_dir(name)) if "loss" in r]
    vals = [v for _s, v in sorted(losses)]
    finite = all(math.isfinite(v) for v in vals)
    k = max(1, min(5, len(vals) // 4))
    falling = bool(vals) and sum(vals[-k:]) / k < sum(vals[:k]) / k
    final = os.path.exists(os.path.join(ctx.run_dir(name), f"k0144_{name}_final.pt"))
    m = re.search(r"resumed .* @ step (\d+)", second)
    resumed = bool(m)
    out = {"killed_at_slot": killed_at, "resumed": resumed, "resumed_at": int(m.group(1)) if m else None, "final": final,
           "steps_logged": len(vals), "first": [round(v, 4) for v in vals[:k]], "last": [round(v, 4) for v in vals[-k:]], "finite": finite,
           "falling": falling}
    out["passed"] = all((resumed, final, finite, falling))
    return out


def card_of(ctx) -> str:
    """The card rate.json's numbers are for (0161's ruling 7): the build check's reading, else the card's own."""
    return ((ctx.state.get("build") or {}).get("info") or {}).get("name") or (ctx.card or P.card_info())["name"]


def rate(ctx) -> None:
    r = ctx.state.setdefault("rate", {})
    shapes, card = ctx.plan["rate"]["shapes"], card_of(ctx)
    first = next(iter(shapes))
    r.update({"card": r.get("card", card), **({"peak": ctx.plan["peak"]} if "peak" in ctx.plan else {})})  # its source
    for name, shape in shapes.items():
        if name in r:
            continue
        try:
            r[name] = dict(P.bench_arm(ctx, f"rate_{name}", env_for(ctx, f"rate_{name}", shape)), card=card)
        except P.NoFit as e:                         # a shape the card can't hold is a result, any shape (ruling 7)
            r[name] = {"fits": False, "oom": e.oom, "largest_fit": None, "card": card}
            P.say(ctx, f"rate {name}: does not fit on the {card} at any micro tried {e.oom}; recorded, the session goes on")
        except SystemExit as e:                      # the first shape must bench; a later one (flex on, say) may fail
            if name == first:
                raise
            r[name] = {"failed": str(e), "card": card}
            P.say(ctx, f"rate {name}: did not bench ({e}); recorded, the session goes on")
        else:                                        # "does not fit" at r[name]["oom"], with the largest that did
            P.say(ctx, f"rate {name}: micro {r[name]['micro']}, {r[name]['tok_s']:,.0f} tok/s, MFU "
                       f"{100 * r[name]['mfu']:.1f}%, peak {r[name]['peak_gb']} GB" + (
                           f"; does not fit at micro {r[name]['oom']}, {r[name]['largest_fit']} did" if r[name].get("oom") else ""))
        write_state(ctx.remote, ctx.work, ctx.state)
    at = next((n for n in shapes if "micro" in r[n]), None)          # the first shape that fits: the resume's
    if at is None:
        r.setdefault("resume", {"passed": None, "skipped": f"no shape fits on the {card}", "card": card})
    elif "resume" not in r:
        r["resume"] = dict(resume_check(ctx, at, shapes[at], r[at]["micro"]), card=card)
        P.say(ctx, f"rate: the resume at the {at} shape: {r['resume']}")
    if at and "probe" not in r and r["resume"].get("passed"):       # order 0182's ruling A: the probes timed once
        import kit_0182_probe as KP
        r["probe"] = dict(KP.timed(ctx, at, shapes[at], r), card=card)
        P.say(ctx, f"rate: the probes: {r['probe']}")
    out = os.path.join(ctx.runs, "rate.json")
    json.dump(r, open(out, "w", encoding="utf-8"), indent=1)
    ctx.remote.put(out, "runs/rate.json")
    write_state(ctx.remote, ctx.work, ctx.state)
    if at is None and getattr(ctx, "until", "") == "rate":
        return P.say(ctx, f"rate: no shape fits on the {card}; rate.json says so for each, and the block ends here")
    if at is None:
        raise SystemExit(f"no shape fits on the {card} (rate.json says so for each); nothing more trains on this card")
    if not r["resume"]["passed"]:
        raise SystemExit(f"guard 3 failed at the {at} shape: {r['resume']}; nothing more trains until Cowork rules")


def pair_settings(ctx) -> dict:
    """The one set of settings both arms train under, decided once from the arms' benches and the clock."""
    arms, spec = ctx.plan["pair"]["arms"], ctx.plan["pair"]
    benches = {a: P.bench_arm(ctx, f"pair_{a}", env_for(ctx, f"pair_{a}", shape)) for a, shape in arms.items()}
    micro = min(b["micro"] for b in benches.values())
    tok_s = min(next((row["tok_s"] for row in b["rows"] if row["micro"] == micro), b["tok_s"]) for b in benches.values())
    tps = int(ctx.plan["fixed"]["CB_TOKENS_PER_STEP"])
    hours_each = float(spec.get("hours_each") or ctx.clock.left_h() / len(arms))
    steps = int(spec.get("steps") or int(hours_each * 3600 * tok_s / tps))
    if steps < 1:
        raise SystemExit(f"the pair has no steps to run ({hours_each:.2f} h each at {tok_s:,.0f} tok/s)")
    settings = {k: str(v) for k, v in (ctx.plan.get("fixed") or {}).items()}
    settings.update(CB_STEPS=str(steps), CB_MICRO=str(micro), CB_HOURS=f"{hours_each:.4f}")
    return {"settings": settings, "benches": benches, "tok_s": tok_s, "hours_each": round(hours_each, 4),
            "tokens_each": steps * tps, "decided": time.strftime("%F %T")}


class KitWatcher(Watcher):
    """0045's watcher, and the stable phase's end checkpoint to the remote the moment it is whole (item 4: a failed
    gate is answered by a new decay from it, so it must outlive the box)."""

    every_state_s = 300.0                            # the clock reaches the remote at least this often

    def once(self) -> None:
        with STATE_LOCK:
            self.ctx.clock.tick()
        super().once()
        if time.time() - getattr(self, "_wrote", 0.0) >= self.every_state_s:
            write_state(self.ctx.remote, self.ctx.work, self.ctx.state)
            self._wrote = time.time()
        pt = os.path.join(self.ctx.run_dir(self.arm), f"k0144_{self.arm}_stable_end.pt")
        done = self.ctx.state.get("stable_end_uploaded") or {}
        try:
            side = json.load(open(pt + ".json", encoding="utf-8"))
        except (OSError, ValueError):
            return
        if self.arm in done or side.get("step", -1) < 0 or not os.path.exists(pt) or os.path.getsize(pt) != side.get("bytes"):
            return
        for f in (pt, pt + ".json"):
            self.ctx.remote.put(f, f"runs/{self.arm}/{os.path.basename(f)}")
        with STATE_LOCK:
            self.ctx.state.setdefault("stable_end_uploaded", {})[self.arm] = {"step": side["step"], "at": time.strftime("%F %T")}
        write_state(self.ctx.remote, self.ctx.work, self.ctx.state)
        P.say(self.ctx, f"uploaded {self.arm}'s stable-phase end (step {side['step']})")


def train_one(ctx, arm: str, env: dict) -> bool:
    final = os.path.join(ctx.run_dir(arm), f"k0144_{arm}_final.pt")
    if os.path.exists(final):
        return True
    w = KitWatcher(ctx, arm, 0.5 if ctx.smoke else 15.0)
    w.start()
    try:
        P.run(ctx, [sys.executable, "-u", "validation/train_base.py"], env, f"train_{arm}.log", check=False)
    finally:
        w.stop.set()
        w.join(timeout=600)
    checked(w, arm)
    if not os.path.exists(final):
        P.say(ctx, f"{arm}: the trainer stopped before its final (the clock, or a failure); rerun resumes from the newest slot")
        return False
    for f in [final, os.path.join(ctx.run_dir(arm), f"k0144_{arm}_stable_end.pt"), *glob.glob(os.path.join(ctx.run_dir(arm), "*_metrics.jsonl"))]:
        if os.path.exists(f):
            ctx.remote.put(f, f"runs/{arm}/{os.path.basename(f)}")
    return True


def pair(ctx):
    pr = ctx.state.setdefault("pair", {})
    if "settings" not in pr:
        pr.update(pair_settings(ctx))
        P.say(ctx, f"pair: {pr['settings']['CB_STEPS']} steps each at micro {pr['settings']['CB_MICRO']} "
                   f"({pr['tokens_each'] / 1e9:.3f}B tokens each, {pr['hours_each']} h each at {pr['tok_s']:,.0f} tok/s)")
        write_state(ctx.remote, ctx.work, ctx.state)
    envs = {a: env_for(ctx, a, shape, pr["settings"]) for a, shape in ctx.plan["pair"]["arms"].items()}
    differ = [k for k in SAME if len({e.get(k) for e in envs.values()}) != 1]
    if differ:
        raise SystemExit(f"the pair's arms differ on {differ}: they would not read the same batches")
    order = list(envs)
    for i, (arm, env) in enumerate(envs.items()):
        if arm in pr.get("done", []) or KS.pair_ended(ctx, pr, arm):
            continue
        # the wall: what the clock has left, less the hours the arms after this one need (each keeps its share)
        later = sum(1 for a in order[i + 1:] if a not in pr.get("done", []))
        env = dict(env, CB_WALL_H=f"{max(ctx.clock.left_h() - later * pr['hours_each'], 0.01):.4f}")
        ctx.state["arm"] = arm
        write_state(ctx.remote, ctx.work, ctx.state)
        if not train_one(ctx, arm, env):
            return False
        pr.setdefault("done", []).append(arm)
        ctx.clock.tick()
        write_state(ctx.remote, ctx.work, ctx.state)
    return True


#: base-v2 at the smoke's size (order 0144): four heads over one, as the approved shape's 24 over 6; L 7, so the plan's
#: attention every 3rd layer gives three attention layers and its anchor every 3rd of those one anchor (layer 6)
SMOKE_V2 = {"CB_HEADS": "4", "CB_KV_HEADS": "1", "CB_L": "7"}


def smoke_plan(plan: dict) -> dict:
    """The plan at the smoke's tiny shape, on the CPU: the same phases and the same rules, seconds a phase. The base is
    the plan's own (base-v2: GQA, the anchors, the conv, the gate, the trimmed SwiGLU, the fused loss) with TINY's
    sizes over it, the anchor's window between the window and S, so the smoke trains and resumes the trunk the box
    will, not the older one (until 2026-12-25 it replaced the base with TINY's and trained neither)."""
    tiny = {k: v for k, v in P.TINY.items() if k not in ("CB_STEPS", "CB_MICRO", "CB_SEED", "CB_S", "CB_TOKENS_PER_STEP")}
    base = {**plan["base"], **tiny, "CB_ATTN_EVERY": plan["base"].get("CB_ATTN_EVERY", tiny["CB_ATTN_EVERY"]),
            "CB_ANCHOR_WINDOW": "8", "CB_HEADS": SMOKE_V2["CB_HEADS"], "CB_COMPILE": "0"}
    one = {k: v for k, v in SMOKE_V2.items() if k != "CB_HEADS"}
    return {**plan, "usd_per_hour": 1.0, "reserve_h": 0.0, "base": base,
            "fixed": {"CB_SEED": "0", "CB_S": "16", "CB_TOKENS_PER_STEP": "64"},
            "rate": {"shapes": {"approved": {**one, "CB_TIE_EMBED": "1"}, "fallback": {**one, "CB_L": "4", "CB_TIE_EMBED": "1"}},
                     "resume": {"steps": 40, "warmup": 2, "ckpt_min": 0}},
            "pair": {"steps": 8, "arms": {"tied": {**one, "CB_TIE_EMBED": "1"}, "separate": dict(one)}},
            "qfhrr_0146": __import__("kit_0146_qfhrr").smoke_block(),
            "qfhrr_0146_b": __import__("kit_0146_facts").smoke_block()}


def smoke_inputs(work: str, remote) -> dict:
    """Two shards that can be learnt (a cycle of 12 ids with a tenth of them noise, so a tiny model's loss falls),
    their manifest, uploaded under inputs/ (once: a second box fetches them)."""
    import numpy as np
    folder = os.path.join(work, "_build_inputs")
    corpus = os.path.join(folder, "corpus")
    os.makedirs(corpus, exist_ok=True)
    rng, sizes, holds = np.random.default_rng(0), {}, {}
    for i, name in enumerate(("books", "wikipedia", "entities")):
        n = 20000 + 100 * i
        ids = np.tile(np.arange(1, 13, dtype=np.uint32), n // 12 + 1)[:n]
        noise = rng.random(n) < 0.1
        ids[noise] = rng.integers(1, 40, size=int(noise.sum()), dtype=np.uint32)
        ids.tofile(os.path.join(corpus, f"{name}.u32"))
        sizes[name], holds[name] = n - 400, 400
    json.dump(sizes, open(os.path.join(corpus, "_sizes.json"), "w"))
    json.dump(holds, open(os.path.join(corpus, "_holdout.json"), "w"))
    __import__("kit_0146_qfhrr").smoke_targets(os.path.join(folder, "qfhrr"), sizes["entities"] + 400, 400)
    files = {}
    for d, _ds, fs in os.walk(folder):
        for f in sorted(fs):
            rel = os.path.relpath(os.path.join(d, f), folder).replace(os.sep, "/")
            files[rel] = {"bytes": os.path.getsize(os.path.join(d, f)), "sha256": sha256(os.path.join(d, f))}
    man = {"commit": "smoke", "built": time.strftime("%F %T"), "files": files,
           "named": {"corpus": "corpus", "qfhrr_targets": "qfhrr"}}
    json.dump(man, open(os.path.join(folder, "pod_inputs.json"), "w", encoding="utf-8"), indent=1)
    for rel in list(files) + ["pod_inputs.json"]:
        remote.put(os.path.join(folder, rel), f"inputs/{rel}")
    return man


__all__ = ["KitWatcher", "SAME", "SMOKE_V2", "env_for", "pair", "pair_settings", "rate", "resume_check", "smoke_inputs", "smoke_plan"]
