"""kit_0144_next -- a held box's next line, read from its session's remote (order 0161; Nick, 2026-12-31: "do not
kill the machine hold on to it"; the design, Code A 05:13, read by Cowork 05:21).

A session whose plan has ``hold`` does not exit after its ``--until``, or after an end: it waits (``wait``), reading
``next/line.json`` on the remote every ``POLL_S`` seconds until the ceiling's stop is ``END_MIN`` minutes off. The
OS stop at the ceiling is already scheduled (``kit_0144.ended``, ``kit_0144_stop.wait_after``), so a wait that
takes nothing ends with the box. A line is read only here, never while a phase runs, and each one only once.

What a line may say, checked on the box (``check``), whatever the launcher checked: ``nonce`` (1-64 of
``[A-Za-z0-9_.:-]``), ``commit`` (12 hex digits), ``argv`` (exactly ``["--until", <one of ALLOWED_UNTIL>]``), and
``by`` / ``at`` (kept, not used), and ``ceiling_usd``, optional (Nick, 2026-12-31: "let the machine run until im back"):
the session's new ceiling, a number above what the session has spent and at most ``MAX_CEILING_USD``. A line with a
ceiling whose ``--until`` names a phase already done only moves the ceiling: the OS stop is armed again from it and
the box goes on waiting, running nothing. Any other key refuses the line. Nothing in a line is run, or read as a path.

What the box takes (``take``): only ``code/code-<commit>.tar.gz`` from its own session's remote, whose ``.sha256``
file names the archive's own sha256 and whose ``git archive`` header names the commit. It is unpacked with
tarfile's ``data`` filter (no absolute path, no ``..``, no link out) into a new folder beside the first code. If that
commit's ``gpu_pip`` differs from the running code's, every line must be pinned and the Python a venv, and each line
is installed alone. Then the line goes in the state (``next``), and the kit runs again from the new code with the
same ``--plan``, ``--work`` and ``--remote`` and the line's argv (``os.execv``, after a ``chdir``). The session's plan
and clock are the state's: only a line's ``ceiling_usd`` moves the ceiling, written into the state's plan before the
kit runs again (each change kept in ``state['ceilings']``), so the clock and the OS stop are the new ceiling's. A line
refused for any reason is recorded in the state with why, and the box goes on waiting.

Wired: WIRED (``kit_0144.main``).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tarfile
import time

from pod_phases import say
from pod_remote import STATE_LOCK, sha256, write_state

__wiring__ = "WIRED"

LINE = "next/line.json"
POLL_S = 60.0
END_MIN = 3                                          # the wait ends this close to the ceiling's stop
ALLOWED_UNTIL = ("build", "fetch", "kernels", "rate", "flex", "pair", "trunk_step", "trunk", "qfhrr", "facts")   # not self, not done
MAX_CEILING_USD = 330.0                  # Nick, 2026-12-31: the g6e until he is back, Monday or Tuesday ($330 to Wednesday 10:00)
AGAIN = ("self", "build", "fetch")      # the phases a kit runs again on every start; any other done phase it skips
KEYS = {"nonce", "commit", "argv", "by", "at", "ceiling_usd"}
NONCE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
COMMIT = re.compile(r"^[0-9a-f]{12}$")
PINNED = re.compile(r"^[A-Za-z0-9_.-]+==[0-9][A-Za-z0-9_.+!-]*( --index-url https://download\.pytorch\.org/whl/[a-z0-9]+)?$")
KIT = "validation/pod/kit_0144.py"
BLOCKS = "validation/pod/launch_0161/blocks.json"
CODE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # the running code's root


class Refused(Exception):
    """A line the box does not take; the words go in the state."""


def held(ctx) -> bool:
    return bool((getattr(ctx, "plan", None) or {}).get("hold"))


def waits(ctx, a, rc: int) -> bool:
    """Whether the kit waits for a line: a held session, not the smoke, after its ``--until`` (0) or an end (3).
    A session that ran to ``done`` has run its stop command; one at its clock's end (4) is stopping."""
    return held(ctx) and not a.smoke and (rc == 3 or (rc == 0 and bool(a.until)))


def check(line) -> tuple[str, list[str]]:
    """(commit, argv) of a well-formed line, else ``Refused``."""
    if not isinstance(line, dict):
        raise Refused("the line is not a JSON object")
    if set(line) - KEYS:
        raise Refused(f"the line has keys the box does not take: {sorted(set(line) - KEYS)}")
    if not isinstance(line.get("nonce"), str) or not NONCE.match(line["nonce"]):
        raise Refused("the line's nonce is not 1-64 of [A-Za-z0-9_.:-]")
    if not isinstance(line.get("commit"), str) or not COMMIT.match(line["commit"]):
        raise Refused("the line's commit is not 12 hex digits")
    argv = line.get("argv")
    if not (isinstance(argv, list) and len(argv) == 2 and argv[0] == "--until" and argv[1] in ALLOWED_UNTIL):
        raise Refused(f"the line's argv is not ['--until', one of {list(ALLOWED_UNTIL)}]")
    c = line.get("ceiling_usd")
    if c is not None and not (isinstance(c, (int, float)) and not isinstance(c, bool) and 0 < c <= MAX_CEILING_USD):
        raise Refused(f"the line's ceiling_usd is not a number in (0, {MAX_CEILING_USD:g}]")
    return line["commit"], list(argv)


def raise_ceiling(ctx, line: dict) -> None:
    """A line's ``ceiling_usd`` into the state's plan, kept in ``state['ceilings']``; refused at or under what is spent."""
    c = line.get("ceiling_usd")
    if c is None:
        return
    plan = ctx.state["plan"]
    spent = ctx.clock.used_h() * float(plan["usd_per_hour"])
    if float(c) <= spent + float(plan.get("reserve_h", 0.5)) * float(plan["usd_per_hour"]):
        raise Refused(f"ceiling_usd {c:g} is not above the ${spent:.2f} spent and the reserve")
    with STATE_LOCK:
        ctx.state.setdefault("ceilings", []).append({"from": plan["session_ceiling_usd"], "to": float(c), "nonce": line["nonce"],
                                                     "by": line.get("by"), "at": time.strftime("%F %T")})
        plan["session_ceiling_usd"] = float(c)
        ctx.state.setdefault("clock", {})["ceiling_usd"] = float(c)       # the clock's hours (Clock.hours reads it)


def ceiling_only(ctx, line: dict) -> bool:
    """A line that only moves the ceiling: ``ceiling_usd`` with ``--until`` a phase done (and not run again)."""
    commit, argv = check(line)
    return (line.get("ceiling_usd") is not None and argv[1] not in AGAIN
            and argv[1] in (ctx.state.get("done") or []))


def rearm(ctx, run=subprocess.run) -> int:
    """The OS stop from the ceiling now in the state, replacing the wait's (``shutdown -h`` again replaces it)."""
    minutes = ctx.clock.os_stop_minutes()
    if not getattr(ctx, "smoke", False):
        run(["sudo", "shutdown", "-h", f"+{minutes}"], check=True, timeout=60)
    with STATE_LOCK:
        w = ctx.state.get("waiting")
        if isinstance(w, dict):
            w.update(minutes=minutes, deadline=time.time() + 60 * minutes, stop=f"sudo shutdown -h +{minutes}")
    return minutes


def unpack(archive: str, commit: str, dest: str) -> None:
    """The archive into ``dest``: its ``git archive`` commit checked, then tarfile's ``data`` filter."""
    try:
        with tarfile.open(archive, "r:gz") as t:
            named = (t.pax_headers or {}).get("comment", "")
            if not named.startswith(commit):
                raise Refused(f"the archive is commit {named[:12] or 'unnamed'}, the line names {commit}")
            t.extractall(dest, filter="data")
    except (tarfile.TarError, OSError) as e:
        raise Refused(f"the archive could not be unpacked safely: {e}") from e


def gpu_pip(root: str) -> list[str]:
    try:
        return list(json.load(open(os.path.join(root, BLOCKS), encoding="utf-8")).get("gpu_pip") or [])
    except (OSError, ValueError):
        return []


def install(lines: list[str], pip=None) -> None:
    """A changed ``gpu_pip``: every line pinned, into this venv, one line at a time."""
    bad = [x for x in lines if not PINNED.match(x)]
    if bad:
        raise Refused(f"the new code's gpu_pip has lines not pinned: {bad}")
    if sys.prefix == sys.base_prefix:
        raise Refused("the box's Python is not a venv: a changed gpu_pip is not installed into it")
    for x in lines:
        try:
            (pip or _pip)(x.split())
        except Exception as e:                       # noqa: BLE001 -- said; the venv may hold a part of the list
            raise Refused(f"pip install {x} failed ({e}); the venv may hold a part of the new list") from e


def _pip(args: list[str]) -> None:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *args], check=True, timeout=1800)


def take(ctx, a, line, n: int, pip=None) -> tuple[list[str], str]:
    """(argv, root) of a line taken: the archive fetched from this session's code/, checked, unpacked; else Refused."""
    commit, argv = check(line)
    if argv[1] not in AGAIN and argv[1] in (ctx.state.get("done") or []):   # skipped, the kit would run on past it
        raise Refused(f"--until {argv[1]} is done in this session: the kit would run on past it")
    rel = f"code/code-{commit}.tar.gz"
    if not (ctx.remote.exists(rel) and ctx.remote.exists(rel + ".sha256")):
        raise Refused(f"{rel} and its .sha256 are not staged under this session's code/")
    d = os.path.join(ctx.work, "next")
    os.makedirs(d, exist_ok=True)
    archive = ctx.remote.get(rel, os.path.join(d, os.path.basename(rel)))
    want = (open(ctx.remote.get(rel + ".sha256", archive + ".sha256"), encoding="utf-8").read().split() or [""])[0]
    got = sha256(archive)
    if got != want.lower():
        raise Refused(f"the archive's sha256 is {got[:16]}.., its .sha256 file says {want[:16]}..")
    root = os.path.join(os.path.dirname(os.path.abspath(ctx.work)), f"CubbyLLM-{commit}-{n}")
    unpack(archive, commit, root)
    for need in (KIT, a.plan):
        if not os.path.isfile(os.path.join(root, need)):
            raise Refused(f"the new code has no {need}")
    new, old = gpu_pip(root), gpu_pip(CODE)
    if new != old:
        install(new, pip)
    return argv, root


def _exec(root: str, argv: list[str]) -> None:
    os.chdir(root)
    os.execv(argv[0], argv)


def read_line(remote, local_dir: str):
    """(key, line) of the line on the remote, or None. The key is the nonce, or the bytes' sha256 for a bad line."""
    if not remote.exists(LINE):
        return None
    raw = open(remote.get(LINE, os.path.join(local_dir, "line.json")), "rb").read()
    try:
        line = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        line = None
    nonce = line.get("nonce") if isinstance(line, dict) else None
    key = nonce if isinstance(nonce, str) and NONCE.match(nonce) else "sha:" + hashlib.sha256(raw).hexdigest()[:16]
    return key, line


def record(ctx, key: str, **what) -> None:
    with STATE_LOCK:
        nx = ctx.state.setdefault("next", {})
        nx["seen"] = (nx.get("seen") or [])[-49:] + [key]
        nx["last"] = dict(key=key, at=time.strftime("%F %T"), **what)
    ctx.clock.tick()
    write_state(ctx.remote, ctx.work, ctx.state)


def wait(ctx, a, exec_fn=None, sleep=time.sleep, poll_s: float = POLL_S, pip=None, stop_run=None) -> str:
    """The held wait: a line taken ends it in ``exec_fn`` (the kit again, from the new code); the ceiling, in "ceiling"."""
    say(ctx, f"held: waiting for a next line at {LINE}, every {poll_s:g} s, until the ceiling's stop")
    d = os.path.join(ctx.work, "next")
    os.makedirs(d, exist_ok=True)
    while ctx.clock.os_stop_minutes() > END_MIN:
        try:
            got = read_line(ctx.remote, d)
        except Exception as e:                       # noqa: BLE001 -- a remote that blinks: said, read again
            got = None
            say(ctx, f"held: the line could not be read ({e}); again in {poll_s:g} s")
        if got and got[0] not in ((ctx.state.get("next") or {}).get("seen") or []):
            key, line = got
            try:
                if ceiling_only(ctx, line):
                    raise_ceiling(ctx, line)
                    minutes = rearm(ctx, **({"run": stop_run} if stop_run else {}))
                    record(ctx, key, ceiling_only=True, ceiling_usd=line["ceiling_usd"], os_stop_min=minutes)
                    say(ctx, f"held: the line {key} moves the ceiling to ${line['ceiling_usd']:g}: the stop in {minutes} min; waiting on")
                    sleep(poll_s)
                    continue
                argv, root = take(ctx, a, line, len((ctx.state.get("next") or {}).get("seen") or []), pip)
                raise_ceiling(ctx, line)
            except Refused as e:
                record(ctx, key, refused=str(e))
                say(ctx, f"held: the line {key} is refused: {e}")
            else:
                cmd = [sys.executable, "-u", KIT, "--plan", a.plan, "--work", a.work, "--remote", a.remote, *argv]
                record(ctx, key, taken=True, commit=line["commit"], argv=argv, root=os.path.basename(root),
                       **({"ceiling_usd": line["ceiling_usd"]} if line.get("ceiling_usd") is not None else {}))
                say(ctx, f"held: the line {key} is taken: commit {line['commit']}, {' '.join(argv)}; the kit again")
                (exec_fn or _exec)(root, cmd)
                return "taken"
        sleep(poll_s)
    say(ctx, "held: the ceiling's stop is near; no line was taken")
    return "ceiling"
