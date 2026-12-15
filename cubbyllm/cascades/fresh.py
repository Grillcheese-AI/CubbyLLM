"""cubbyllm/cascades/fresh.py -- step 1b's record and gate (order 0134): links learned on everything reported before
2026, read once on 2026, with the three fixes Cowork confirmed on 2026-12-14 (13:12), set before the read.

- **The window** (fix 2): a month's forecast and its base rate read only the A happenings reported in the
  ``WINDOW_MONTHS`` (24) months before the month began, and only the control windows that start inside them
  (``record.history(..., since=...)``), so a thinner year of GDELT lowers both.
- **The burst baseline** (fix 1), a second base rate: B's rate after a happening of *any* kind in the firing's
  country, read as the forecast is (reported inside the window and before the month began, its window closed before
  the month, at most ~``HISTORY`` of them by ``thin``, B counted only when reported before the month), shrunk as the
  base rate is, (k + 1/2) / (n + 1).
- **A link acts alone** with >= ``GATE_FIRINGS`` (20) firings, Brier skill >= ``GATE_SKILL`` (0.05) against **both**
  base rates, and its mean forecast above both means.
- **The gate, one per B root** (fix 3, CAMEO's 20 roots; QuadClass reported beside): a root passes when its links'
  firings, pooled, number >= 20 and have skill >= 0.05 against both base rates, and the lower end of each skill's
  95% interval is above 0 (a bootstrap over the root's firings, ``BOOT`` resamples, seed 0, every resample counted:
  one with no followed firing has a skill, below 0 when the forecast sits above the base rate; Cowork, 2026-12-14,
  23:58). A root is killed when either skill is at or below 0. Only a passing root's links may act, each on its own
  record. Mass violence (root 20) gets no special treatment.
- **What was said** (``said``), per B root over the read's scored firings: right (a link that acts, B followed),
  wrong (a link that acts, B did not follow), refused (a link that does not act: nothing said).

A firing is (month, forecast, base rate, burst baseline, outcome). Nothing here reads a month's data reported after it
began (``tests/cascades/test_fresh.py`` pins it, as ``test_record`` does for step 1).

Wired: STANDALONE (``validation/exp_cascades_0134_1b.py``).
"""
from __future__ import annotations

import datetime as dt

import numpy as np

from . import record
from .frame import NEVER, Frame
from .link import Link
from .record import GATE_FIRINGS, GATE_SKILL, HISTORY, FIRINGS, Month, thin

__wiring__ = "STANDALONE"

WINDOW_MONTHS = 24
BOOT = 1000
SEED = 0
QUADS = {1: "verbal cooperation", 2: "material cooperation", 3: "verbal conflict", 4: "material conflict"}


def since(month: Month, months: int = WINDOW_MONTHS) -> tuple[int, int]:
    """(instant, day) ``months`` months before the month's first instant."""
    t = dt.datetime.fromtimestamp(month.t0, dt.timezone.utc)
    y, m = divmod(t.year * 12 + t.month - 1 - months, 12)
    s = dt.datetime(y, m + 1, 1, tzinfo=dt.timezone.utc)
    return int(s.timestamp()), (s.date() - dt.date(1970, 1, 1)).days


def _in_country(frame: Frame, country: str) -> np.ndarray:
    memo = frame.__dict__.setdefault("_fresh_country", {})
    if country not in memo:
        memo[country] = frame.in_country(country, -(1 << 30), 1 << 30) if country else np.zeros(0, np.int64)
    return memo[country]


def burst(frame: Frame, link: Link, country: str, month: Month, window: tuple[int, int]) -> float:
    """B's rate after a happening of any kind in ``country``, as known before ``month`` began, over the window."""
    memo = frame.__dict__.setdefault("_fresh_burst", {})
    key = (link.b, link.rel, link.lag, link.km, country, month.t0, window)
    if key not in memo:
        s = record._searches(frame)
        ix = _in_country(frame, country)
        rep = frame.reported[ix]
        ix = ix[(rep >= window[0]) & (rep < month.t0) & (frame.day[ix].astype(np.int64) + link.lag < month.d0)]
        k = n = 0
        for i in thin(frame, ix, HISTORY):
            n += 1
            k += s.earliest(frame.h[i], link) < month.t0
        memo[key] = (k + 0.5) / (n + 1.0)
    return memo[key]


def score(frame: Frame, link: Link, span: list[Month], last_day: int) -> dict:
    """The link's firings over the span, [(month, p, base, burst, outcome)] (at most ~``FIRINGS`` a month), and its
    record; ``fired`` counts every firing."""
    fires, fired = [], 0
    a_ix = frame.of(link.a)
    rep, end = frame.reported[a_ix], frame.day[a_ix].astype(np.int64) + link.lag
    for m in span:
        ix = a_ix[(rep >= m.t0) & (rep < m.t1) & (end <= last_day)]
        if not len(ix):
            continue
        fired += len(ix)
        w = since(m)
        hist = record.history(frame, link, m.t0, m.d0, a_ix, since=w)
        for i in thin(frame, ix, FIRINGS):
            a = frame.h[i]
            p, b = record.forecast(frame, link, a, m, hist, since=w)
            q = burst(frame, link, a.country, m, w)
            o = record._searches(frame).earliest(a, link) != NEVER
            fires.append((m.label, p, b, q, int(o)))
    return {"firings": fires, "fired": fired, **summary(fires)}


def _skill(p, base, o) -> float | None:
    bs, bs_b = float(np.mean((p - o) ** 2)), float(np.mean((base - o) ** 2))
    return None if (bs_b == 0 or not o.any()) else 1.0 - bs / bs_b


def summary(fires: list[tuple]) -> dict:
    if not fires:
        return {"n": 0, "hits": 0, "skill": None, "skill_burst": None, "acts": False}
    p, b, q, o = (np.array([f[i] for f in fires], dtype=float) for i in (1, 2, 3, 4))
    sk, sq = _skill(p, b, o), _skill(p, q, o)
    acts = (len(fires) >= GATE_FIRINGS and sk is not None and sq is not None and sk >= GATE_SKILL
            and sq >= GATE_SKILL and p.mean() > b.mean() and p.mean() > q.mean())
    return {"n": len(fires), "hits": int(o.sum()), "p_mean": float(p.mean()), "b_mean": float(b.mean()),
            "burst_mean": float(q.mean()), "bs": float(np.mean((p - o) ** 2)), "bs_base": float(np.mean((b - o) ** 2)),
            "bs_burst": float(np.mean((q - o) ** 2)), "skill": sk, "skill_burst": sq, "acts": bool(acts)}


def interval(fires: list[tuple], boot: int = BOOT, seed: int = SEED, chunk: int = 20) -> tuple:
    """The lower ends (2.5th percentile) of the two skills' bootstrap distributions over the firings. Every resample
    counts, those with no followed firing too (a base rate is never 0, so its Brier score is not either)."""
    p, b, q, o = (np.array([f[i] for f in fires], dtype=float) for i in (1, 2, 3, 4))
    rng, n, sb, sq = np.random.default_rng(seed), len(fires), [], []
    for start in range(0, boot, chunk):
        ix = rng.integers(0, n, size=(min(chunk, boot - start), n))
        P, B, Q, O = p[ix], b[ix], q[ix], o[ix]
        bs, bsb, bsq = ((P - O) ** 2).mean(1), ((B - O) ** 2).mean(1), ((Q - O) ** 2).mean(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            sb.append(np.where(bsb > 0, 1 - bs / bsb, np.nan))
            sq.append(np.where(bsq > 0, 1 - bs / bsq, np.nan))
    lo = lambda v: None if np.isnan(v).all() else float(np.nanpercentile(v, 2.5))
    return lo(np.concatenate(sb)), lo(np.concatenate(sq))


def root_verdict(s: dict, lo: tuple) -> str:
    if s["n"] < GATE_FIRINGS:
        return "void (fewer than 20 firings)"
    if s["skill"] is None or s["skill_burst"] is None:
        return "void (no firing followed by B)"
    if s["skill"] <= 0 or s["skill_burst"] <= 0:
        return "kill (skill <= 0 against a base rate)"
    if s["skill"] >= GATE_SKILL and s["skill_burst"] >= GATE_SKILL and None not in lo and min(lo) > 0:
        return "pass"
    return "neither"


def quad(root: str) -> str:
    r = int(root.split(":")[1])
    return QUADS[1 if r <= 4 else 2 if r <= 8 else 3 if r <= 13 else 4]


def b_root(link: Link) -> str:
    return link.b.kinds[0] if len(link.b.kinds) == 1 else "/".join(link.b.kinds)


def gate(links: list[Link], records: dict[str, dict], boot: int = BOOT) -> dict:
    """The gate per B root, and beside it (not lined) the pooled skills over all roots and per QuadClass."""
    by: dict[str, list] = {}
    for l in links:
        by.setdefault(b_root(l), []).extend(records[l.id]["firings"])
    roots = {}
    for r, f in sorted(by.items()):
        s = {k: v for k, v in summary(f).items() if k != "acts"}
        lo = interval(f, boot) if s["n"] >= GATE_FIRINGS and s["skill"] is not None else (None, None)
        roots[r] = {**s, "links": sum(1 for l in links if b_root(l) == r), "lo95_skill": lo[0],
                    "lo95_skill_burst": lo[1], "verdict": root_verdict(s, lo)}
    quads: dict[str, list] = {}
    for r, f in by.items():
        if r.startswith("cameo:"):
            quads.setdefault(quad(r), []).extend(f)
    every = [x for f in by.values() for x in f]
    return {"per_root": roots, "passing": sorted(r for r, s in roots.items() if s["verdict"] == "pass"),
            "pooled": {k: v for k, v in summary(every).items() if k != "acts"},
            "per_quad": {k: {kk: v for kk, v in summary(f).items() if kk != "acts"} for k, f in sorted(quads.items())}}


def apply(links: list[Link], records: dict[str, dict], passing: list[str]) -> None:
    """Each link keeps its record and what it alone would do (``acts_alone``); it acts only when its root passes."""
    for l in links:
        r = records[l.id]
        l.record = {**l.record, **{k: v for k, v in r.items() if k != "firings"}, "acts_alone": r["acts"]}
        l.acts = bool(r["acts"]) and b_root(l) in passing


def said(links: list[Link], records: dict[str, dict], passing: list[str]) -> dict:
    """Per B root, over the scored firings: right, wrong and refused (above); ``p_mean_said``, the mean forecast of
    what was said (the share of right it stands for); and, since a link's own record is read on these same firings,
    ``root_right`` and ``root_wrong``: the counts if every link of a passing root had acted."""
    out: dict[str, dict] = {}
    for l in links:
        f = records[l.id]["firings"]
        hits, r = sum(x[4] for x in f), b_root(l)
        c = out.setdefault(r, {"right": 0, "wrong": 0, "refused": 0, "p_sum": 0.0, "root_right": 0, "root_wrong": 0})
        if l.acts:
            c["right"] += hits
            c["wrong"] += len(f) - hits
            c["p_sum"] += sum(x[1] for x in f)
        else:
            c["refused"] += len(f)
        if r in passing:
            c["root_right"] += hits
            c["root_wrong"] += len(f) - hits
    for c in out.values():
        k, p = c["right"] + c["wrong"], c.pop("p_sum")
        c["p_mean_said"] = p / k if k else None
    return dict(sorted(out.items()))
