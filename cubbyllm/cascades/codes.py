"""cubbyllm/cascades/codes.py -- block codes for events and patterns (order 0134, step 1): a new event finds the links
it may fire by similarity, then ``link.matches`` checks it symbolically.

- **Block codes** of ``K`` blocks of ``L`` (H-B5's algebra: binding is circular convolution within each block, the
  same math as ``cubbyllm/ops/vsa.py``'s numpy reference; numpy here, so nothing touches the shared card).
- **Atoms** (a kind level, an actor's group, country or code, a place's country or region, a role) are seeded one-hot
  codes, one hot per block (BLAKE2b of the name), so binding by one is a rotation and unbinding is exact.
- **Place and time** are fractional power codes (H-S12 in three dimensions, the place on the sphere in km at
  ``SCALE_KM``; H-K4 in one, the day at ``SCALE_DAYS``), one phase set per block: binding adds coordinates,
  ``S(p + d) = S(p) * S(d)``, and two places' similarity is a kernel of their distance alone.
- **An event's code** is the normalised sum of role-bound fillers: ``kind * level`` for each kind level,
  ``actor * token`` for each actor token, ``where * country`` and ``where * region``, ``place * S(place)``,
  ``time * T(day)``. **A pattern's code** holds its own fillers by role.
- ``fits(code, pattern)``: each of the pattern's fillers reads back from the event's code above ``TAU`` (a filler
  present reads about ``1/sqrt(m)`` for m fillers, an absent one about 0 with a spread of ``1/sqrt(K*L)``). Only
  a fit is checked symbolically, and the symbolic check decides.

Wired: STANDALONE (``LinkIndex``: the links a new event is checked against; step 2's matcher reads it).
"""
from __future__ import annotations

import hashlib

import numpy as np

from cubbyllm.spatial.ssp import _phases

from .link import Link, Pattern, matches
from .places import xyz_km

__wiring__ = "STANDALONE"

K, L = 32, 64
SCALE_KM = 250.0
SCALE_DAYS = 7.0
TAU = 0.12


def atom(name: str) -> np.ndarray:
    h = hashlib.blake2b(f"cascade:{name}".encode("utf-8"), digest_size=64).digest()
    v = np.zeros((K, L), dtype=np.float64)
    v[np.arange(K), [int.from_bytes(h[2 * b:2 * b + 2], "little") % L for b in range(K)]] = 1.0
    return v


ROLES = {r: atom(f"role:{r}") for r in ("kind", "actor", "where", "place", "time")}
_PH3 = np.stack([_phases(L, 3, 3_000 + b) for b in range(K)])          # (K, L/2+1, 3)
_PH1 = np.stack([_phases(L, 1, 1_000 + b) for b in range(K)])          # (K, L/2+1, 1)


def bind(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.fft.irfft(np.fft.rfft(a, axis=-1) * np.fft.rfft(b, axis=-1), n=L, axis=-1)


def unbind(c: np.ndarray, a: np.ndarray) -> np.ndarray:
    return np.fft.irfft(np.fft.rfft(c, axis=-1) * np.conj(np.fft.rfft(a, axis=-1)), n=L, axis=-1)


def unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n == 0, 1.0, n)


def similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.sum(a * b) / K)


def fpe(coords, scale: float, phases: np.ndarray) -> np.ndarray:
    p = np.asarray(coords, dtype=np.float64) / scale
    return unit(np.fft.irfft(np.exp(1j * (phases @ p)), n=L, axis=-1))


def place_code(lat: float, lon: float) -> np.ndarray:
    return fpe(xyz_km(lat, lon), SCALE_KM, _PH3)


def time_code(day: float) -> np.ndarray:
    return fpe([day], SCALE_DAYS, _PH1)


def event_code(h) -> np.ndarray:
    """``h``: a ``frame.Happening`` (levels, actor_tokens, country, region, lat, lon, day)."""
    parts = [bind(ROLES["kind"], atom(lv)) for lv in h.levels]
    parts += [bind(ROLES["actor"], atom(t)) for t in sorted(h.actor_tokens)]
    parts += [bind(ROLES["where"], atom(w)) for w in (h.country, h.region) if w]
    parts += [bind(ROLES["place"], place_code(h.lat, h.lon)), bind(ROLES["time"], time_code(h.day))]
    return unit(np.sum(parts, axis=0))


def reads(code: np.ndarray, role: str, filler: str) -> float:
    return similarity(unbind(code, ROLES[role]), atom(filler))


def fits(code: np.ndarray, pattern: Pattern) -> bool:
    if max(reads(code, "kind", k) for k in pattern.kinds) < TAU:
        return False
    if pattern.actor and reads(code, "actor", pattern.actor) < TAU:
        return False
    return not pattern.place or reads(code, "where", pattern.place) >= TAU


class LinkIndex:
    """The links a new event may fire: those whose A pattern ``fits`` its code, then those it ``matches``."""

    def __init__(self, links: list[Link]) -> None:
        self.links = list(links)

    def candidates(self, h) -> list[Link]:
        code = event_code(h)
        return [l for l in self.links if fits(code, l.a)]

    def fired(self, h) -> list[Link]:
        return [l for l in self.candidates(h) if matches(h, l.a)]
