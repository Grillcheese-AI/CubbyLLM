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
2. **gate**: the line, per B root, over the seven years: 1b's gate on every year's firings pooled (each year's
   links kept apart, ids prefixed by their year) **and** skill above 0 against the burst baseline in at least 5 of
   the 7 years. Pooled pass in fewer years: "one era's". Pooled skill at or below 0 against either base rate: kill.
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

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades import fresh, mine, record  # noqa: E402
from cubbyllm.cascades.event import date_of, day_of  # noqa: E402
from cubbyllm.cascades.frame import Frame  # noqa: E402
from cubbyllm.cascades.link import Link  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402
from exp_cascades_0134_1b import monthly_counts, stamp  # noqa: E402

__wiring__ = "STANDALONE"

UTC = dt.timezone.utc
YEARS_NEEDED = 5                    # skill above 0 against the burst baseline in at least 5 of the 7 years


def lines(path: pathlib.Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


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
    recs = {l.id: fresh.score(frame, l, span, last_day) for l in links}
    g = fresh.gate(links, recs) if links else {"passing": [], "per_root": {}}
    fresh.apply(links, recs, g["passing"])
    tmp = out / f"_firings_{y}.jsonl"
    with tmp.open("w", encoding="utf-8", newline="\n") as f:
        for l in links:
            f.write(json.dumps({"id": l.id, "root": fresh.b_root(l), "firings": recs[l.id]["firings"]}) + "\n")
    tmp.replace(out / f"firings_{y}.jsonl")                      # whole, or not there at all
    w0 = fresh.since(span[0])[1]
    return {"year": y, "learned": len(links), "frame_happenings": len(frame), "last_day": str(date_of(last_day)),
            "fired": sum(r["fired"] for r in recs.values()), "scored": sum(r["n"] for r in recs.values()),
            "gate": g, "said": fresh.said(links, recs, g["passing"]),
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
    years = {}
    for y in range(a.years[0], a.years[1] + 1):
        ls = [Link.from_dict(d) for d in lines(out / f"links_{y}.jsonl")]
        rs = {d["id"]: {"firings": [tuple(f) for f in d["firings"]]} for d in lines(out / f"firings_{y}.jsonl")}
        years[y] = (ls, rs)
    res = dict(line(years), years=sorted(years))
    path = pathlib.Path(a.log) if a.log else stamp("exp_cascades_0134_1d_gate")
    path.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"passing": res["passing"], "lines": {r: s["line"] for r, s in res["per_root"].items()}},
                     indent=1))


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
