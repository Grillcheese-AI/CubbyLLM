"""validation/exp_cascades_0134.py -- order 0134, step 1's gate (H-P9): links learned before 2024, scored on 2024 and
2025 month by month with no look-ahead; Nick's seed rules each on their own record.

    python validation/exp_cascades_0134.py [--store <events.sqlite>] [--cutoff 2024-01-01] [--span 2024-01 2025-12]
        [--first-day 2015-02-18] [--rules data/cascades/nick.rules] [--min-sources 2]

1. **Learn** (``mine.learn``): from what the store holds reported before ``--cutoff``.
2. **Score** (``record.score``): every learned link and every seed rule over the span; the frame holds what was
   reported up to the span's end plus the longest window, and each month's forecast reads only what was reported
   before the month began. ``--first-day`` is the data's first day (control windows before it are no windows).
3. **Read** (``record.pooled``): the learned links' firings pooled per B kind (the kinds with >= 20 firings) and over
   all of them. Pass: pooled Brier skill >= 0.05. Kill: <= 0 (then no learned link acts).

Writes ``validation/logs/exp_cascades_0134_<date>.json`` (counts, each link's text and record without its firings,
the monthly counts, the verdict) and the links with their records to ``links.jsonl`` beside the store (data).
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

from cubbyllm.cascades import mine, record  # noqa: E402
from cubbyllm.cascades.event import day_of  # noqa: E402
from cubbyllm.cascades.frame import Frame  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402

__wiring__ = "STANDALONE"

UTC = dt.timezone.utc


def seed_links(path: str | None, store) -> list:
    if not path or not pathlib.Path(path).exists():
        return []
    from cubbyllm.cascades.seed_rules import read
    return read(pathlib.Path(path).read_text(encoding="utf-8"), store.gazetteer(), store.actor_countries())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--store")
    ap.add_argument("--cutoff", default="2024-01-01")
    ap.add_argument("--span", nargs=2, default=("2024-01", "2025-12"))
    ap.add_argument("--first-day")
    ap.add_argument("--rules", default=str(ROOT / "data" / "cascades" / "nick.rules"))
    ap.add_argument("--min-sources", type=int, default=mine.MIN_SOURCES)
    a = ap.parse_args()
    t0 = time.time()
    store = EventStore(a.store) if a.store else EventStore()
    cut = dt.datetime.fromisoformat(a.cutoff).replace(tzinfo=UTC)
    first = day_of(dt.date.fromisoformat(a.first_day)) if a.first_day else None
    learned = mine.learn(store, cut, first, log=print)
    seeds = seed_links(a.rules, store)
    span = record.months(*a.span)
    last = span[-1]
    horizon = dt.datetime.fromtimestamp(last.t1, UTC) + dt.timedelta(days=max(mine.LAGS) + 1)
    frame = Frame.from_store(store, horizon, a.min_sources, first)
    last_day = min(last.d1 - 1, int(frame.day.max()) if len(frame) else last.d1 - 1)
    recs = {l.id: record.score(frame, l, span, last_day) for l in learned + seeds}
    for l in learned + seeds:
        l.record = {**l.record, **{k: v for k, v in recs[l.id].items() if k != "firings"}}
        l.acts = recs[l.id]["acts"]
    monthly = collections.Counter(f[0] for l in learned for f in recs[l.id]["firings"])
    out = {"store": {"events": store.count(), "worlds": store.worlds()}, "cutoff": a.cutoff, "span": list(a.span),
           "frame_happenings": len(frame), "learned": len(learned), "seed_rules": len(seeds),
           "pooled_learned": record.pooled(learned, recs) if learned else {"verdict": "void (no learned link)"},
           "acting": sorted(l.id for l in learned + seeds if l.acts), "monthly_firings": dict(sorted(monthly.items())),
           "links": [{"id": l.id, "text": l.text(), "p": l.p, "base": l.base, "episodes": l.episodes,
                      "record": l.record} for l in learned + seeds],
           "wall_s": round(time.time() - t0, 1)}
    out["verdict"] = out["pooled_learned"]["verdict"]
    with (store.path.parent / "links.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for l in learned + seeds:
            f.write(json.dumps(l.to_dict(), ensure_ascii=False) + "\n")
    log = ROOT / "validation" / "logs" / f"exp_cascades_0134_{dt.date.today():%Y-%m-%d}.json"
    log.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("learned", "seed_rules", "verdict", "acting", "wall_s")}, indent=1))


if __name__ == "__main__":
    main()
