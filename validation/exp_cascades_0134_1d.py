"""validation/exp_cascades_0134_1d.py -- order 0134, step 1d (written 2026-12-16 before any run; Cowork reviews it
before the read): a walk-forward read over 2017 to 2023, the years no run has scored.

    python validation/exp_cascades_0134_1d.py run  [--store <step 1's events.sqlite>] [--years 2017 2023]
        [--first-day 2015-02-18] [--log <path>]
    python validation/exp_cascades_0134_1d.py gate [--store ...] [--years 2017 2023] [--log <path>]

1. **run**, a year Y at a time, in order: links learned only on what step 1's store holds reported before Y
   (``mine.learn(..., burst=True)``: 1b's rules unchanged); every learned link scored month by month on Y
   (``fresh.score``: the 24-month window, the burst baseline, step 1's no-look-ahead pin); Y's gate per B root
   (``fresh.gate``). A year is read once: its firings file is written only when its read is whole, and a year with
   one is skipped (a run cut off mid-year read nothing it kept). Beside the store, in ``1d/``: ``links_<Y>.jsonl``,
   ``firings_<Y>.jsonl`` (link, root, firings: month, forecast, base rate, burst baseline, outcome); the log
   ``exp_cascades_0134_1d_<Y>_<date>.json`` (Y's gate, right, wrong and refused, GDELT's counts by month).
   **The shuffled control** (Cowork, 2026-12-16, 07:48; not a line): the same firings, links and forecasts, each
   firing's outcome read 12 months later (B within L days and D km of A's place, a year after A's day, on a second
   frame reaching a year further), to ``firings_<Y>_control.jsonl``; the roots that pass there are what chance gives
   at this many roots.
2. **gate**: the line, per B root, over the seven years: 1b's gate on every year's firings pooled (each year's
   links kept apart, ids prefixed by their year) **and** skill above 0 against the burst baseline in at least 5 of
   the 7 years. Pooled pass in fewer years: "one era's". Pooled skill at or below 0 against either base rate: kill.
   The control's firings go through the same line beside it, and the two counts of passing roots side by side.
   2024 and 2025 stay unscored (4c); 2026's read stands. Nothing here says "A causes B": a link is "A is followed by
   B more than chance and more than any happening there".
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades import fresh, mine, record  # noqa: E402
from cubbyllm.cascades.event import date_of, day_of  # noqa: E402
from cubbyllm.cascades.frame import NEVER, Frame  # noqa: E402
from cubbyllm.cascades.link import Link  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402
from exp_cascades_0134_1b import monthly_counts, stamp  # noqa: E402

__wiring__ = "STANDALONE"

UTC = dt.timezone.utc
YEARS_NEEDED = 5                    # skill above 0 against the burst baseline in at least 5 of the 7 years
SHIFT = 365                         # the control: each firing's outcome read 12 months later (Cowork, 07:48)


def lines(path: pathlib.Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def score_both(frame: Frame, late: Frame, link: Link, span: list, last_day: int) -> tuple[dict, dict]:
    """``fresh.score``'s firings and record, and beside them the control's: the same firings with each outcome read
    ``SHIFT`` days later on ``late`` (the same rows, reaching a year further)."""
    fires, ctrl, fired = [], [], 0
    a_ix = frame.of(link.a)
    rep, end = frame.reported[a_ix], frame.day[a_ix].astype(np.int64) + link.lag
    for m in span:
        ix = a_ix[(rep >= m.t0) & (rep < m.t1) & (end <= last_day)]
        if not len(ix):
            continue
        fired += len(ix)
        w = fresh.since(m)
        hist = record.history(frame, link, m.t0, m.d0, a_ix, since=w)
        for i in record.thin(frame, ix, record.FIRINGS):
            a = frame.h[i]
            p, b = record.forecast(frame, link, a, m, hist, since=w)
            q = fresh.burst(frame, link, a.country, m, w)
            o = record._searches(frame).earliest(a, link) != NEVER
            fires.append((m.label, p, b, q, int(o)))
            ctrl.append((m.label, p, b, q, int(late.outcome(a, link, -SHIFT)[0] != NEVER)))
    return {"firings": fires, "fired": fired, **fresh.summary(fires)}, {"firings": ctrl}


def one_year(store: EventStore, out: pathlib.Path, y: int, first: int, log=print) -> dict:
    t0, cut = time.time(), dt.datetime(y, 1, 1, tzinfo=UTC)
    links = mine.learn(store, cut, first, log=log, burst=True)
    with (out / f"links_{y}.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for l in links:
            f.write(json.dumps(l.to_dict(), ensure_ascii=False) + "\n")
    span = record.months(f"{y}-01", f"{y}-12")
    horizon = dt.datetime.fromtimestamp(span[-1].t1, UTC) + dt.timedelta(days=max(mine.LAGS) + 1)
    frame = Frame.from_store(store, horizon, mine.MIN_SOURCES, first)
    last_day = min(span[-1].d1 - 1, int(frame.day.max()))
    log(f"{y}: {len(links)} links learned before {cut:%Y-%m-%d}; frame {len(frame)} ({time.time() - t0:.0f} s)")
    late = Frame.from_store(store, horizon + dt.timedelta(days=SHIFT), mine.MIN_SOURCES, first)
    both = {l.id: score_both(frame, late, l, span, last_day) for l in links}
    recs, ctrl = {k: v[0] for k, v in both.items()}, {k: v[1] for k, v in both.items()}
    g = fresh.gate(links, recs) if links else {"passing": [], "per_root": {}}
    gc = fresh.gate(links, ctrl) if links else {"passing": []}
    fresh.apply(links, recs, g["passing"])
    for name, rs in ((f"firings_{y}_control", ctrl), (f"firings_{y}", recs)):     # the year's file last
        tmp = out / f"_{name}.jsonl"
        with tmp.open("w", encoding="utf-8", newline="\n") as f:
            for l in links:
                f.write(json.dumps({"id": l.id, "root": fresh.b_root(l), "firings": rs[l.id]["firings"]}) + "\n")
        tmp.replace(out / f"{name}.jsonl")                       # whole, or not there at all
    w0 = fresh.since(span[0])[1]
    return {"year": y, "learned": len(links), "frame_happenings": len(frame), "last_day": str(date_of(last_day)),
            "fired": sum(r["fired"] for r in recs.values()), "scored": sum(r["n"] for r in recs.values()),
            "gate": g, "said": fresh.said(links, recs, g["passing"]), "control_passing": gc["passing"],
            "learned_by_b_root": dict(sorted(collections.Counter(fresh.b_root(l) for l in links).items())),
            "gdelt_counts_by_month": monthly_counts(store.db, date_of(w0).strftime("%Y-%m"), f"{y}-12"),
            "wall_s": round(time.time() - t0, 1)}


def run(a) -> None:
    store = EventStore(a.store) if a.store else EventStore()
    out = store.path.parent / "1d"
    out.mkdir(exist_ok=True)
    first = day_of(dt.date.fromisoformat(a.first_day))
    for y in range(a.years[0], a.years[1] + 1):
        if (out / f"firings_{y}.jsonl").exists():
            print(f"{y}: read already (firings_{y}.jsonl); skipped", flush=True)
            continue
        res = one_year(store, out, y, first, log=lambda m: print(m, flush=True))
        path = pathlib.Path(a.log.replace("{year}", str(y))) if a.log else stamp(f"exp_cascades_0134_1d_{y}")
        path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
        print(json.dumps({"year": y, "learned": res["learned"], "passing": res["gate"]["passing"]}), flush=True)


def line(years: dict[int, tuple[list[Link], dict]], boot: int = fresh.BOOT) -> dict:
    """The line per B root over the years: the pooled gate and the years with skill above 0 against the burst
    baseline. ``years``: {year: (its links, {id: {"firings": ...}})}."""
    links, recs, per_year = [], {}, collections.defaultdict(dict)
    for y, (ls, rs) in sorted(years.items()):
        for l in ls:
            k = Link.from_dict({**l.to_dict(), "id": f"{y}:{l.id}"})
            links.append(k)
            recs[k.id] = rs[l.id]
        by = collections.defaultdict(list)
        for l in ls:
            by[fresh.b_root(l)].extend(rs[l.id]["firings"])
        for r, f in by.items():
            s = fresh.summary(f)
            per_year[r][y] = {"n": s["n"], "skill": s["skill"], "skill_burst": s["skill_burst"]}
    g = fresh.gate(links, recs, boot) if links else {"per_root": {}}
    roots = {}
    for r, s in g["per_root"].items():
        above = sorted(y for y, v in per_year[r].items() if (v["skill_burst"] or 0) > 0)
        v = s["verdict"]
        if v == "pass" and len(above) < YEARS_NEEDED:
            v = f"one era's (pooled pass; skill above 0 against the burst baseline in {len(above)} of {len(years)})"
        roots[r] = {**s, "years_above_burst": above, "per_year": per_year[r], "line": v}
    return {"per_root": roots, "passing": sorted(r for r, s in roots.items() if s["line"] == "pass"),
            "pooled": g.get("pooled"), "per_quad": g.get("per_quad")}


def gate(a) -> None:
    store = EventStore(a.store) if a.store else EventStore()
    out = store.path.parent / "1d"
    years, control = {}, {}
    for y in range(a.years[0], a.years[1] + 1):
        ls = [Link.from_dict(d) for d in lines(out / f"links_{y}.jsonl")]
        for name, into in ((f"firings_{y}", years), (f"firings_{y}_control", control)):
            rs = {d["id"]: {"firings": [tuple(f) for f in d["firings"]]} for d in lines(out / f"{name}.jsonl")}
            into[y] = (ls, rs)
    res, ctl = line(years), line(control)
    res = dict(res, years=sorted(years), control={"passing": ctl["passing"], "per_root": ctl["per_root"]},
               passing_side_by_side={"read": len(res["passing"]), "control": len(ctl["passing"])})
    path = pathlib.Path(a.log) if a.log else stamp("exp_cascades_0134_1d_gate")
    path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"passing": res["passing"], "control_passing": res["control"]["passing"],
                      "lines": {r: s["line"] for r, s in res["per_root"].items()}}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("run", "gate"))
    ap.add_argument("--store")
    ap.add_argument("--years", nargs=2, type=int, default=(2017, 2023))
    ap.add_argument("--first-day", default="2015-02-18")
    ap.add_argument("--log", help="run: may hold {year}; a trial names its own, never a run's log")
    a = ap.parse_args()
    {"run": run, "gate": gate}[a.what](a)


if __name__ == "__main__":
    main()
