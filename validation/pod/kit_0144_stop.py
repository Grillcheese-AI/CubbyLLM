"""kit_0144_stop -- the rented box's own stops and its self-check (order 0144; Cowork, 2026-12-25 12:39).

- ``first_stop``: the kit's first act, before the remote, the build or any check. ``sudo -n true``, then
  ``shutdown -h +<the ceiling's whole hours>``; once the state is read, the exact minutes the ceiling has left. A box
  that can't schedule its own stop starts no work (the kit says so in the state, ``Refused``).
- ``self_check``: the first phase on every box, seconds. Sudo with no password; the ceiling's stop seen scheduled,
  cancelled, and scheduled again (systemd's ``/run/systemd/shutdown/scheduled``, or where the image keeps it elsewhere
  ``shutdown --show``'s answer: it fails only when neither shows the stop); a small object put under the prefix and
  read back; the state written and read back. A failure ends the session by the kit's end (``kit_0144.ended``).
- ``wait_after``: ``--until`` is a wait, capped. The box stops ``until_wait_min`` minutes later (the plan's; 30
  by default), and ``state['waiting']`` says so on the remote before the stop. The next line on this box schedules
  the ceiling's stop again (replacing the wait's) and clears it; a box after the cap turns it into an end, "no next line".

- ``pair_ended``: an arm of ``pair`` a ruling ended short of its steps (``PAIR_END``: Cowork 2026-12-31 10:20, "the
  separate arm: to 1,000", stopped on the box after its step-1,000 evaluation) is done once its newest slot on the
  remote is at that step: it is not resumed, and the pair goes on.

The smoke and the tests (``dry``) only say the sudo and shutdown commands; the put, the get and the state run.

Wired: WIRED (``kit_0144.py``).
"""
from __future__ import annotations

import os
import subprocess
import time

import kit_0144_checks as K
import pod_phases as P
from pod_remote import STATE_LOCK, read_state, write_state

__wiring__ = "WIRED"

SCHEDULED = "/run/systemd/shutdown/scheduled"        # systemd's record of a pending `shutdown -h +N`


class Refused(SystemExit):
    """The kit ended itself before any work, and has already said why in the state."""


def dry(smoke: bool) -> bool:
    return smoke or bool(os.environ.get("CB_KIT_NO_SHUTDOWN"))


def sudo_ok(run=subprocess.run) -> bool:
    try:
        return run(["sudo", "-n", "true"], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def first_stop(plan: dict, smoke: bool, run=subprocess.run) -> str | None:
    """Before anything else: the stop at the ceiling's whole hours (an upper bound until the state says what is used).
    Returns why it can't be scheduled, or None."""
    if dry(smoke):
        print("the first stop: the smoke only says it", flush=True)
        return None
    if not sudo_ok(run):
        return "`sudo -n true` failed: the box can't schedule its own stop, so no work starts; stop it by hand"
    minutes = max(1, int(60 * float(plan["session_ceiling_usd"]) / float(plan["usd_per_hour"])))
    K.schedule_os_stop(minutes, dry=False)
    print(f"the first stop: sudo shutdown -h +{minutes} (the ceiling's whole hours)", flush=True)
    return None


def exact_stop(ctx) -> None:
    """Once the state is read: the minutes the ceiling has left (replacing the first stop, or a wait's)."""
    minutes = ctx.clock.os_stop_minutes()
    cmd = K.schedule_os_stop(minutes, dry=dry(ctx.smoke))
    with STATE_LOCK:
        ctx.state["os_stop"] = {"cmd": " ".join(cmd), "minutes": minutes, "at": time.strftime("%F %T")}
    P.say(ctx, f"the hard stop: {' '.join(cmd)} ({minutes} minutes: the ceiling's {ctx.clock.hours:.1f} h less "
               f"{ctx.clock.used_h():.2f} h used)")


def shown(run=subprocess.run) -> bool:
    """``shutdown --show`` (systemd 250+) says a stop is pending."""
    try:
        r = run(["sudo", "-n", "shutdown", "--show"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return False
    said = f"{r.stdout or ''} {r.stderr or ''}".lower()
    return r.returncode == 0 and "scheduled" in said and "no scheduled" not in said


def stop_check(minutes: int, run=subprocess.run, scheduled: str = SCHEDULED) -> tuple[list[str], str]:
    """The ceiling's stop seen scheduled, cancelled, and scheduled again: what failed, in words, and how it was seen
    (systemd's file, else ``shutdown --show``)."""
    how = scheduled if os.path.exists(scheduled) else ("`shutdown --show`" if shown(run) else None)
    if how is None:
        return [f"the ceiling's stop isn't scheduled: {scheduled} is missing and `shutdown --show` doesn't show it"], ""
    seen = (lambda: os.path.exists(scheduled)) if how == scheduled else (lambda: shown(run))
    bad = []
    run(["sudo", "shutdown", "-c"], capture_output=True, timeout=60)
    if seen():
        bad.append(f"`sudo shutdown -c` didn't cancel the stop ({how} still shows it)")
    run(["sudo", "shutdown", "-h", f"+{int(minutes)}"], capture_output=True, timeout=60)
    if not seen():
        bad.append(f"the ceiling's stop could not be scheduled again (+{int(minutes)}; {how} doesn't show it)")
    return bad, how


def self_check(ctx, run=subprocess.run, scheduled: str = SCHEDULED) -> None:
    bad, nonce, how = [], f"{os.getpid()}-{time.time():.6f}", ""
    if dry(ctx.smoke):
        P.say(ctx, "self-check: the smoke skips sudo and the stop")
    elif not sudo_ok(run):
        bad.append("sudo asks for a password: the box can't stop itself")
    else:
        failed, how = stop_check(ctx.clock.os_stop_minutes(), run, scheduled)
        bad += failed
    d = os.path.join(ctx.work, "_self_check")
    os.makedirs(d, exist_ok=True)
    put, got, rel = os.path.join(d, "put.txt"), os.path.join(d, "got.txt"), f"checks/self_{nonce}.txt"
    try:
        open(put, "w", encoding="utf-8").write(nonce)
        ctx.remote.put(put, rel)
        ctx.remote.get(rel, got)
        if open(got, encoding="utf-8").read() != nonce:
            bad.append(f"the object read back from {rel} differs from the one put")
    except Exception as e:                           # noqa: BLE001 -- in words
        bad.append(f"a small object put under the prefix and read back: {e}")
    try:
        with STATE_LOCK:
            ctx.state["self_check"] = {"nonce": nonce, "at": time.strftime("%F %T")}
        write_state(ctx.remote, ctx.work, ctx.state)
        if (read_state(ctx.remote, os.path.join(d, "state")).get("self_check") or {}).get("nonce") != nonce:
            bad.append("the state read back from the remote is not the one written")
    except Exception as e:                           # noqa: BLE001
        bad.append(f"the state written and read back: {e}")
    if bad:
        raise SystemExit("the self-check failed; nothing runs on this box:\n  - " + "\n  - ".join(bad))
    P.say(ctx, "self-check: " + ("the remote and the state" if dry(ctx.smoke) else
                                 f"sudo, the stop scheduled, cancelled and again (seen by {how}), the remote and the "
                                 f"state") + " pass")


def wait_after(ctx, name: str) -> None:
    """``--until``: the box waits for the next line, capped, then stops; the record is on the remote first. A plan with
    ``hold`` (Nick, 2026-12-31: "do not kill the machine hold on to it") waits to the ceiling's own stop."""
    cap = ctx.clock.os_stop_minutes() if ctx.plan.get("hold") else int(ctx.plan.get("until_wait_min", 30))
    minutes = max(1, min(cap, ctx.clock.os_stop_minutes()))
    cmd = K.schedule_os_stop(minutes, dry=dry(ctx.smoke))
    with STATE_LOCK:
        ctx.state["waiting"] = {"after": name, "minutes": minutes, "since": time.strftime("%F %T"),
                                "deadline": time.time() + 60 * minutes, "stop": " ".join(cmd)}
    ctx.clock.tick()
    write_state(ctx.remote, ctx.work, ctx.state)
    for f in sorted(os.listdir(ctx.logs)):
        ctx.remote.put(os.path.join(ctx.logs, f), f"logs/{f}")
    P.say(ctx, f"stopped after {name} (--until): the box waits {minutes} minutes for the next line, then stops "
               f"({' '.join(cmd)}); the same line without --until goes on")


def waited(state: dict, now: float | None = None) -> str | None:
    """At the start: the last ``--until``'s wait, cleared. Past its cap it becomes an end in ``state['ends']``."""
    w = state.pop("waiting", None)
    if not w:
        return None
    if (now or time.time()) <= w["deadline"]:
        return f"the next line came within the wait after {w['after']}"
    rec = {"phase": w["after"], "why": f"--until {w['after']}: no next line within {w['minutes']} minutes; the box "
                                       f"stopped", "at": time.strftime("%F %T", time.localtime(w["deadline"])),
           "stop": w["stop"]}
    state["ends"] = (state.get("ends") or [])[-19:] + [rec]
    return f"the last box waited after {w['after']} and stopped: no next line within {w['minutes']} minutes"


#: the pair's arms a ruling ended short of their steps, by the step their run reaches (Cowork 2026-12-31 10:20)
PAIR_END = {"separate": 1000}


def pair_ended(ctx, pr: dict, arm: str) -> bool:
    """Whether ``arm`` is done by ``PAIR_END``: its newest slot on the remote at that step (recorded in the pair)."""
    end = PAIR_END.get(arm)
    up = ((ctx.state.get("last_step_uploaded") or {}).get(arm) or {}).get("step", -1)
    if end is None or up < end:
        return False
    with STATE_LOCK:
        pr.setdefault("ended", {})[arm] = {"step": up, "end": end, "why": "Cowork 2026-12-31 10:20: the separate arm to 1,000",
                                           "at": time.strftime("%F %T")}
        pr.setdefault("done", []).append(arm)
    write_state(ctx.remote, ctx.work, ctx.state)
    P.say(ctx, f"pair: {arm} ended at its slot of step {up} (the ruling's {end}); not resumed")
    return True
