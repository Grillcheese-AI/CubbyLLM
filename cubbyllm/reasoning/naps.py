"""cubbyllm/reasoning/naps.py -- order 0132 step 1: downtime (``CB_NAPS=1``; off by default, and off nothing here runs).

- **A nap** starts when no turn has come for ``CB_NAP_IDLE`` minutes (default 10) and no other job holds the card's lock
  (`card_lock`). It takes the lock as ``nap``, runs its work one step at a time, and releases the lock when the work
  ends or a turn stops it.
- **Stopping:** every turn calls ``touch()`` as it starts. That raises the running nap's stop flag. The nap stops before
  its next step, and a decode in flight on the nap's thread ends at its next token (``ops.decode_stop.stop_when``
  reads ``stopping()``), so a turn waits at most for one token on the card. The turn itself runs as if no nap were
  there.
- **The work** is the caller's: a function returning the nap's steps (callables), each one attempt at most. Step 2's
  practice fills it; with none, a nap has nothing to do and ends at once.
- **The night:** ``CB_NIGHT_AT=HH:MM`` (local time) runs the night's job once a day, at or after that time, under the
  lock (holder ``night``). When another job holds the card, it tries again at the next poll; after
  ``NIGHT_WAIT_S`` it is skipped for that day, and the log says so. A turn does not stop the night; its job is
  ``sleep.py``'s cycle (and the next-generation swap, which keeps its own gate).

Each nap and night leaves a line in ``log`` (start, end, steps, how it ended, never a question or an answer).

Wired: WIRED (`cubby_serve` starts a ``Napper`` when ``on()``, and each board or chat turn calls ``touch``).
"""
from __future__ import annotations

import contextlib
import os
import threading
import time
from datetime import datetime

from .. import card_lock

__wiring__ = "WIRED"

POLL_S = 5.0
NIGHT_WAIT_S = 3600.0
_STOPPING = threading.local()


def on() -> bool:
    return os.environ.get("CB_NAPS") == "1"


def idle_s() -> float:
    try:
        return max(0.0, float(os.environ.get("CB_NAP_IDLE") or 10.0)) * 60.0
    except ValueError:
        return 600.0


def night_at() -> tuple[int, int] | None:
    v = (os.environ.get("CB_NIGHT_AT") or "").strip()
    try:
        h, m = (int(x) for x in v.split(":"))
        return (h, m) if 0 <= h < 24 and 0 <= m < 60 else None
    except ValueError:
        return None


def stopping() -> bool:
    """True inside a nap's step once a turn has asked it to stop (a decode loop may end early on it)."""
    ev = getattr(_STOPPING, "event", None)
    return bool(ev is not None and ev.is_set())


def _decodes_stop():
    """A decode on this thread ends at its next token once ``stopping()`` (grilly2's seats); nothing without them."""
    try:
        from ..ops.decode_stop import stop_when
    except ImportError:
        return contextlib.nullcontext()
    return stop_when(stopping)


class Napper:
    def __init__(self, work=None, night=None, *, idle: float | None = None, at: tuple[int, int] | None = None,
                 lock=None, clock=time.monotonic, wall=datetime.now, poll_s: float = POLL_S, guard=None) -> None:
        self.work, self.night = work, night
        # guard() -> a context held around each step and each advance of the work (order 0172: the server's turn
        # lock with sessions, so a practice step's per-call records never reach a session's turn); none: nothing held
        self.guard = guard or contextlib.nullcontext
        self.idle = idle_s() if idle is None else float(idle)
        self.at = night_at() if at is None else at
        self.lock, self.clock, self.wall, self.poll_s = lock, clock, wall, poll_s
        self.last = clock()
        self.turns = 0                               # touch() counts, so a turn between the idle check and the nap counts
        self.napping = False
        self.nights: set[str] = set()                # the dates whose night ran or was skipped
        self._night_since: float | None = None
        self._stop = threading.Event()
        self._halt = threading.Event()
        self._thread: threading.Thread | None = None
        self.log: list[dict] = []

    # -- turns -----------------------------------------------------------------------------------------------------
    def touch(self) -> None:
        """A turn starts: the idle clock restarts, and a running nap stops before its next step."""
        self.last = self.clock()
        self.turns += 1
        self._stop.set()

    # -- one check ---------------------------------------------------------------------------------------------------
    def poll(self) -> str | None:
        """One check: runs the night when it is due, else a nap when the idle time is up; -> what ran, or None."""
        if self._night_due():
            return "night" if self._run_night() else None
        seen = self.turns
        if self.work is not None and self.clock() - self.last >= self.idle:
            return "nap" if self.nap(seen) else None
        return None

    def _night_due(self) -> bool:
        if self.at is None or self.night is None:
            return False
        now = self.wall()
        return now.strftime("%Y-%m-%d") not in self.nights and (now.hour, now.minute) >= self.at

    def _run_night(self) -> bool:
        day = self.wall().strftime("%Y-%m-%d")
        if not card_lock.take("night", self.lock):
            self._night_since = self._night_since if self._night_since is not None else self.clock()
            if self.clock() - self._night_since >= NIGHT_WAIT_S:
                self.nights.add(day)
                self.log.append({"kind": "night", "day": day, "ended": "skipped: the card stayed held",
                                 "held_by": (card_lock.held_by(self.lock) or {}).get("holder")})
                self._night_since = None
            return False
        t0, ended = time.time(), "done"
        try:
            self.night()
        except Exception as e:                       # the night's own failure is logged, never raised into the server
            ended = f"failed: {type(e).__name__}"
        finally:
            card_lock.release("night", self.lock)
        self.nights.add(day)
        self._night_since = None
        self.log.append({"kind": "night", "day": day, "start": t0, "end": time.time(), "ended": ended})
        return True

    def nap(self, seen: int | None = None) -> bool:
        """Run one nap now (the idle check is the caller's, made when ``touch`` had counted ``seen`` turns): False when
        the card is held."""
        if not card_lock.take("nap", self.lock):
            return False
        self._stop.clear()
        if seen is not None and self.turns != seen:  # a turn came after the idle check: the nap stops at once
            self._stop.set()
        self.napping, t0, steps, ended = True, time.time(), 0, "done"
        _STOPPING.event = self._stop
        try:
            with _decodes_stop():
                it = iter(self.work() or ())
                while True:
                    with self.guard():
                        try:
                            step = next(it)
                        except StopIteration:
                            break
                        if self._stop.is_set() or self._halt.is_set():
                            ended = "stopped by a turn" if self._stop.is_set() else "halted"
                            break
                        try:
                            step()
                        except Exception as e:       # one failed attempt ends the nap, never the server
                            ended = "stopped by a turn" if self._stop.is_set() else f"failed: {type(e).__name__}"
                            break
                    steps += 1
        finally:
            _STOPPING.event = None
            self.napping = False
            card_lock.release("nap", self.lock)
        self.log.append({"kind": "nap", "start": t0, "end": time.time(), "steps": steps, "ended": ended})
        self.last = self.clock() if ended == "done" else self.last   # a finished nap waits a full idle span again
        return True

    # -- the thread ----------------------------------------------------------------------------------------------------
    def start(self) -> "Napper":
        def loop():
            while not self._halt.wait(self.poll_s):
                try:
                    self.poll()
                except Exception as e:               # never kill the server's thread
                    self.log.append({"kind": "error", "error": type(e).__name__, "at": time.time()})
        self._thread = threading.Thread(target=loop, name="cubby-naps", daemon=True)
        self._thread.start()
        return self

    def halt(self, timeout: float = 5.0) -> None:
        self._halt.set()
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout)
