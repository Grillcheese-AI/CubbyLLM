"""cubbyllm/ops/decode_stop.py -- order 0132: a decode that ends at a token when its thread asks it to.

``with stop_when(check):`` makes every decode on this thread inside the block (``grilly_seats.generate``) end at its next
token once ``check()`` is true: a streamer reads the check after each token and raises ``Stopped``. grilly2 restores its
modules in its own ``finally``, and the call's cache is its own, so nothing is left half-changed. Outside a block,
``wrap`` returns the streamer it was given (None stays None: the decode's call is the one before, word for word).

Wired: WIRED (``grilly_seats.generate`` wraps; ``reasoning/naps.py`` sets the check for a nap's thread).
"""
from __future__ import annotations

import threading
from contextlib import contextmanager

__wiring__ = "WIRED"


class Stopped(RuntimeError):
    """A decode ended at a token because its thread's stop check fired (order 0132: a turn stopped a nap)."""


_STOP = threading.local()


@contextmanager
def stop_when(check):
    """Order 0132: every decode on this thread inside the block ends at its next token once ``check()`` is true
    (``Stopped`` is raised; grilly2 restores its modules and the call's cache is its own). Outside, nothing changes."""
    old = getattr(_STOP, "check", None)
    _STOP.check = check
    try:
        yield
    finally:
        _STOP.check = old


class _Stopper:
    """A streamer that reads the thread's stop check after each token (and hands the token on to ``inner``)."""

    def __init__(self, check, inner=None) -> None:
        self.check, self.inner = check, inner

    def put(self, value) -> None:
        if self.inner is not None:
            self.inner.put(value)
        if self.check():
            raise Stopped("the decode was stopped")

    def end(self) -> None:
        if self.inner is not None:
            self.inner.end()


def wrap(streamer):
    """The streamer this thread's decode gets: a stopping one inside ``stop_when``, else ``streamer`` itself."""
    check = getattr(_STOP, "check", None)
    return streamer if check is None else _Stopper(check, streamer)
