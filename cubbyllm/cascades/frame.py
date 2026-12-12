"""cubbyllm/cascades/frame.py -- the store's events as happenings in memory, and the exact search for what follows
(order 0134, step 1).

``Frame(rows)`` takes ``EventStore.rows`` (events reported before a time, dated, placed):

- **Happenings:** GDELT codes one happening many times (one row per article, per 15-minute file). Rows that agree on
  the kind, the day, the place (0.1 degree, its country and region) and the actors are one happening: the earliest
  report, the union of hosts. Rows that differ in anything a pattern reads stay apart, so a row reported later can
  never change whether an earlier happening matches (no look-ahead through the merge).
- **Indexes:** the happenings by kind level (``cameo:14``, ``cameo:145``, ...), sorted by day, so the events of a kind
  in a span of days are one slice.

``outcome(i, link, shift=0)`` is the symbolic check run over every candidate: B's pattern, 1 <= lag <= L counted from
A's day minus ``shift``, within D km of A's place, the relation held. It returns the earliest report time among the
B events that qualify (so "did B follow, as known before month M" is ``earliest < M``), the smallest lag and its
distance. ``shift > 0`` is a control window: the same place, ``shift`` days earlier (``record`` and ``mine`` read
B's base rate in A's place and season from them). ``covered(a, shift)``: a window that starts before the data does
(``first_day``: the source's first day, GDELT 2.0's 2015-02-18) is no window at all, never a window without B.

Wired: STANDALONE (``mine``, ``record``).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .link import Link, matches, related
from .places import R_KM, xyz_km

__wiring__ = "STANDALONE"

NEVER = np.iinfo(np.int64).max


@dataclass
class Happening:
    idx: int
    id: str
    levels: tuple
    day: int
    reported: int
    lat: float
    lon: float
    country: str
    region: str
    n_sources: int
    actor_tokens: frozenset
    actor_codes: frozenset
    hosts: frozenset


def _actors(text: str) -> tuple[frozenset, frozenset]:
    toks, codes = set(), set()
    for a in (text or "").split(";"):
        if not a:
            continue
        group, country, code = (a.split("|") + ["", "", ""])[:3]
        toks.update(x for x in (group, country, code) if x)
        if code:
            codes.add(code)
    return frozenset(toks), frozenset(codes)


def collapse(rows) -> list[Happening]:
    groups: dict[tuple, dict] = {}
    for (rid, scheme, code, base, root, day, reported, lat, lon, country, region, n_src, actors, hosts) in rows:
        key = (scheme, code, day, round(lat, 1), round(lon, 1), country or "", region or "", actors or "")
        g = groups.get(key)
        toks, codes = _actors(actors)
        hs = frozenset(h for h in (hosts or "").split("|") if h)
        if g is None:
            levels = tuple(dict.fromkeys(f"{scheme}:{c}" for c in (code, base, root) if c))
            groups[key] = dict(id=rid, levels=levels, day=day, reported=reported, lat=lat, lon=lon,
                               country=country or "", region=region or "", n_sources=n_src or 0,
                               actor_tokens=toks, actor_codes=codes, hosts=hs)
        else:
            if reported < g["reported"]:
                g["id"], g["reported"], g["lat"], g["lon"] = rid, reported, lat, lon
            g["n_sources"] = max(g["n_sources"], n_src or 0)
            g["hosts"] |= hs
    out = sorted(groups.values(), key=lambda g: (g["day"], g["id"]))
    return [Happening(idx=i, **g) for i, g in enumerate(out)]


class Frame:
    def __init__(self, rows, first_day: int | None = None) -> None:
        self.h = collapse(rows)
        n = len(self.h)
        self.first_day = first_day if first_day is not None else (min(x.day for x in self.h) if self.h else 0)
        self.day = np.array([x.day for x in self.h], dtype=np.int64)
        self.reported = np.array([x.reported for x in self.h], dtype=np.int64)
        self.xyz = np.array([xyz_km(x.lat, x.lon) for x in self.h], dtype=np.float64).reshape(n, 3)
        self.by_level: dict[str, np.ndarray] = {}
        tmp: dict[str, list[int]] = {}
        for x in self.h:
            for lv in x.levels:
                tmp.setdefault(lv, []).append(x.idx)
        for lv, ix in tmp.items():                       # happenings are in day order, so each list is too
            self.by_level[lv] = np.array(ix, dtype=np.int64)

    def __len__(self) -> int:
        return len(self.h)

    def of(self, pattern) -> np.ndarray:
        """The happenings that match a pattern, in day order."""
        ix = np.unique(np.concatenate([self.by_level.get(k, np.zeros(0, np.int64)) for k in pattern.kinds]))
        return np.array([i for i in ix if matches(self.h[i], pattern)], dtype=np.int64)

    def window(self, kinds, d_lo: int, d_hi: int) -> np.ndarray:
        """Happenings of any of the kinds on days d_lo..d_hi (both included)."""
        out = []
        for k in kinds:
            ix = self.by_level.get(k)
            if ix is None or not len(ix):
                continue
            days = self.day[ix]
            out.append(ix[np.searchsorted(days, d_lo, "left"):np.searchsorted(days, d_hi, "right")])
        return np.unique(np.concatenate(out)) if out else np.zeros(0, np.int64)

    def covered(self, a: Happening, shift: int) -> bool:
        return a.day - shift + 1 >= self.first_day

    def km_from(self, a: Happening, js: np.ndarray) -> np.ndarray:
        chord = np.linalg.norm(self.xyz[js] - np.array(xyz_km(a.lat, a.lon)), axis=1)
        return 2 * R_KM * np.arcsin(np.clip(chord / (2 * R_KM), 0.0, 1.0))

    def outcome(self, a: Happening, link: Link, shift: int = 0, before: int | None = None) -> tuple[int, int, float]:
        """(earliest report time of a qualifying B or NEVER, smallest lag or 0, its km or nan). ``a`` may come from
        another frame (a month's firing scored against what was known before it); ``before`` keeps only the B events
        reported before that time."""
        start = a.day - shift
        js = self.window(link.b.kinds, start + 1, start + link.lag)
        if before is not None and len(js):
            js = js[self.reported[js] < before]
        js = np.array([j for j in js if self.h[j].id != a.id and matches(self.h[j], link.b)
                       and related(a, self.h[j], link.rel)], dtype=np.int64)
        if not len(js):
            return NEVER, 0, math.nan
        d = self.km_from(a, js)
        ok = np.ones(len(js), bool) if link.km is None else d <= link.km
        if not ok.any():
            return NEVER, 0, math.nan
        js, d = js[ok], d[ok]
        lags = self.day[js] - start
        k = int(np.argmin(lags))
        return int(self.reported[js].min()), int(lags[k]), float(d[k])
