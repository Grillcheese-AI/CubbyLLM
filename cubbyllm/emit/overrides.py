"""cubbyllm/emit/overrides.py -- per-turn generation settings for the Lab (order 0133).

The Lab sends a turn with its own temperature, top-k and new-token caps. They hold for that turn only: they live in a
context variable set around the turn (``scope``), so a board turn served at the same time, on another thread, keeps
its own. ``Cubby450mTrunk.generate`` reads them (``current(role)``); nothing is set, nothing changes.

Settings: ``{"*": {...}, "programs": {...}, "talk": {...}}``; a role's own keys win over ``"*"``.

Wired: WIRED (`emit/seats_450m.py`, `cubby_serve/lab.py`).
"""
from __future__ import annotations

import contextlib
import contextvars

__wiring__ = "WIRED"

_CUR: contextvars.ContextVar = contextvars.ContextVar("cubby_gen_overrides", default=None)
ROLES = ("*", "programs", "talk")
LIMITS = {"temperature": (float, 0.0, 2.0), "top_k": (int, 1, 1000), "max_new_tokens": (int, 1, 4096)}


def clean(settings: dict | None) -> dict:
    """Only the known roles and keys, each cast and checked; a bad value raises ValueError with its name."""
    out: dict = {}
    for role, kv in (settings or {}).items():
        if role not in ROLES:
            raise ValueError(f"unknown role {role!r}; one of {ROLES}")
        got = {}
        for k, v in (kv or {}).items():
            if k not in LIMITS:
                raise ValueError(f"unknown setting {k!r}; one of {sorted(LIMITS)}")
            typ, lo, hi = LIMITS[k]
            x = typ(v)
            if not lo <= x <= hi:
                raise ValueError(f"{role}.{k} = {x} is outside [{lo}, {hi}]")
            got[k] = x
        if got:
            out[role] = got
    return out


def current(role: str) -> dict:
    """The settings for ``role`` in this turn (empty outside a Lab turn)."""
    ov = _CUR.get()
    if not ov:
        return {}
    return {**ov.get("*", {}), **ov.get(role, {})}


@contextlib.contextmanager
def scope(settings: dict | None):
    """Run a turn under ``settings`` (cleaned first); they end with the block."""
    tok = _CUR.set(clean(settings) or None)
    try:
        yield
    finally:
        _CUR.reset(tok)


__all__ = ["clean", "current", "scope"]
