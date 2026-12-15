"""validation/exp_cascades_0134_1c.py -- order 0134, step 1c (H-P9, months no run has seen): the links that act after
step 1b's read (root 19's 13), frozen with their records as of ``c762d5d``, read once on December 2026 and January 2027.

    python validation/exp_cascades_0134_1c.py freeze [--store <step 1's events.sqlite>]
    python validation/exp_cascades_0134_1c.py read --new <the two months' store> [--store <events_1b_read.sqlite>]
        [--span 2026-12 2027-01] [--first-day 2015-02-18] [--log <path>] [--trial]

1. **freeze**: the links that act in step 1b's read (``links_1b.jsonl`` beside the store) go, with their records,
   into ``data/cascades/links_1c_frozen.jsonl`` (committed); it refuses when they differ from the 1b log's acting list.
   Nothing is learned, mined or tuned again.
2. **read**, once: 1b's merged store (step 1's and 2026's) and the two months' are merged into a fourth file beside
   them (``events_1c_read.sqlite``; neither source is changed). Each frozen link is scored month by month as in 1b
   (``fresh.score``: the 24-month window, the burst baseline) and gated per B root (``fresh.gate``: step 1b's line and
   kill, unchanged). The links act as frozen, so right, wrong and refused (``fresh.said``) count what they say; each
   link's own record on the two months goes beside. A marker beside the store (``read_1c.json``), written before the
   read starts, refuses a second; ``--trial`` (a synthetic store) skips it.

The log, ``exp_cascades_0134_1c_<date>.json``: the gate, right, wrong and refused with the mean forecast, each link's
record, the firings by month and GDELT's counts by month over the window and the read. Every scored firing goes beside
the store (``firings_1c.jsonl``; data, not committed).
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
from exp_cascades_0134_1b import merged, monthly_counts, stamp  # noqa: E402

__wiring__ = "STANDALONE"

UTC = dt.timezone.utc
FROZEN = ROOT / "data" / "cascades" / "links_1c_frozen.jsonl"
LOG_1B = ROOT / "validation" / "logs" / "exp_cascades_0134_1b_2026-12-14.json"


def frozen(path: pathlib.Path = FROZEN) -> list[Link]:
    return [Link.from_dict(json.loads(x)) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def freeze(a) -> None:
    folder = (EventStore(a.store) if a.store else EventStore()).path.parent
    links = [json.loads(x) for x in (folder / "links_1b.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    acting = [l for l in links if l.get("acts")]
    want = sorted(json.loads(LOG_1B.read_text(encoding="utf-8"))["acting"])
    if sorted(l["id"] for l in acting) != want:
        sys.exit(f"the links that act in links_1b.jsonl differ from the 1b log's {len(want)}: nothing frozen")
    FROZEN.parent.mkdir(parents=True, exist_ok=True)
    with FROZEN.open("w", encoding="utf-8", newline="\n") as f:
        for l in sorted(acting, key=lambda l: l["id"]):
            f.write(json.dumps(l, ensure_ascii=False) + "\n")
    print(f"{len(acting)} links frozen ({sorted({fresh.b_root(Link.from_dict(l)) for l in acting})})")


def read(a) -> None:
    t0 = time.time()
    folder = EventStore().path.parent if not a.store else pathlib.Path(a.store).parent
    old = pathlib.Path(a.store) if a.store else folder / "events_1b_read.sqlite"
    marker = old.parent / "read_1c.json"
    if marker.exists() and not a.trial:
        sys.exit(f"step 1c's read has run ({marker.read_text(encoding='utf-8').strip()}): one read only")
    links = frozen(pathlib.Path(a.frozen))
    if not a.trial:
        marker.write_text(json.dumps({"started": dt.datetime.now(UTC).isoformat(timespec="seconds"),
                                      "span": a.span, "frozen": len(links)}), encoding="utf-8")
    store = merged(old, pathlib.Path(a.new), "events_1c_read")
    span = record.months(*a.span)
    horizon = dt.datetime.fromtimestamp(span[-1].t1, UTC) + dt.timedelta(days=max(mine.LAGS) + 1)
    frame = Frame.from_store(store, horizon, mine.MIN_SOURCES, day_of(dt.date.fromisoformat(a.first_day)))
    last_day = min(span[-1].d1 - 1, int(frame.day.max()))
    print(f"frame: {len(frame)} happenings, last day {date_of(last_day)} ({time.time() - t0:.0f} s)", flush=True)
    recs = {l.id: fresh.score(frame, l, span, last_day) for l in links}
    g = fresh.gate(links, recs)
    w0 = fresh.since(span[0])[1]
    out = {"span": a.span, "last_day": str(date_of(last_day)), "frozen": len(links),
           "window_months": fresh.WINDOW_MONTHS, "bootstrap": {"resamples": fresh.BOOT, "seed": fresh.SEED},
           "caps": {"history": record.HISTORY, "firings_a_month": record.FIRINGS}, "frame_happenings": len(frame),
           "fired": sum(r["fired"] for r in recs.values()), "scored": sum(r["n"] for r in recs.values()),
           "gate": g, "said": fresh.said(links, recs, g["passing"]),
           "links": [{"id": l.id, "text": l.text(), "frozen": {k: l.record.get(k) for k in ("skill", "skill_burst", "n")},
                      "read": {k: v for k, v in recs[l.id].items() if k != "firings"}} for l in links],
           "monthly_firings": dict(sorted(collections.Counter(f[0] for r in recs.values() for f in r["firings"])
                                          .items())),
           "gdelt_counts_by_month": monthly_counts(store.db, date_of(w0).strftime("%Y-%m"), a.span[1]),
           "wall_s": round(time.time() - t0, 1)}
    with (old.parent / "firings_1c.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for l in links:
            f.write(json.dumps({"id": l.id, "root": fresh.b_root(l), "firings": recs[l.id]["firings"]}) + "\n")
    log = pathlib.Path(a.log) if a.log else stamp("exp_cascades_0134_1c")
    log.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("frozen", "fired", "scored", "said")}, indent=1))
    print(json.dumps({"passing": g["passing"], "per_root": g["per_root"]}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("freeze", "read"))
    ap.add_argument("--store", help="freeze: step 1's store (links_1b.jsonl beside it); read: 1b's merged store")
    ap.add_argument("--new", help="the two months' store (read)")
    ap.add_argument("--frozen", default=str(FROZEN))
    ap.add_argument("--span", nargs=2, default=("2026-12", "2027-01"))
    ap.add_argument("--first-day", default="2015-02-18")
    ap.add_argument("--log", help="where the log goes; a trial names its own, so it never writes over a run's log")
    ap.add_argument("--trial", action="store_true", help="a synthetic store: no marker, the read may run again")
    a = ap.parse_args()
    if a.what == "read" and not a.new:
        sys.exit("read needs --new <the two months' store>")
    (freeze if a.what == "freeze" else read)(a)


if __name__ == "__main__":
    main()
