"""validation/exp_cascades_0134.py -- order 0134, step 1's gate (H-P9): links learned before 2024, scored on 2024 and
2025 month by month with no look-ahead; Nick's seed rules each on their own record.

    python validation/exp_cascades_0134.py [--store <events.sqlite>] [--cutoff 2024-01-01] [--span 2024-01 2025-12]
        [--first-day 2015-02-18] [--rules data/cascades/nick.rules] [--min-sources 2]

1. **Learn** (``mine.learn``): from what the store holds reported before ``--cutoff``.
2. **Score** (``record.score``): every learned link and every seed rule over the span; the frame holds what was
   reported up to the span's end plus the longest window, and each month's forecast reads only what was reported
   before the month began. ``--first-day`` is the data's first day (control windows before it are no windows).
3. **Read** (``record.pooled``): the learned links' firings pooled per B kind (the kinds with >= 20 firings) and over
   all of them. Pass: pooled Brier skill >= 0.05. Kill: <= 0 (then no learned link acts: ``apply_verdict``; each
   keeps its own record and ``acts_alone``). ``--apply-verdict <log>`` applies the rule to an earlier run's outputs.

Writes ``validation/logs/exp_cascades_0134_<date>.json`` (counts, the pooled records, every seed rule and every learned
link that acts with its text and record, the monthly counts, the verdict); beside the store (data, not committed): the
learned links as soon as they are learned (``links_learned.jsonl``; ``--learned`` scores them again without learning)
and every link with its record (``links.jsonl``).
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

from cubbyllm.cascades import history, mine, record  # noqa: E402
from cubbyllm.cascades.link import Link  # noqa: E402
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
    ap.add_argument("--learned", help="links_learned.jsonl from an earlier run: score them, do not learn again")
    ap.add_argument("--rules", default=str(ROOT / "data" / "cascades" / "nick.rules"))
    ap.add_argument("--min-sources", type=int, default=mine.MIN_SOURCES)
    ap.add_argument("--log", help="where the log goes (default: validation/logs/exp_cascades_0134_<date>.json); a "
                    "trial run names its own, so it never writes over a run's log")
    ap.add_argument("--apply-verdict", metavar="LOG", help="read an earlier run's log and links.jsonl again under the "
                    "verdict's rule (a kill: no learned link acts), without scoring again")
    a = ap.parse_args()
    t0 = time.time()
    store = EventStore(a.store) if a.store else EventStore()
    if a.apply_verdict:
        return reread(pathlib.Path(a.apply_verdict), store.path.parent / "links.jsonl")
    cut = dt.datetime.fromisoformat(a.cutoff).replace(tzinfo=UTC)
    first = day_of(dt.date.fromisoformat(a.first_day)) if a.first_day else None
    learned_path = store.path.parent / "links_learned.jsonl"
    if a.learned:
        learned = [Link.from_dict(json.loads(x))
                   for x in pathlib.Path(a.learned).read_text(encoding="utf-8").splitlines() if x.strip()]
        print(f"learned: {len(learned)} links read from {a.learned}", flush=True)
    else:
        learned = mine.learn(store, cut, first, log=lambda m: print(m, flush=True))
        with learned_path.open("w", encoding="utf-8", newline="\n") as f:        # kept before scoring
            for l in learned:
                f.write(json.dumps(l.to_dict(), ensure_ascii=False) + "\n")
        print(f"learned: {len(learned)} links ({time.time() - t0:.0f} s), kept in {learned_path}", flush=True)
    seeds = seed_links(a.rules, store)
    span = record.months(*a.span)
    last = span[-1]
    horizon = dt.datetime.fromtimestamp(last.t1, UTC) + dt.timedelta(days=max(mine.LAGS) + 1)
    frame = Frame.from_store(store, horizon, a.min_sources, first)
    last_day = min(last.d1 - 1, int(frame.day.max()) if len(frame) else last.d1 - 1)
    print(f"frame: {len(frame)} happenings ({time.time() - t0:.0f} s)", flush=True)
    recs = {}
    for n, l in enumerate(learned + seeds):
        recs[l.id] = record.score(frame, l, span, last_day)
        if n % 500 == 0:
            print(f"  scored {n}/{len(learned) + len(seeds)} ({time.time() - t0:.0f} s)", flush=True)
    for l in learned + seeds:
        l.record = {**l.record, **{k: v for k, v in recs[l.id].items() if k != "firings"}}
        l.acts = recs[l.id]["acts"]
    monthly = collections.Counter(f[0] for l in learned for f in recs[l.id]["firings"])
    by_b = collections.Counter(record.b_kind(l) for l in learned)
    out = {"store": {"events": store.count(), "history": history.count(store.db), "worlds": store.worlds()},
           "cutoff": a.cutoff, "span": list(a.span), "first_day": a.first_day,
           "caps": {"history": record.HISTORY, "firings_a_month": record.FIRINGS},
           "learned_by_b_kind": dict(sorted(by_b.items())),
           "fired": sum(r["fired"] for r in recs.values()), "scored": sum(r["n"] for r in recs.values()),
           "frame_happenings": len(frame), "learned": len(learned), "seed_rules": len(seeds),
           "pooled_learned": record.pooled(learned, recs) if learned else {"verdict": "void (no learned link)"},
           "monthly_firings": dict(sorted(monthly.items())), "wall_s": round(time.time() - t0, 1)}
    out["verdict"] = out["pooled_learned"]["verdict"]
    log = (pathlib.Path(a.log) if a.log
           else ROOT / "validation" / "logs" / f"exp_cascades_0134_{dt.date.today():%Y-%m-%d}.json")
    write(out, learned, seeds, store.path.parent / "links.jsonl", log)


def apply_verdict(verdict: str, learned: list) -> None:
    """The order's kill line: pooled skill at or below 0, no learned link acts. Each keeps its own record, and what it
    alone would have done (``record["acts_alone"]``)."""
    for l in learned:
        l.record["acts_alone"] = l.record.get("acts_alone", l.acts)
        if verdict.startswith("kill"):
            l.acts = False


def write(out: dict, learned: list, seeds: list, links_path: pathlib.Path, log: pathlib.Path) -> None:
    apply_verdict(out["verdict"], learned)
    alone = sorted((l for l in learned if l.record.get("acts_alone")), key=lambda l: -(l.record.get("skill") or 0))
    shown = [l for l in learned + seeds if l.acts or l.origin != "learned"]   # every seed rule; learned ones that act
    out.pop("links_shown", None)
    out.update({"acting": sorted(l.id for l in learned + seeds if l.acts),
                "learned_acting_alone": len(alone),
                "learned_acting_alone_top": [{"id": l.id, "text": l.text(), "record": l.record} for l in alone[:20]],
                "links_shown": [{"id": l.id, "text": l.text(), "p": l.p, "base": l.base, "episodes": l.episodes,
                                 "record": l.record} for l in shown]})
    with links_path.open("w", encoding="utf-8", newline="\n") as f:
        for l in learned + seeds:
            f.write(json.dumps(l.to_dict(), ensure_ascii=False) + "\n")
    log.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("learned", "seed_rules", "verdict", "acting", "learned_acting_alone")},
                     indent=1))


def reread(log: pathlib.Path, links_path: pathlib.Path) -> None:
    """``--apply-verdict``: an earlier run's log and links read again under the verdict's rule (no new scoring)."""
    out = json.loads(log.read_text(encoding="utf-8"))
    links = [Link.from_dict(json.loads(x)) for x in links_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    write(out, [l for l in links if l.origin == "learned"], [l for l in links if l.origin != "learned"],
          links_path, log)


if __name__ == "__main__":
    main()
