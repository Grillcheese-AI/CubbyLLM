"""validation/exp_cascades_0134_1b.py -- order 0134, step 1b (H-P9, a fresh read on 2026): links learned on everything
reported before 2026, past the burst baseline; read once on 2026, January to the last full month, gated per B root.

    python validation/exp_cascades_0134_1b.py learn [--store <events.sqlite>] [--cutoff 2026-01-01]
        [--first-day 2015-02-18] [--log <path>]
    python validation/exp_cascades_0134_1b.py read --new <events_2026.sqlite> [--store <events.sqlite>]
        [--span 2026-01 2026-11] [--first-day 2015-02-18] [--rules data/cascades/nick.rules] [--log <path>]

1. **learn** (``mine.learn(..., burst=True)``): from step 1's store, which holds no 2026 row (checked and logged).
   The links go beside the store (``links_learned_1b.jsonl``); the log ``exp_cascades_0134_1b_learn_<date>.json``
   holds counts only (by B root, lag, distance, country). No 2026 row is read.
2. **read**, once: step 1's store and 2026's are merged into a third file beside them (``events_1b_read.sqlite``;
   neither source is changed), and every learned link and seed rule is scored month by month (``fresh.score``: the
   24-month window, the burst baseline), then gated per B root (``fresh.gate``). A marker beside the store
   (``read_1b.json``) is written before the read starts; the read refuses to run again once it exists.
   ``--trial`` (a synthetic store) skips the marker.

The read's log (``exp_cascades_0134_1b_<date>.json``): the gate per root with its intervals and verdicts, right, wrong
and refused per root (``fresh.said``), the pooled skills and per QuadClass beside it (not lined), GDELT's counts by
month over the window and the read, the firings by month, every link that acts and the 20 best that would act alone.
Beside the store (data, not committed): every link with its record (``links_1b.jsonl``) and every scored firing
(``firings_1b.jsonl``: link, root, acts, then month, forecast, base rate, burst baseline, outcome), so any count can be
taken again without a second read.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import pathlib
import sqlite3
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cubbyllm.cascades import fresh, history, mine, record  # noqa: E402
from cubbyllm.cascades.event import date_of, day_of  # noqa: E402
from cubbyllm.cascades.frame import Frame  # noqa: E402
from cubbyllm.cascades.link import Link  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402

__wiring__ = "STANDALONE"

UTC = dt.timezone.utc
LOGS = ROOT / "validation" / "logs"


def stamp(name: str) -> pathlib.Path:
    return LOGS / f"{name}_{dt.date.today():%Y-%m-%d}.json"


def learn(a) -> None:
    t0 = time.time()
    store = EventStore(a.store) if a.store else EventStore()
    cut = dt.datetime.fromisoformat(a.cutoff).replace(tzinfo=UTC)
    after = sum(store.db.execute(f"SELECT COUNT(*) FROM {t} WHERE reported >= ?", (int(cut.timestamp()),)).fetchone()[0]
                for t in ("history", "events"))
    print(f"rows reported on or after {a.cutoff} in the store: {after}", flush=True)
    links = mine.learn(store, cut, day_of(dt.date.fromisoformat(a.first_day)), log=lambda m: print(m, flush=True),
                       burst=True)
    path = store.path.parent / "links_learned_1b.jsonl"
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for l in links:
            f.write(json.dumps(l.to_dict(), ensure_ascii=False) + "\n")
    count = lambda key: dict(sorted(collections.Counter(key(l) for l in links).items()))
    out = {"cutoff": a.cutoff, "first_day": a.first_day, "rows_after_cutoff": after, "learned": len(links),
           "rule": {"min_gap": mine.MIN_GAP, "z_min": mine.Z_MIN, "sample": mine.SAMPLE, "burst": True},
           "by_b_root": count(fresh.b_root), "by_lag": count(lambda l: l.lag),
           "by_km": count(lambda l: str(l.km)), "by_direction": count(lambda l: l.direction),
           "countries": len({l.a.place for l in links}),
           "top_countries": collections.Counter(l.a.place for l in links).most_common(10),
           "wall_s": round(time.time() - t0, 1)}
    log = pathlib.Path(a.log) if a.log else stamp("exp_cascades_0134_1b_learn")
    log.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("learned", "rows_after_cutoff", "by_b_root", "wall_s")}, indent=1))


def merged(old: pathlib.Path, new: pathlib.Path, name: str = "events_1b_read") -> EventStore:
    """Step 1's store and 2026's in a third file, ``<name>.sqlite`` beside the first (sqlite's backup of the first,
    then the second's rows added: history and events by id, counts added up, places joined); neither source is
    changed. Step 1c merges 1b's file with its two months the same way."""
    out = old.parent / f"{name}.sqlite"
    if out.exists():
        out.rename(old.parent / f"_{name}_{time.strftime('%Y%m%d%H%M%S')}.sqlite")   # moved aside, never lost
    src, db = sqlite3.connect(str(old)), sqlite3.connect(str(out))
    src.backup(db); src.close()
    db.execute("ATTACH DATABASE ? AS new", (str(new),))
    db.execute("INSERT OR IGNORE INTO history SELECT * FROM new.history")
    db.execute("INSERT OR IGNORE INTO events SELECT * FROM new.events")
    db.execute("INSERT INTO counts SELECT * FROM new.counts WHERE true "
               "ON CONFLICT(day, root, country) DO UPDATE SET n = n + excluded.n")
    db.execute("INSERT OR IGNORE INTO places SELECT * FROM new.places")
    db.commit(); db.execute("DETACH DATABASE new"); db.close()
    return EventStore(out)


def monthly_counts(db, first: str, last: str) -> dict:
    """GDELT's events read (kept or not) by month of the day they happened, from ``counts``."""
    span = record.months(first, last)
    rows = db.execute("SELECT day, SUM(n) FROM counts WHERE day >= ? AND day < ? GROUP BY day",
                      (span[0].d0, span[-1].d1)).fetchall()
    out = collections.Counter()
    for d, n in rows:
        out[date_of(d).strftime("%Y-%m")] += n
    return dict(sorted(out.items()))


def read(a) -> None:
    t0 = time.time()
    old = EventStore(a.store) if a.store else EventStore()
    marker = old.path.parent / "read_1b.json"
    if marker.exists() and not a.trial:
        sys.exit(f"step 1b's read has run ({marker.read_text(encoding='utf-8').strip()}): one read only")
    learned = [Link.from_dict(json.loads(x)) for x in (old.path.parent / "links_learned_1b.jsonl")
               .read_text(encoding="utf-8").splitlines() if x.strip()]
    if not a.trial:
        marker.write_text(json.dumps({"started": dt.datetime.now(UTC).isoformat(timespec="seconds"),
                                      "span": a.span, "learned": len(learned)}), encoding="utf-8")
    store = merged(old.path, pathlib.Path(a.new))
    from exp_cascades_0134 import seed_links
    seeds = seed_links(a.rules, store)
    span = record.months(*a.span)
    first = day_of(dt.date.fromisoformat(a.first_day))
    horizon = dt.datetime.fromtimestamp(span[-1].t1, UTC) + dt.timedelta(days=max(mine.LAGS) + 1)
    frame = Frame.from_store(store, horizon, mine.MIN_SOURCES, first)
    last_day = min(span[-1].d1 - 1, int(frame.day.max()))
    print(f"frame: {len(frame)} happenings, last day {date_of(last_day)} ({time.time() - t0:.0f} s)", flush=True)
    recs = {}
    for n, l in enumerate(learned + seeds):
        recs[l.id] = fresh.score(frame, l, span, last_day)
        if n % 250 == 0:
            print(f"  scored {n}/{len(learned) + len(seeds)} ({time.time() - t0:.0f} s)", flush=True)
    g = fresh.gate(learned, recs) if learned else {"passing": [], "per_root": {}}
    fresh.apply(learned, recs, g["passing"])
    for l in seeds:                                                     # a seed rule acts on its own record
        l.record = {**l.record, **{k: v for k, v in recs[l.id].items() if k != "firings"}}
        l.acts = bool(recs[l.id]["acts"])
    w0 = fresh.since(span[0])[1]
    alone = sorted((l for l in learned if l.record.get("acts_alone")), key=lambda l: -(l.record.get("skill") or 0))
    out = {"span": a.span, "last_day": str(date_of(last_day)), "learned": len(learned), "seed_rules": len(seeds),
           "window_months": fresh.WINDOW_MONTHS, "bootstrap": {"resamples": fresh.BOOT, "seed": fresh.SEED},
           "caps": {"history": record.HISTORY, "firings_a_month": record.FIRINGS},
           "frame_happenings": len(frame), "history_rows": history.count(store.db),
           "fired": sum(r["fired"] for r in recs.values()), "scored": sum(r["n"] for r in recs.values()),
           "gate": g, "said": fresh.said(learned, recs, g["passing"]),
           "acting": sorted(l.id for l in learned + seeds if l.acts),
           "learned_acting_alone": len(alone),
           "learned_acting_alone_top": [{"id": l.id, "text": l.text(), "record": l.record} for l in alone[:20]],
           "links_shown": [{"id": l.id, "text": l.text(), "p": l.p, "base": l.base, "record": l.record}
                           for l in learned + seeds if l.acts or l.origin != "learned"],
           "monthly_firings": dict(sorted(collections.Counter(f[0] for l in learned for f in recs[l.id]["firings"])
                                          .items())),
           "gdelt_counts_by_month": monthly_counts(store.db, date_of(w0).strftime("%Y-%m"), a.span[1]),
           "wall_s": round(time.time() - t0, 1)}
    with (old.path.parent / "links_1b.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for l in learned + seeds:
            f.write(json.dumps(l.to_dict(), ensure_ascii=False) + "\n")
    with (old.path.parent / "firings_1b.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for l in learned + seeds:
            f.write(json.dumps({"id": l.id, "root": fresh.b_root(l), "origin": l.origin, "acts": l.acts,
                                "firings": recs[l.id]["firings"]}) + "\n")
    log = pathlib.Path(a.log) if a.log else stamp("exp_cascades_0134_1b")
    log.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("learned", "fired", "scored", "acting", "learned_acting_alone")}, indent=1))
    print(json.dumps({"passing": g["passing"], "pooled": g.get("pooled"), "said": out["said"]}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("learn", "read"))
    ap.add_argument("--store")
    ap.add_argument("--new", help="2026's store (read)")
    ap.add_argument("--cutoff", default="2026-01-01")
    ap.add_argument("--span", nargs=2, default=("2026-01", "2026-11"))
    ap.add_argument("--first-day", default="2015-02-18")
    ap.add_argument("--rules", default=str(ROOT / "data" / "cascades" / "nick.rules"))
    ap.add_argument("--log", help="where the log goes; a trial names its own, so it never writes over a run's log")
    ap.add_argument("--trial", action="store_true", help="a synthetic store: no marker, the read may run again")
    a = ap.parse_args()
    if a.what == "read" and not a.new:
        sys.exit("read needs --new <2026's store>")
    (learn if a.what == "learn" else read)(a)


if __name__ == "__main__":
    main()
