"""cubbyllm/cascades/record.py -- every link's record on months it never saw, with no look-ahead (order 0134, step 1;
0026's honesty).

For each month M of the held-out span (2024 and 2025), with ``T`` the month's first instant:

- **The firings** are the happenings that match the link's A pattern and were *reported* in M.
- **The base rate** is B's rate in A's place and season: the same search, from A's place, in control windows that end
  before A's day (``control_shifts``: six weekly windows before A, and A's own window one, two and three years
  earlier), B counted only when reported before T. It pools the control windows of every A happening the link's
  forecast reads and the firing's own, so it rests on as much data as the forecast does (a base rate read from nine
  windows alone is so coarse that a link forecasting "never" would beat it on calibration, not on foresight):
  (k + 1/2) / (n + 1).
- **The link's forecast** for a firing is its rate so far: among A happenings reported before T whose window closed
  before M (A's day + L before M's first day), the share followed by B, B counted only when reported before T;
  shrunk toward the base rate with ``ALPHA`` pseudo-firings (no history: the forecast is the base rate).
- **The outcome** is whether B did follow within L and D (all data): a firing counts once its window has closed
  inside the data (``last_day``).

GDELT's patterns are large (a kind in a big country fires thousands of times a month), so a month's forecast reads at
most ~``HISTORY`` (500) A happenings and at most ~``FIRINGS`` (50) firings a month are scored, each kept by a hash of
its own id (``thin``): which are kept never depends on anything reported after T. (A compute budget, set 2026-12-12
before any held-out score was read: ~1 s a link for 24 months.)

Everything a month's forecast reads was reported before T: ``forecast(frame, ...)`` gives the same numbers from the
whole store as from the store cut at T (``tests/cascades/test_record.py`` pins it).

The score is Brier skill against the base rate, ``1 - BS(link) / BS(base)``, with the counts. It is undefined when no
firing was followed by B: both forecasts are then near zero and the ratio only measures which smoothing lands closer to
it (a link forecasting "never" read 0.9999 on the tests' null kind). **A link acts** only with skill >= ``GATE_SKILL``
(0.05) over >= ``GATE_FIRINGS`` (20) firings, its mean forecast above the mean base rate (a link says B follows A
*more* often than B's base rate). A seed rule that fails is kept, with its record, and does not act. ``pooled`` adds the firings up per B kind and overall (H-P9's pass line and kill line).

Wired: STANDALONE (``validation/exp_cascades_0134.py``).
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np

from .event import day_of
from .frame import NEVER, Frame
from .link import Link

__wiring__ = "STANDALONE"

ALPHA = 5.0
GATE_SKILL = 0.05
GATE_FIRINGS = 20
HISTORY = 500           # A happenings a month's forecast reads at most (``thin``)
FIRINGS = 50            # firings a month scored at most (``thin``); ``fired`` counts them all


def control_shifts(lag: int) -> tuple[int, ...]:
    weeks = -(-lag // 7)
    return tuple(7 * (weeks + k) for k in range(1, 7)) + (365, 730, 1095)


@dataclass(frozen=True)
class Month:
    label: str
    t0: int          # first instant (unix seconds, UTC)
    d0: int          # first day (days since 1970)
    t1: int
    d1: int


def months(first: str = "2024-01", last: str = "2025-12") -> list[Month]:
    y, m = map(int, first.split("-"))
    ly, lm = map(int, last.split("-"))
    out = []
    while (y, m) <= (ly, lm):
        a = dt.datetime(y, m, 1, tzinfo=dt.timezone.utc)
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        b = dt.datetime(ny, nm, 1, tzinfo=dt.timezone.utc)
        out.append(Month(f"{y:04d}-{m:02d}", int(a.timestamp()), day_of(a), int(b.timestamp()), day_of(b)))
        y, m = ny, nm
    return out


class Searches:
    """Each search's earliest qualifying report, computed once per (frame, what the search reads, happening, shift):
    "did B follow, as known before T" is then ``earliest < T``, the same answer as searching only the events reported
    before T. The key is the link's B side (pattern, relation, lag, distance), not its id: two links of one id (a rule
    edited and scored again) never share an answer, and links that differ only in A share theirs."""

    def __init__(self, frame: Frame) -> None:
        self.frame, self.memo = frame, {}

    def earliest(self, a, link: Link, shift: int = 0) -> int:
        key = (link.b, link.rel, link.lag, link.km, a.id, a.day, shift)
        if key not in self.memo:
            self.memo[key] = self.frame.outcome(a, link, shift)[0]
        return self.memo[key]


def _searches(frame) -> Searches:
    if not hasattr(frame, "_searches"):
        frame._searches = Searches(frame)
    return frame._searches


def controls(frame: Frame, a, link: Link, before: int, since_day: int | None = None) -> tuple[int, int]:
    """(windows with B, windows) among ``a``'s control windows, B reported before ``before``; with ``since_day``
    (step 1b's window), only the windows that start on or after that day."""
    s = _searches(frame)
    hits = [s.earliest(a, link, sh) < before for sh in control_shifts(link.lag)
            if frame.covered(a, sh) and (since_day is None or a.day - sh + 1 >= since_day)]
    return sum(hits), len(hits)


def thin(frame: Frame, ix: np.ndarray, cap: int) -> np.ndarray:
    """At most about ``cap`` of ``ix``, each kept by a hash of its own id against ``cap / len(ix)``: which are kept
    depends on each happening and on how many there are, nothing else (``len(ix)`` counts only what the caller's
    selection admits: what was reported before T, for a forecast). A smaller share keeps a subset of a larger one."""
    return ix if len(ix) <= cap else ix[frame.u[ix] < cap / len(ix)]


def history(frame: Frame, link: Link, t0: int, d0: int, a_ix: np.ndarray | None = None,
            since: tuple[int, int] | None = None) -> tuple[int, int, int, int]:
    """(followed, total, control windows with B, control windows) among A happenings reported before ``t0`` whose
    window closed before day ``d0`` (at most ~``HISTORY`` of them, ``thin``); B counted only when reported before
    ``t0``. ``since`` (step 1b: (instant, day), 24 months before ``t0``) keeps only the A happenings reported from the
    instant on and the control windows that start from the day on."""
    s = _searches(frame)
    a_ix = frame.of(link.a) if a_ix is None else a_ix
    ok = (frame.reported[a_ix] < t0) & (frame.day[a_ix].astype(np.int64) + link.lag < d0)
    if since is not None:
        ok &= frame.reported[a_ix] >= since[0]
    ix = a_ix[ok]
    k = n = kc = nc = 0
    for i in thin(frame, ix, HISTORY):
        a = frame.h[i]
        n += 1
        k += s.earliest(a, link) < t0
        ck, cn = controls(frame, a, link, t0, None if since is None else since[1])
        kc += ck; nc += cn
    return k, n, kc, nc


def forecast(frame: Frame, link: Link, a, month: Month, hist: tuple | None = None,
             since: tuple[int, int] | None = None) -> tuple[float, float]:
    """(the link's forecast, the base rate) for a firing ``a`` in ``month``, from what ``frame`` holds reported before
    the month began (``since``: step 1b's window, as ``history`` reads it)."""
    k, n, kc, nc = hist if hist is not None else history(frame, link, month.t0, month.d0, since=since)
    ok, on = controls(frame, a, link, month.t0, None if since is None else since[1])
    b = (kc + ok + 0.5) / (nc + on + 1.0)
    return (k + ALPHA * b) / (n + ALPHA), b


def score(frame: Frame, link: Link, span: list[Month], last_day: int) -> dict:
    """The link's firings over the span: [(month, p, b, outcome)] (at most ~``FIRINGS`` a month, ``thin``), and its
    record; ``fired`` counts every firing."""
    fires, fired = [], 0
    a_ix = frame.of(link.a)
    rep, end = frame.reported[a_ix], frame.day[a_ix].astype(np.int64) + link.lag
    for m in span:
        ix = a_ix[(rep >= m.t0) & (rep < m.t1) & (end <= last_day)]
        if not len(ix):
            continue
        fired += len(ix)
        hist = history(frame, link, m.t0, m.d0, a_ix)
        for i in thin(frame, ix, FIRINGS):
            a = frame.h[i]
            p, b = forecast(frame, link, a, m, hist)
            o = _searches(frame).earliest(a, link) != NEVER
            fires.append((m.label, p, b, int(o)))
    return {"firings": fires, "fired": fired, **summary(fires)}


def summary(fires: list[tuple]) -> dict:
    if not fires:
        return {"n": 0, "hits": 0, "bs": None, "bs_base": None, "skill": None, "acts": False}
    p = np.array([f[1] for f in fires]); b = np.array([f[2] for f in fires]); o = np.array([f[3] for f in fires])
    bs, bs_b = float(np.mean((p - o) ** 2)), float(np.mean((b - o) ** 2))
    skill = None if (bs_b == 0 or not o.any()) else 1.0 - bs / bs_b
    acts = skill is not None and len(fires) >= GATE_FIRINGS and skill >= GATE_SKILL and p.mean() > b.mean()
    return {"n": len(fires), "hits": int(o.sum()), "p_mean": float(p.mean()), "b_mean": float(b.mean()),
            "bs": bs, "bs_base": bs_b, "skill": skill, "acts": bool(acts)}


def b_kind(link: Link) -> str:
    return "/".join(link.b.kinds)


def pooled(links: list[Link], records: dict[str, dict]) -> dict:
    """Firings added up per B kind and overall; H-P9's line reads the kinds with >= GATE_FIRINGS firings."""
    by: dict[str, list] = {}
    for l in links:
        by.setdefault(b_kind(l), []).extend(records[l.id]["firings"])
    kinds = {k: {kk: v for kk, v in summary(f).items() if kk != "acts"} for k, f in sorted(by.items())}
    counted = [f for k, f in by.items() if len(f) >= GATE_FIRINGS]
    every = [x for f in counted for x in f]
    overall = {kk: v for kk, v in summary(every).items() if kk != "acts"}
    passing = [k for k, s in kinds.items() if s["n"] >= GATE_FIRINGS and (s["skill"] or 0) >= GATE_SKILL]
    return {"per_b_kind": kinds, "overall": overall, "b_kinds_counted": sorted(k for k, f in by.items()
                                                                               if len(f) >= GATE_FIRINGS),
            "b_kinds_passing": passing,
            "verdict": verdict(overall)}


def verdict(overall: dict) -> str:
    s = overall.get("skill")
    if not overall.get("n"):
        return "void (no B kind with enough firings)"
    if s is None:
        return "void (no firing followed by B)"
    if s is None or s <= 0:
        return "kill (pooled Brier skill <= 0)"
    return "pass" if s >= GATE_SKILL else "neither (0 < pooled skill < 0.05)"
