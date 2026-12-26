"""cubbyllm/card_lock.py -- order 0132 step 1: one lock file for the card, across processes.

The home card is shared: the served brain, a nap, the night and an experiment each want it. `emit.base.GPU_LOCK` keeps
two decodes of one process apart; this file keeps jobs of different processes apart. A job takes the lock before it
starts on the card and releases it after (``hold``); a nap or the night that finds the lock held does not start.

The lock is a file created exclusively at ``$CUBBY_CARD_LOCK``, else ``$CUBBY_DATA/card.lock``. It holds the holder's
name, process id and start time (JSON). A lock whose process is gone is stale and is taken over (its holder died
without releasing); it is set aside under its own name (``stale_name``), never over an earlier one. Liveness is read with psutil when present (never ``os.kill``, which ends a process on Windows);
without psutil a lock is never judged stale.

This never preempts a job: a holder keeps the card until it releases it. A nap that holds the lock is stopped by a turn
through its own stop flag (`reasoning/naps.py`), not here.

``pause_path`` (2026-12-26): ``PAUSE-CARD``, Nick taking the card back, lives at the root of master's checkout. A job run
from a worktree reads it there, not at the worktree's own root (where it would never be).

Wired: WIRED (`reasoning/naps.py` takes it for a nap and the night; experiments take it with ``hold``).
"""
from __future__ import annotations

import contextlib
import json
import os
import pathlib
import time

__wiring__ = "WIRED"


def path() -> pathlib.Path:
    from .local_paths import data_dir, value
    got = value("CUBBY_CARD_LOCK")
    return pathlib.Path(got) if got else data_dir("card.lock")


def pause_path(root: "str | pathlib.Path | None" = None) -> pathlib.Path:
    """``PAUSE-CARD`` at the root of master's checkout, from master or from a ``git worktree`` of it: a worktree's
    ``.git`` is a file, ``gitdir: <master>/.git/worktrees/<name>``. ``root``: the checkout (default: this package's)."""
    root = pathlib.Path(root) if root is not None else pathlib.Path(__file__).resolve().parents[1]
    git = root / ".git"
    if git.is_file():
        text = git.read_text(encoding="utf-8", errors="replace").strip()
        if text.startswith("gitdir:"):
            gd = pathlib.Path(text.split(":", 1)[1].strip())
            gd = gd if gd.is_absolute() else (root / gd).resolve()
            if gd.parent.name == "worktrees" and gd.parent.parent.name == ".git":
                root = gd.parent.parent.parent
    return root / "PAUSE-CARD"


def _alive(pid: int) -> bool:
    try:
        import psutil
    except ImportError:                              # cannot tell: never stale
        return True
    try:
        return psutil.pid_exists(int(pid)) and psutil.Process(int(pid)).status() != psutil.STATUS_ZOMBIE
    except Exception:
        return False


def held_by(where: pathlib.Path | None = None) -> dict | None:
    """The live holder ({"holder", "pid", "since"}), or None when the card is free (no file, an unreadable file, or a
    holder whose process is gone)."""
    p = where or path()
    try:
        got = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) and _alive(got.get("pid", -1)) else None


def stale_name(p: pathlib.Path) -> pathlib.Path:
    """Where a stale lock is set aside: ``card.lock.stale_<session>_<order>_<date>`` from its own holder and start
    (Cowork, 2026-12-26: "code-c: 0150 loop wrongs" started on the 26th is ``card.lock.stale_code-c_0150_2026-12-26``),
    with ``_2``, ``_3``... when that name is taken. Never the plain ``card.lock.stale``, which an older one may hold."""
    import re
    try:
        got = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        got = {}
    holder = str(got.get("holder") or "unknown") if isinstance(got, dict) else "unknown"
    who = re.sub(r"[^\w.-]+", "-", holder.split(":", 1)[0].strip()).strip("-") or "unknown"
    order = re.search(r"\b(\d{4})\b", holder)
    since = got.get("since") if isinstance(got, dict) else None
    day = time.strftime("%Y-%m-%d", time.localtime(since if isinstance(since, (int, float)) else time.time()))
    base = f"{p.name}.stale_{who}" + (f"_{order.group(1)}" if order else "") + f"_{day}"
    out, n = p.with_name(base), 1
    while out.exists():
        n += 1
        out = p.with_name(f"{base}_{n}")
    return out


def take(holder: str, where: pathlib.Path | None = None) -> bool:
    """Take the card for ``holder``; False when another live job holds it. A stale lock is moved aside and taken."""
    p = where or path()
    p.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps({"holder": holder, "pid": os.getpid(), "since": time.time()})
    for _ in range(2):
        try:
            fd = os.open(str(p), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if held_by(p) is not None:
                return False
            try:                                    # stale: its process is gone; set it aside, then try once more
                os.rename(p, stale_name(p))         # rename, not replace: an earlier stale lock is never overwritten
            except OSError:
                return False
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        return True
    return False


def release(holder: str, where: pathlib.Path | None = None) -> bool:
    """Release the card if this process holds it for ``holder``; False (and nothing touched) otherwise."""
    p = where or path()
    try:
        got = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if got.get("pid") != os.getpid() or got.get("holder") != holder:
        return False
    try:
        os.replace(p, p.with_name(p.name + ".released"))   # moved aside, not deleted
    except OSError:
        return False
    return True


@contextlib.contextmanager
def hold(holder: str, where: pathlib.Path | None = None):
    """``with hold("exp_0130"):`` -- the card for the block; raises ``RuntimeError`` naming the holder when it is held."""
    if not take(holder, where):
        raise RuntimeError(f"the card is held by {held_by(where)}")
    try:
        yield
    finally:
        release(holder, where)
