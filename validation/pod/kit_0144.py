"""kit_0144 -- order 0144's first small rented session, one command, resumable from S3 (the launch sheet:
``docs/RUNKIT_0144.md``). Nothing here launches a box: Nick starts it, on his go, and runs this on it.

    python validation/pod/kit_0144.py --plan validation/pod/kit_0144_plan.json --work /opt/dlami/nvme/kit \\
        --remote s3://<bucket>/0144 [--until build|rate|pair]
    python validation/pod/kit_0144.py --smoke --work <tmp>/work --remote folder:<tmp>/remote --ceiling 1   # CPU, minutes

Phases, each recorded in ``pod_state.json`` on the remote (a restarted box picks up where the last one stopped):
  build   the build check, before anything else (``kit_0144_checks``): driver R570+, a CUDA 12.8 torch naming sm_120,
          96 GB, a bf16 matmul; any failure ends the session at once, in words. Then the hard stop is scheduled: an OS
          shutdown at the ceiling's hours, outside the kit and the trainer.
  fetch   the inputs the manifest names, sha256-checked; the newest checkpoint slot of an arm under way.
  kernels the Triton kernel tests on this card; a failing kernel is turned off for the run (0045's phase).
  rate    step 4a: tokens a second and the largest micro-batch under 92% of the card, at the approved shape and the
          fallback; then a hard kill and a resume at the approved shape (no NaN, the loss falling).
  pair    the tied and the separate-tables arms, the same CB_STEPS, seed, micro, tokens a step, S and corpus
          (``5b10f642``: so the same batches and the same held-out); every slot to S3 as it lands.
  qfhrr   order 0146's block (``kit_0146_qfhrr``): its runs in the approved order, each read after it; skipped in
          words when the plan has no block or the inputs no item 3.
  facts   order 0146's arm B block (``kit_0146_facts``), on Nick's go for the session and when the ceiling leaves its
          minutes after the reserve; skipped in words otherwise.
  done    every log and output to the remote; the plan's stop command.
The clock (``Clock``) is read between phases and given to the trainer as its wall limit, so a session at its ceiling
saves, uploads and stops; the OS shutdown is the stop if the kit itself hangs.

Wired: STANDALONE (the rented box's entry point).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))):
    if p not in sys.path:
        sys.path.insert(0, p)

import kit_0144_checks as K  # noqa: E402
import kit_0144_train as KT  # noqa: E402
import kit_0146_facts as KF  # noqa: E402
import kit_0146_qfhrr as KQ  # noqa: E402
import pod_phases as P  # noqa: E402
from pod_remote import fetch, open_remote, read_state, write_state  # noqa: E402

__wiring__ = "STANDALONE"

PHASES = ("build", "fetch", "kernels", "rate", "pair", "qfhrr", "facts", "done")
MANIFEST = "pod_inputs.json"


class Ctx:
    """The run's context, in the shape 0045's phases and watcher read (``pod_phases``, ``pod_train.Watcher``)."""

    def __init__(self, a, remote, manifest: dict, state: dict, plan: dict, clock) -> None:
        self.work, self.remote, self.manifest, self.state, self.plan, self.clock = a.work, remote, manifest, state, plan, clock
        self.inputs, self.runs, self.logs = (os.path.join(a.work, d) for d in ("inputs", "runs", "logs"))
        for d in (self.inputs, self.runs, self.logs):
            os.makedirs(d, exist_ok=True)
        self.smoke, self.child = a.smoke, None
        self.build_card = json.loads(a.card) if a.card else None          # (tests) the build record of a box
        self.card = {"gb": float(self.build_card.get("gib") or 0)} if self.build_card else None   # what bench_arm reads
        self.kernel_tests = a.kernel_tests if a.kernel_tests is not None else list(P.KERNEL_TESTS)

    def path(self, key: str) -> str:
        return os.path.join(self.inputs, self.manifest["named"][key])

    def run_dir(self, arm: str) -> str:
        d = os.path.join(self.runs, arm)
        os.makedirs(d, exist_ok=True)
        return d


def load_plan(path: str, smoke: bool, ceiling: float | None = None) -> dict:
    plan = json.load(open(path, encoding="utf-8"))
    if smoke:
        plan = KT.smoke_plan(plan)
    if ceiling is not None:
        if not smoke:
            raise SystemExit("--ceiling is for the smoke: a real session's ceiling is Nick's, written in the plan")
        plan["session_ceiling_usd"] = ceiling
    missing = [k for k in ("session_ceiling_usd", "usd_per_hour") if not plan.get(k)]
    if missing:
        raise SystemExit(f"the plan has no {', '.join(missing)}: the ceiling is Nick's, written in the plan before a launch")
    return plan


def build(ctx) -> None:
    info = ctx.build_card if ctx.build_card is not None else (None if ctx.smoke else K.build_info())
    if info is None:
        P.say(ctx, "build: the smoke on a CPU skips the card's checks")
    else:
        bad = K.build_failures(info)
        ctx.state["build"] = {"info": {k: (list(v) if isinstance(v, tuple) else v) for k, v in info.items()}, "failures": bad}
        write_state(ctx.remote, ctx.work, ctx.state)
        if bad:
            raise SystemExit("the build check failed; nothing is built on this box:\n  - " + "\n  - ".join(bad))
        P.say(ctx, f"build: driver {info['driver']}, torch {info['torch']} (CUDA {info['cuda']}), "
                   f"capability {info['capability']}, {info['gib']} GiB, bf16 matmul ran")
    minutes = ctx.clock.os_stop_minutes()
    cmd = K.schedule_os_stop(minutes, dry=ctx.smoke or bool(os.environ.get("CB_KIT_NO_SHUTDOWN")))
    ctx.state["os_stop"] = {"cmd": " ".join(cmd), "minutes": minutes, "at": time.strftime("%F %T")}
    P.say(ctx, f"the hard stop: {' '.join(cmd)} ({minutes} minutes: the ceiling's "
               f"{ctx.clock.hours:.1f} h less {ctx.clock.used_h():.2f} h used)")


def done(ctx) -> None:
    ctx.state["finished"] = time.strftime("%F %T")
    ctx.clock.tick()
    write_state(ctx.remote, ctx.work, ctx.state)
    for f in sorted(os.listdir(ctx.logs)):
        ctx.remote.put(os.path.join(ctx.logs, f), f"logs/{f}")
    P.say(ctx, f"done: every output is on the remote ({ctx.remote.name()}); {ctx.clock.used_h():.2f} h of "
               f"{ctx.clock.hours:.1f} used")
    stop = ctx.plan.get("stop_command")
    if stop and not ctx.smoke:
        P.say(ctx, f"stopping the box: {stop}")
        subprocess.run(stop, shell=True, check=False)


def phase_fn(name: str):
    return {"build": build, "fetch": P.fetch_inputs, "kernels": P.kernels, "rate": KT.rate, "pair": KT.pair,
            "qfhrr": KQ.qfhrr, "facts": KF.facts, "done": done}[name]


def load_manifest(a, remote) -> dict:
    if a.smoke and not remote.exists(f"inputs/{MANIFEST}"):
        return KT.smoke_inputs(a.work, remote)
    local = os.path.join(a.work, "inputs", MANIFEST)
    fetch(remote, f"inputs/{MANIFEST}", local)
    return json.load(open(local, encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=os.path.join(HERE, "kit_0144_plan.json"))
    ap.add_argument("--work", required=True, help="the local NVMe folder: inputs/, runs/, logs/")
    ap.add_argument("--remote", required=True, help="s3://<bucket>/<prefix> | folder:<dir>")
    ap.add_argument("--until", default="", choices=("",) + PHASES, help="stop once this phase is done")
    ap.add_argument("--smoke", action="store_true", help="a tiny shape on the CPU, minutes; a folder remote")
    ap.add_argument("--ceiling", type=float, default=None, help="(smoke, tests) the session's ceiling in dollars")
    ap.add_argument("--card", default="", help="(tests) a JSON build record standing in for the real box")
    ap.add_argument("--kernel-tests", nargs="*", default=None, help="(tests) the kernel test files to run")
    a = ap.parse_args(argv)
    os.makedirs(a.work, exist_ok=True)
    plan = load_plan(a.plan, a.smoke, a.ceiling)
    remote = open_remote(a.remote)
    manifest = load_manifest(a, remote)
    state = read_state(remote, a.work)
    state.setdefault("plan", plan)                       # written once: a restarted box keeps the plan it started with
    if state["plan"] != plan:
        print("the plan differs from the one this session started with; keeping the first", flush=True)
    plan = state["plan"]
    clock = K.Clock(state, plan["session_ceiling_usd"], plan["usd_per_hour"], plan.get("reserve_h", 0.5),
                    booted=(f"smoke-{os.getpid()}", time.time()) if a.smoke else None)   # a smoke counts from its start
    ctx = Ctx(a, remote, manifest, state, plan, clock)
    if state.get("phase") and state["phase"] not in state["done"]:
        state["restarts"] = state.get("restarts", 0) + 1
    P.say(ctx, f"work {a.work}; remote {remote.kind} {remote.name()}; ceiling ${plan['session_ceiling_usd']} = "
               f"{clock.hours:.1f} h, {clock.used_h():.2f} h used; {'SMOKE; ' if a.smoke else ''}done: {state['done']}")
    for name in PHASES:
        again = name in ("build", "fetch")               # a new box checks its own build and fills its own disk
        if name in state["done"] and not again:
            continue
        if name != "done" and clock.left_h() <= 0:
            P.say(ctx, f"the clock: {clock.left_h():.2f} h left before the reserve; no phase starts, the outputs go up")
            done(ctx)
            return 4
        state["phase"] = name
        write_state(remote, a.work, state)
        P.say(ctx, f"--- phase {name}" + (" (again, on this box)" if again and name in state["done"] else ""))
        ok = phase_fn(name)(ctx)
        clock.tick()
        if ok is False:
            write_state(remote, a.work, state)
            P.say(ctx, f"phase {name} did not finish; rerun to resume")
            if clock.left_h() <= 0:
                done(ctx)
                return 4
            return 3
        if name not in state["done"]:
            state["done"].append(name)
        write_state(remote, a.work, state)
        if a.until and name == a.until:
            P.say(ctx, f"stopped after {name} (--until); rerun without it to go on")
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
