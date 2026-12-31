"""kit_0144 -- order 0144's first small rented session, one command, resumable from S3 (the launch sheet:
``docs/RUNKIT_0144.md``). Nothing here launches a box: Nick starts it, on his go, and runs this on it.

    python validation/pod/kit_0144.py --plan validation/pod/kit_0144_plan.json --work /opt/dlami/nvme/kit \\
        --remote s3://<bucket>/0144 [--until build|rate|pair]
    python validation/pod/kit_0144.py --smoke --work <tmp>/work --remote folder:<tmp>/remote --ceiling 1   # CPU, minutes

The kit's first act, before the remote or any check, is the box's own stop (``kit_0144_stop``): ``sudo -n true``,
then an OS shutdown at the ceiling's hours, outside the kit and the trainer (exact once the state says what is used).
A box that can't schedule it starts no work.

Phases, each recorded in ``pod_state.json`` on the remote (a restarted box picks up where the last one stopped):
  self    the self-check, seconds, on every box: sudo, the stop scheduled, cancelled and again, an object put under
          the prefix and read back, the state written and read back.
  build   the build check (``kit_0144_checks``): driver R570+, a CUDA 12.8 torch naming sm_120, 96 GB, a bf16 matmul;
          any failure ends the session at once, in words.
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

**A kit that ends before ``done``** (an exception, a failed check, a phase that did not finish, the watcher's verdict)
writes why in ``state['ended']`` (and ``state['ends']``, the last 20), sends the state and the logs up, and stops the
box ``FAIL_STOP_MIN`` minutes later (``sudo shutdown -c`` keeps it, for someone at the box); Ctrl-C only records.
One that can't start (no plan, no remote) stops the box too. The next box says the last end before its first phase.
``--until`` is a wait, capped at the plan's ``until_wait_min`` (30): then the box stops, and the next box records
"no next line" as an end (``kit_0144_stop.wait_after``). A held session (the plan's ``hold``) waits instead, after its
``--until`` or an end, for its next line on S3 (``kit_0144_next``), to its ceiling.

Wired: STANDALONE (the rented box's entry point).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))):
    if p not in sys.path:
        sys.path.insert(0, p)

import kit_0144_checks as K  # noqa: E402
import kit_0144_train as KT  # noqa: E402
import kit_0146_facts as KF  # noqa: E402
import kit_0144_flex as KX  # noqa: E402
import kit_0144_next as NX  # noqa: E402
import kit_0144_trunk as KR  # noqa: E402
import kit_0144_stop as S  # noqa: E402
import kit_0146_qfhrr as KQ  # noqa: E402
import dash_box as DB  # noqa: E402
import pod_phases as P  # noqa: E402
from pod_remote import STATE_LOCK, fetch, open_remote, read_state, redact, write_state  # noqa: E402

__wiring__ = "STANDALONE"

PHASES = ("self", "build", "fetch", "kernels", "rate", "flex", "pair", "trunk_step", "trunk", "qfhrr", "facts", "done")   # 0161 rulings 11, 12
MANIFEST = "pod_inputs.json"
FAIL_STOP_MIN = 5                                    # a box whose kit ended on a failure stops this long after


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
        bad = K.build_failures(info, ctx.plan.get("card"))           # the plan's card's lines (0161's ruling 7)
        ctx.state["build"] = {"info": {k: (list(v) if isinstance(v, tuple) else v) for k, v in info.items()}, "failures": bad}
        write_state(ctx.remote, ctx.work, ctx.state)
        if bad:
            raise SystemExit("the build check failed; nothing is built on this box:\n  - " + "\n  - ".join(bad))
        P.say(ctx, f"build: driver {info['driver']}, torch {info['torch']} (CUDA {info['cuda']}), "
                   f"capability {info['capability']}, {info['gib']} GiB, bf16 matmul ran")


def done(ctx) -> None:
    ctx.state["finished"] = time.strftime("%F %T")
    ctx.clock.tick()
    write_state(ctx.remote, ctx.work, ctx.state)
    for f in sorted(os.listdir(ctx.logs)):
        ctx.remote.put(os.path.join(ctx.logs, f), f"logs/{f}")
    P.say(ctx, f"done: every output is on the remote ({ctx.remote.name()}); {ctx.clock.used_h():.2f} h of "
               f"{ctx.clock.hours:.1f} used")
    DB.stop(getattr(ctx, "board", None))            # order 0182: the page's last state, mirrored
    stop = ctx.plan.get("stop_command")
    if stop and not ctx.smoke:
        P.say(ctx, f"stopping the box: {stop}")
        subprocess.run(stop, shell=True, check=False)


def _say(ctx, text: str) -> None:
    try:
        P.say(ctx, text)
    except Exception:                                # noqa: BLE001 -- (a full disk) printed at least
        print(text, flush=True)


def ended(ctx, phase, why: str, stop: bool = True) -> None:
    """The kit ends before ``done``: the box's stop scheduled, then why in the state, the state and the logs up (in the
    stop's minutes). Each step is tried alone and none raises: a remote or a disk that fails still gets the box stopped.
    A plan with ``hold`` (Nick, 2026-12-31: "do not kill the machine hold on to it") keeps the box to its ceiling."""
    held = bool((getattr(ctx, "plan", None) or {}).get("hold"))
    minutes = ctx.clock.os_stop_minutes() if held else FAIL_STOP_MIN
    cmd = ["sudo", "shutdown", "-h", f"+{minutes}"]
    rec = {"phase": phase, "why": redact(why.strip())[-3000:], "at": time.strftime("%F %T"),
           "stop": " ".join(cmd) if stop else None}
    with STATE_LOCK:
        ctx.state["ended"] = rec
        ctx.state["ends"] = (ctx.state.get("ends") or [])[-19:] + [rec]
    _say(ctx, f"ended in phase {phase}:\n{rec['why']}")
    steps = (("the stop", lambda: stop and K.schedule_os_stop(minutes, dry=S.dry(ctx.smoke))),   # first: a hung
             ("the state", lambda: (ctx.clock.tick(), write_state(ctx.remote, ctx.work, ctx.state))),   # upload can't hold it
             ("the logs", lambda: [ctx.remote.put(os.path.join(ctx.logs, f), f"logs/{f}") for f in sorted(os.listdir(ctx.logs))]),
             ("the page", lambda: DB.stop(getattr(ctx, "board", None))))
    for what, step in steps:
        try:
            step()
        except Exception as e:                       # noqa: BLE001 -- said; the steps after it still run
            _say(ctx, f"ended: {what} failed: {e}")
    if stop:
        _say(ctx, f"the box stops in {minutes} minutes ({rec['stop']})" + ("; held to its ceiling (the plan's hold)"
                  if held else "; `sudo shutdown -c` keeps it"))


def phase_fn(name: str):
    return {"self": S.self_check, "build": build, "fetch": P.fetch_inputs, "kernels": P.kernels, "rate": KT.rate, "flex": KX.flex, "pair": KT.pair, "trunk_step": KX.trunk_step, "trunk": KR.trunk,
            "qfhrr": KQ.qfhrr, "facts": KF.facts, "done": done}[name]


def load_manifest(a, remote) -> dict:
    if a.smoke and not remote.exists(f"inputs/{MANIFEST}"):
        return KT.smoke_inputs(a.work, remote)
    local = os.path.join(a.work, "inputs", MANIFEST)
    fetch(remote, f"inputs/{MANIFEST}", local)
    return json.load(open(local, encoding="utf-8"))


def main(argv=None) -> int:
    a = args(argv)
    ctx = None
    try:
        ctx = start(a)
        rc = phases(ctx, a)
    except S.Refused:                                # it said why itself; no stop can be scheduled
        raise
    except KeyboardInterrupt:
        if ctx is not None:
            ended(ctx, ctx.state.get("phase"), "stopped by hand (Ctrl-C)", stop=False)
        raise
    except BaseException:                            # SystemExit too: a failed check or guard ends the session
        why = traceback.format_exc()
        if ctx is not None:
            ended(ctx, ctx.state.get("phase"), why)
        else:
            print(f"{redact(why)}\nthe kit could not start; the box stops in {FAIL_STOP_MIN} minutes "
                  "(`sudo shutdown -c` keeps it)", flush=True)
            K.schedule_os_stop(FAIL_STOP_MIN, dry=S.dry(a.smoke))
        if ctx is not None and NX.waits(ctx, a, 3):
            NX.wait(ctx, a)                          # a held box: its next line, read from S3, or its ceiling
        raise
    if NX.waits(ctx, a, rc):
        NX.wait(ctx, a)
    return rc


def args(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=os.path.join(HERE, "kit_0144_plan.json"))
    ap.add_argument("--work", required=True, help="the local NVMe folder: inputs/, runs/, logs/")
    ap.add_argument("--remote", required=True, help="s3://<bucket>/<prefix> | folder:<dir>")
    ap.add_argument("--until", default="", choices=("",) + PHASES, help="stop once this phase is done")
    ap.add_argument("--smoke", action="store_true", help="a tiny shape on the CPU, minutes; a folder remote")
    ap.add_argument("--ceiling", type=float, default=None, help="(smoke, tests) the session's ceiling in dollars")
    ap.add_argument("--card", default="", help="(tests) a JSON build record standing in for the real box")
    ap.add_argument("--kernel-tests", nargs="*", default=None, help="(tests) the kernel test files to run")
    return ap.parse_args(argv)


def start(a) -> Ctx:
    """The plan; the box's first stop; the remote, the state and the clock; the exact stop; the last box's end and
    wait, said; the manifest."""
    os.makedirs(a.work, exist_ok=True)
    plan = load_plan(a.plan, a.smoke, a.ceiling)
    refused = S.first_stop(plan, a.smoke)            # before the remote or any check: a kit killed now still stops
    remote = open_remote(a.remote)
    state = read_state(remote, a.work)
    state.setdefault("plan", plan)                       # written once: a restarted box keeps the plan it started with
    if state["plan"] != plan:
        print("the plan differs from the one this session started with; keeping the first", flush=True)
    plan = state["plan"]
    clock = K.Clock(state, plan["session_ceiling_usd"], plan["usd_per_hour"], plan.get("reserve_h", 0.5),
                    booted=(f"smoke-{os.getpid()}", time.time()) if a.smoke else None)   # a smoke counts from its start
    ctx = Ctx(a, remote, {}, state, plan, clock)
    if refused:
        ended(ctx, "stop", refused, stop=False)
        raise S.Refused(refused)
    S.exact_stop(ctx)
    if state.get("phase") and state["phase"] not in state["done"]:
        state["restarts"] = state.get("restarts", 0) + 1
    P.say(ctx, f"work {a.work}; remote {remote.kind} {remote.name()}; ceiling ${plan['session_ceiling_usd']} = "
               f"{clock.hours:.1f} h, {clock.used_h():.2f} h used; {'SMOKE; ' if a.smoke else ''}done: {state['done']}")
    said = S.waited(state)                           # the last --until's wait: cleared, or past its cap an end
    if said:
        P.say(ctx, said)
    last = state.pop("ended", None)                  # kept in state['ends']
    if last:
        P.say(ctx, f"the last box ended in phase {last['phase']} at {last['at']}:\n{last['why']}")
    ctx.manifest = load_manifest(a, remote)
    ctx.until, ctx.board = a.until, DB.start(ctx)    # order 0182's page: only on a plan with "dash"
    return ctx


def phases(ctx, a) -> int:
    state, clock, remote = ctx.state, ctx.clock, ctx.remote
    for name in PHASES:
        again = name in NX.AGAIN                          # a new box checks itself and its build, and fills its disk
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
            ended(ctx, name, f"phase {name} did not finish (an arm's trainer stopped before its final, or a run "
                             f"to read has no checkpoint); the logs say why; rerun to resume")
            return 3
        if name not in state["done"]:
            state["done"].append(name)
        write_state(remote, a.work, state)
        if a.until and name == a.until:
            S.wait_after(ctx, name)
            break
    return 0


if __name__ == "__main__":
    sys.exit(main())
