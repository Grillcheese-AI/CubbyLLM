"""validation/builders/build_cascade_events.py -- dated events into order 0134's store (``cubbyllm/cascades/store.py``).

    python validation/builders/build_cascade_events.py --archive [<0024's archive root>]
    python validation/builders/build_cascade_events.py --gdelt-history 2015-02-18 2025-12-31 --approved "<Nick's yes>"
    python validation/builders/build_cascade_events.py --ucdp <GED csv> [--release annual|candidate]
    (each takes --store <events.sqlite>; the default is the store's own place)

- ``--archive``: 0024's GDELT rows (``<root>/gdelt/*.events.jsonl``; the root defaults to ``$CUBBY_NEWS_ARCHIVE``,
  else ``$CUBBY_WORLDS/news``). Every row is kept (0024 kept only what touches Canada or a name a world holds).
- ``--gdelt-history``: GDELT 2.0's 15-minute ``export`` files over a span of days, fetched with the news poller's
  name (``cubby_serve.sources.news.get``), at most ``--threads`` (6) at a time, each read and dropped: events with
  2+ sources go to the store; every event adds to ``gdelt_counts`` (day, CAMEO code, country, region), for base
  rates. ``gdelt_taken`` lists the files taken, so a rerun resumes. **Nick's yes first** (38.2 GB for 2015-2025,
  measured 2026-12-11): it refuses without ``--approved``.
- ``--ucdp``: a GED csv read with ``read_ucdp.from_ged`` (its report time after UCDP's release).

Prints and writes ``validation/logs/cascade_events_<date>.json``: counts by feed, world and precision. No text.

Wired: STANDALONE (a data builder).
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import csv
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from cubbyllm.cascades.read_gdelt import from_archive, from_raw  # noqa: E402
from cubbyllm.cascades.read_ucdp import from_ged  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402

__wiring__ = "STANDALONE"

BASE = "https://data.gdeltproject.org/gdeltv2/"
MIN_SOURCES = 2
EXTRA = """
CREATE TABLE IF NOT EXISTS gdelt_taken(stamp TEXT PRIMARY KEY, status INTEGER, rows INTEGER, kept INTEGER);
CREATE TABLE IF NOT EXISTS gdelt_counts(day INTEGER, code TEXT, country TEXT, region TEXT, n INTEGER,
  PRIMARY KEY(day, code, country, region));
"""


def archive_root(arg: str | None) -> pathlib.Path:
    from cubbyllm.local_paths import value
    if arg:
        return pathlib.Path(arg)
    if value("CUBBY_NEWS_ARCHIVE"):
        return pathlib.Path(value("CUBBY_NEWS_ARCHIVE"))
    return pathlib.Path(value("CUBBY_WORLDS")) / "news"


def from_archive_files(root: pathlib.Path):
    for f in sorted((root / "gdelt").glob("*.events.jsonl")):
        for line in f.open(encoding="utf-8"):
            if line.strip():
                e = from_archive(json.loads(line))
                if e is not None:
                    yield e


def stamps(first: dt.date, last: dt.date):
    t = dt.datetime(first.year, first.month, first.day)
    end = dt.datetime(last.year, last.month, last.day) + dt.timedelta(days=1)
    while t < end:
        yield t.strftime("%Y%m%d%H%M%S")
        t += dt.timedelta(minutes=15)


def take(store: EventStore, stamp: str, code: int, body: bytes) -> tuple[int, int]:
    from cubbyllm.sources.news.gdelt import rows
    if code != 200:
        store.db.execute("INSERT OR REPLACE INTO gdelt_taken VALUES (?,?,0,0)", (stamp, code))
        return 0, 0
    keep, counts, n = [], collections.Counter(), 0
    for r in rows(body):
        e = from_raw(r, stamp)
        if e is None:
            continue
        n += 1
        counts[(e.when.day(), e.kind.code, e.place.country, e.place.region)] += 1
        if e.n_sources >= MIN_SOURCES:
            keep.append(e)
    kept = store.add(keep)
    store.db.executemany("INSERT INTO gdelt_counts VALUES (?,?,?,?,?) ON CONFLICT(day, code, country, region) "
                         "DO UPDATE SET n = n + excluded.n", [(*k, v) for k, v in counts.items()])
    store.db.execute("INSERT OR REPLACE INTO gdelt_taken VALUES (?,?,?,?)", (stamp, code, n, kept))
    store.db.commit()
    return n, kept


def history(store: EventStore, first: dt.date, last: dt.date, threads: int, log=print) -> dict:
    from cubby_serve.sources.news import get
    store.db.executescript(EXTRA)
    done = {s for (s,) in store.db.execute("SELECT stamp FROM gdelt_taken WHERE status IN (200, 404)")}
    todo = [s for s in stamps(first, last) if s not in done]
    log(f"gdelt history: {len(todo)} files to take ({len(done)} taken before)")
    rows = kept = 0
    with cf.ThreadPoolExecutor(max_workers=threads) as pool:
        for c in range(0, len(todo), 10 * threads):              # a chunk at a time: fetched bodies never pile up
            chunk = todo[c:c + 10 * threads]
            for s, (code, body) in zip(chunk, pool.map(lambda s: get(f"{BASE}{s}.export.CSV.zip", 60), chunk)):
                n, kp = take(store, s, code, body)
                rows += n; kept += kp
            if (c // (10 * threads)) % 50 == 0:
                log(f"  {chunk[-1]}: {c + len(chunk)}/{len(todo)} files, {rows} rows read, {kept} kept")
    return {"files": len(todo), "rows": rows, "kept": kept}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store")
    ap.add_argument("--archive", nargs="?", const="", default=None)
    ap.add_argument("--gdelt-history", nargs=2, metavar=("FIRST", "LAST"))
    ap.add_argument("--approved", help="Nick's yes for the download, quoted")
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--ucdp")
    ap.add_argument("--release", default="annual", choices=("annual", "candidate"))
    a = ap.parse_args()
    store = EventStore(a.store) if a.store else EventStore()
    out = {"store_before": store.count()}
    if a.archive is not None:
        root = archive_root(a.archive or None)
        out["archive_added"] = store.add(from_archive_files(root))
    if a.gdelt_history:
        if not a.approved:
            sys.exit("GDELT's history is Nick's yes (38.2 GB for 2015-2025): pass --approved \"<his words>\"")
        f, l = (dt.date.fromisoformat(x) for x in a.gdelt_history)
        out["gdelt_history"] = history(store, f, l, min(a.threads, 6))
    if a.ucdp:
        with open(a.ucdp, encoding="utf-8", newline="") as fh:
            out["ucdp_added"] = store.add(e for e in (from_ged(r, a.release) for r in csv.DictReader(fh)) if e)
    out["store_after"] = store.count()
    out["worlds"] = store.worlds()
    out["precision"] = dict(store.db.execute("SELECT precision_place, COUNT(*) FROM events GROUP BY 1").fetchall())
    out["by_feed"] = dict(store.db.execute("SELECT feed, COUNT(*) FROM events GROUP BY 1").fetchall())
    log = ROOT / "validation" / "logs" / f"cascade_events_{dt.date.today():%Y-%m-%d}.json"
    log.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
