"""cubbyllm/cascades/frame.py -- the store's happenings in memory as columns, and the exact search for what follows
(order 0134, step 1).

``Frame(rows)`` takes ``EventStore.rows`` (events reported before a time, dated, placed) and merges them into
happenings (``happening.collapse``); ``Frame.from_store`` takes them merged in SQL (``EventStore.happenings``), a
chunk at a time, for a store of GDELT's size (~25M happenings, ~1.3 GB of columns: no Python object a happening).

- **Columns:** day, report time, place (lat/lon and its point on the sphere), the kind, country, region, actors and
  hosts as ids into their lists, the source count, and ``uid`` (GDELT's event id, else a hash of the id). Happenings
  are in day order; ``h[i]`` builds the ``Happening`` a pattern reads.
- **Indexes** (built when first used): by root kind and day, by root kind, country and day, by country and day. The
  happenings of a kind in a span of days, in a country or anywhere, are a few slices.

``outcome(a, link, shift=0)`` is the symbolic check run over every candidate: B's pattern, 1 <= lag <= L counted from
A's day minus ``shift``, within D km of A's place, the relation held. It returns the earliest report time among the
B happenings that qualify (so "did B follow, as known before month M" is ``earliest < M``), the smallest lag and its
distance. ``shift > 0`` is a control window: the same place, ``shift`` days earlier (``record`` and ``mine`` read
B's base rate in A's place and season from them). ``covered(a, shift)``: a window that starts before the data does
(``first_day``: the source's first day, GDELT 2.0's 2015-02-18) is no window at all, never a window without B.

Wired: STANDALONE (``mine``, ``record``).
"""
from __future__ import annotations

import math
from functools import cached_property

import numpy as np

from .happening import Happening, actor_sets, collapse, hosts_text, uid_of
from .places import R_KM, xyz_km

__wiring__ = "STANDALONE"

NEVER = np.iinfo(np.int64).max
CHUNK = 200_000
EMPTY = np.zeros(0, np.int64)
NAMES = ("kind", "country", "region", "actors", "hosts")


class _View:
    def __init__(self, f: "Frame") -> None:
        self.f = f

    def __len__(self) -> int:
        return len(self.f)

    def __getitem__(self, i):
        if isinstance(i, slice):
            return [self.f.happening(j) for j in range(*i.indices(len(self.f)))]
        return self.f.happening(int(i))

    def __iter__(self):
        return (self.f.happening(i) for i in range(len(self.f)))


class Frame:
    def __init__(self, rows=(), first_day: int | None = None, *, collapsed: bool = False) -> None:
        self.vocab: dict[str, dict] = {n: {} for n in NAMES}
        self.names: dict[str, list] = {n: [] for n in NAMES}
        self._ids: dict[int, str] = {}                    # uid -> id, for ids that are not GDELT's
        parts, buf = [], []
        for t in (rows if collapsed else collapse(rows)):
            buf.append(t)
            if len(buf) >= CHUNK:
                parts.append(self._chunk(buf)); buf = []
        if buf or not parts:
            parts.append(self._chunk(buf))
        for k in parts[0]:
            setattr(self, k, np.concatenate([p[k] for p in parts]))
        if len(self.day) and (np.diff(self.day) < 0).any():
            raise ValueError("a frame's happenings come in day order")
        p, l = np.radians(self.lat), np.radians(self.lon)
        self.xyz = (R_KM * np.stack([np.cos(p) * np.cos(l), np.cos(p) * np.sin(l), np.sin(p)], 1)).astype(np.float32)
        self.kinds = self.names["kind"]                                    # (scheme, code, base, root)
        self.levels = [tuple(dict.fromkeys(f"{s}:{c}" for c in (c0, b, r) if c)) for s, c0, b, r in self.kinds]
        self.roots = list(dict.fromkeys(lv[-1] for lv in self.levels))
        kind_root = np.array([self.roots.index(lv[-1]) for lv in self.levels] or [0], dtype=np.int16)
        self.root_id = kind_root[self.kind] if len(self.kind) else np.zeros(0, np.int16)
        self.first_day = first_day if first_day is not None else (int(self.day.min()) if len(self.day) else 0)
        self.u = ((self.uid.astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(11)) / float(1 << 53)
        self._actors: dict[int, tuple] = {}
        self.h = _View(self)

    @classmethod
    def from_store(cls, store, reported_before, min_sources: int = 1, first_day: int | None = None) -> "Frame":
        return cls(store.happenings(reported_before, min_sources), first_day, collapsed=True)

    def _id(self, name: str, key) -> int:
        v = self.vocab[name]
        if key not in v:
            v[key] = len(v); self.names[name].append(key)
        return v[key]

    def _chunk(self, buf: list[tuple]) -> dict:
        n = len(buf)
        col = lambda f, dt: np.fromiter((f(t) for t in buf), dt, n)
        for t in buf:
            if not t[0].startswith("gdelt:"):
                self._ids[uid_of(t[0])] = t[0]
        return {"uid": col(lambda t: uid_of(t[0]), np.int64),
                "kind": col(lambda t: self._id("kind", (t[1], t[2], t[3], t[4])), np.int32),
                "day": col(lambda t: t[5], np.int32), "reported": col(lambda t: t[6], np.int64),
                "lat": col(lambda t: t[7], np.float64), "lon": col(lambda t: t[8], np.float64),
                "country_id": col(lambda t: self._id("country", t[9] or ""), np.int32),
                "region_id": col(lambda t: self._id("region", t[10] or ""), np.int32),
                "n_sources": col(lambda t: t[11] or 0, np.int32),
                "actors_id": col(lambda t: self._id("actors", t[12] or ""), np.int32),
                "hosts_id": col(lambda t: self._id("hosts", hosts_text(t[13])), np.int32)}

    def __len__(self) -> int:
        return len(self.day)

    def happening(self, i: int) -> Happening:
        toks, codes = self.actor_sets(int(self.actors_id[i]))
        uid = int(self.uid[i])
        return Happening(idx=i, id=self._ids.get(uid) or f"gdelt:{uid}", levels=self.levels[self.kind[i]],
                         day=int(self.day[i]), reported=int(self.reported[i]), lat=float(self.lat[i]),
                         lon=float(self.lon[i]), country=self.names["country"][self.country_id[i]],
                         region=self.names["region"][self.region_id[i]], n_sources=int(self.n_sources[i]),
                         actor_tokens=toks, actor_codes=codes,
                         hosts=frozenset(h for h in self.names["hosts"][self.hosts_id[i]].split("|") if h))

    def actor_sets(self, aid: int) -> tuple:
        if aid not in self._actors:
            self._actors[aid] = actor_sets(self.names["actors"][aid])
        return self._actors[aid]

    # -- indexes ---------------------------------------------------------------------------------------------------
    def _index(self, *keys):
        perm = np.lexsort((self.day, *reversed(keys))).astype(np.int64)
        ks = [k[perm] for k in keys]
        change = np.zeros(len(perm), bool)
        if len(perm):
            change[0] = True
            for k in ks:
                change[1:] |= k[1:] != k[:-1]
        starts = np.flatnonzero(change)
        ends = np.append(starts[1:], len(perm))
        seg = {tuple(int(k[s]) for k in ks): (int(s), int(e)) for s, e in zip(starts, ends)}
        return perm, self.day[perm], seg

    @cached_property
    def by_root(self):
        return self._index(self.root_id)

    @cached_property
    def by_root_country(self):
        return self._index(self.root_id, self.country_id)

    @cached_property
    def by_country(self):
        return self._index(self.country_id)

    @staticmethod
    def _slice(index, key: tuple, d_lo: int, d_hi: int) -> np.ndarray:
        perm, days, seg = index
        s, e = seg.get(key, (0, 0))
        d = days[s:e]
        return perm[s + np.searchsorted(d, d_lo, "left"):s + np.searchsorted(d, d_hi, "right")]

    @cached_property
    def _level_kinds(self) -> dict[str, np.ndarray]:
        out: dict[str, list] = {}
        for k, lvs in enumerate(self.levels):
            for lv in lvs:
                out.setdefault(lv, []).append(k)
        return {lv: np.array(ks, dtype=np.int32) for lv, ks in out.items()}

    def _kind_ids(self, kinds) -> np.ndarray:
        got = [self._level_kinds[k] for k in kinds if k in self._level_kinds]
        return np.unique(np.concatenate(got)) if got else np.zeros(0, np.int32)

    def _roots(self, kinds) -> list[int]:
        return sorted({self.roots.index(self.levels[k][-1]) for k in self._kind_ids(kinds)})

    # -- searches --------------------------------------------------------------------------------------------------
    def window(self, kinds, d_lo: int, d_hi: int, country: str | None = None) -> np.ndarray:
        """Happenings of any of the kinds on days d_lo..d_hi (both included), in ``country`` when given."""
        if country is not None and country not in self.vocab["country"]:
            return EMPTY
        cid = self.vocab["country"].get(country)
        parts = [self._slice(self.by_root, (r,), d_lo, d_hi) if country is None else
                 self._slice(self.by_root_country, (r, cid), d_lo, d_hi) for r in self._roots(kinds)]
        js = np.concatenate(parts) if parts else EMPTY
        if not set(kinds) <= set(self.roots):                         # a base kind or a code: keep its own
            js = js[np.isin(self.kind[js], self._kind_ids(kinds))]
        return np.sort(js)

    def in_country(self, country: str, d_lo: int, d_hi: int) -> np.ndarray:
        if country not in self.vocab["country"]:
            return EMPTY
        return np.sort(self._slice(self.by_country, (self.vocab["country"][country],), d_lo, d_hi))

    @cached_property
    def _token_actors(self) -> dict:
        return {}

    def _actors_with(self, token: str, codes_only: bool = False) -> np.ndarray:
        key = (token, codes_only)
        if key not in self._token_actors:
            self._token_actors[key] = np.array([aid for aid in range(len(self.names["actors"]))
                                                if token in self.actor_sets(aid)[1 if codes_only else 0]], np.int32)
        return self._token_actors[key]

    def mask(self, js: np.ndarray, pattern) -> np.ndarray:
        """Which of ``js`` match the pattern (``link.matches``, vectorised)."""
        ok = np.isin(self.kind[js], self._kind_ids(pattern.kinds))
        if pattern.actor:
            ok &= np.isin(self.actors_id[js], self._actors_with(pattern.actor))
        if pattern.place:
            c, r = self.vocab["country"].get(pattern.place, -1), self.vocab["region"].get(pattern.place, -1)
            ok &= (self.country_id[js] == c) | (self.region_id[js] == r)
        return ok

    def related_mask(self, a: Happening, js: np.ndarray, rel) -> np.ndarray:
        """Which of ``js`` hold the relation to ``a`` (``link.related``, vectorised; ``a`` may be another frame's)."""
        ok = np.ones(len(js), bool)
        if rel.same_actors:
            got = [self._actors_with(c, True) for c in a.actor_codes]
            ok &= np.isin(self.actors_id[js], np.concatenate(got)) if got else False
        if rel.same_place == "country":
            ok &= bool(a.country) & (self.country_id[js] == self.vocab["country"].get(a.country, -1))
        if rel.same_place == "region":
            ok &= bool(a.region) & (self.region_id[js] == self.vocab["region"].get(a.region, -1))
        return ok

    def of(self, pattern) -> np.ndarray:
        """The happenings that match a pattern, in day order."""
        js = self.window(pattern.kinds, -(1 << 30), 1 << 30)
        return js[self.mask(js, pattern)]

    def covered(self, a: Happening, shift: int) -> bool:
        return a.day - shift + 1 >= self.first_day

    def km_from(self, a: Happening, js: np.ndarray) -> np.ndarray:
        chord = np.linalg.norm(self.xyz[js].astype(np.float64) - np.array(xyz_km(a.lat, a.lon)), axis=1)
        return 2 * R_KM * np.arcsin(np.clip(chord / (2 * R_KM), 0.0, 1.0))

    def outcome(self, a: Happening, link, shift: int = 0, before: int | None = None) -> tuple[int, int, float]:
        """(earliest report time of a qualifying B or NEVER, smallest lag or 0, its km or nan). ``a`` may come from
        another frame (a month's firing scored against what was known before it); ``before`` keeps only the B
        happenings reported before that time."""
        start = a.day - shift
        country = a.country if link.rel.same_place == "country" else None
        js = self.window(link.b.kinds, start + 1, start + link.lag, country)
        if before is not None and len(js):
            js = js[self.reported[js] < before]
        js = js[self.uid[js] != uid_of(a.id)]
        js = js[self.mask(js, link.b) & self.related_mask(a, js, link.rel)]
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
