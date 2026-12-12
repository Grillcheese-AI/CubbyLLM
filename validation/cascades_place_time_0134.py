"""validation/cascades_place_time_0134.py -- order 0134, step 1's place-and-time line, on a sample of the store's events.

    python validation/cascades_place_time_0134.py [--n 200] [--seed 0] [--raw] [--store <events.sqlite>]

Draws ``--n`` events of 0024's archive from the store and checks each against its source row (the archive's own row,
by GDELT's event id):
- **time:** a precision is set; the day is the source's ``Day``; the report time is the source's ``DATEADDED``, apart
  from the day it happened;
- **place:** the source names no place, or gives no coordinates -> the event's place is unknown, with no coordinates;
  else the precision is read from the name and the coordinates are the source's own, to the digit;
- **guessed:** an event with a known place whose source has none (the line: 0).

``--raw`` also fetches the 15-minute files the sampled events came from (GDELT's own, as 0024's poller did; about a
hundred files of ~100 KB) and checks the precision against GDELT's geo type, which 0024 did not keep.

Writes ``validation/logs/cascades_place_time_<date>.json``: the counts and the ids that failed. No text.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cubbyllm.cascades.places import GDELT_PRECISION, number, precision_of_name  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402

__wiring__ = "STANDALONE"

BASE = "https://data.gdeltproject.org/gdeltv2/"


def archive_rows(root: pathlib.Path) -> dict[str, dict]:
    out = {}
    for f in sorted((root / "gdelt").glob("*.events.jsonl")):
        for line in f.open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                out[r["id"]] = r
    return out


def check(e, src: dict) -> list[str]:
    bad = []
    if e.when.precision == "unknown" or not e.when.start:
        bad.append("time: no precision")
    if e.when.start.replace("-", "") != src.get("day"):
        bad.append("time: day differs from the source")
    if dt.datetime.fromisoformat(e.reported).strftime("%Y%m%d%H%M%S") != src.get("added"):
        bad.append("reported: differs from DATEADDED")
    named = bool(src.get("geo")) and number(src.get("lat")) is not None and number(src.get("lon")) is not None
    if not named:
        if e.place.known or e.place.lat is not None:
            bad.append("place: GUESSED (the source gives none)")
    else:
        if e.place.precision != precision_of_name(src["geo"], src.get("adm1", ""), src.get("geo_cc", "")):
            bad.append("place: precision differs from the name's")
        if (e.place.lat, e.place.lon) != (number(src["lat"]), number(src["lon"])):
            bad.append("place: coordinates differ from the source's")
    return bad


def raw_types(sample, src: dict, get) -> dict[str, str]:
    """GlobalEventID -> GDELT's action geo type, from the raw files the sampled events came from."""
    from cubbyllm.sources.news.gdelt import rows
    want = collections.defaultdict(set)
    for e in sample:
        s = src[e.provenance["row"]]
        name = "export" if s.get("stream", "en") == "en" else "translation.export"
        want[(s["file"], name)].add(e.provenance["row"])
    out = {}
    for (stamp, name), ids in sorted(want.items()):
        code, body = get(f"{BASE}{stamp}.{name}.CSV.zip", 60)
        if code != 200:
            continue
        for r in rows(body):
            if r and r[0] in ids:
                out[r[0]] = r[51]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--raw", action="store_true")
    ap.add_argument("--store")
    ap.add_argument("--archive")
    a = ap.parse_args()
    from validation.builders.build_cascade_events import archive_root
    store = EventStore(a.store) if a.store else EventStore()
    far = dt.datetime(2100, 1, 1, tzinfo=dt.timezone.utc)
    pool = [e for e in store.events(far, feed="gdelt") if e.provenance.get("via") == "0024-archive"]
    sample = random.Random(a.seed).sample(pool, min(a.n, len(pool)))
    src = archive_rows(archive_root(a.archive))
    fails = {e.id: check(e, src[e.provenance["row"]]) for e in sample}
    out = {"store_events": len(pool), "sample": len(sample), "seed": a.seed,
           "time_precision": dict(collections.Counter(e.when.precision for e in sample)),
           "place_precision": dict(collections.Counter(e.place.precision for e in sample)),
           "failed": {k: v for k, v in fails.items() if v},
           "guessed": sum(any("GUESSED" in b for b in v) for v in fails.values())}
    if a.raw:
        from cubby_serve.sources.news import get
        types = raw_types(sample, src, get)
        agree = [e.id for e in sample if e.provenance["row"] in types
                 and GDELT_PRECISION.get(types[e.provenance["row"]], "unknown") == e.place.precision]
        out["raw"] = {"found": len(types), "precision_agrees": len(agree),
                      "disagree": sorted(e.id for e in sample if e.provenance["row"] in types and e.id not in agree)}
    out["line"] = "met" if out["guessed"] == 0 and not out["failed"] else "missed"
    log = ROOT / "validation" / "logs" / f"cascades_place_time_{dt.date.today():%Y-%m-%d}.json"
    log.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
