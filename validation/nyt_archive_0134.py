"""validation/nyt_archive_0134.py -- order 0134, step 1f: the New York Times' dated metadata as one long series
(Nick, 2026-12-16: "we have the nyt dataset we can also use"; his key found and his terms read, 2026-12-16). Internal
research only: nothing from the NYT is served, quoted, committed or used in a public build.

    python validation/nyt_archive_0134.py compact --held <folder of <year>_<month>.json> [--store <events.sqlite>]
    python validation/nyt_archive_0134.py fetch [--store ...] [--first 1851-09] [--last 2024-12] [--pause 12]
        [--per-run 480] [--days 1]

Both write one file a month, ``nyt/<year>_<MM>.jsonl.gz`` beside the store (the data disk), each line one record
kept compact: its date, headline, abstract, subject terms (name and value), section, type. No body text, snippet,
lead paragraph, byline or link is kept.

1. **compact**: the months already held (the Archive API's output, fetched 2025-12-12), read where they are; an
   empty file is not a held month.
2. **fetch**: each month not yet kept, one request to the Archive API (``/svc/archive/v1/<year>/<month>.json``), its
   key from ``validation/.env`` (``NYT_API_KEY``; never printed or logged: a failed request is logged by its status
   or its error's type only). The pace is the NYT's published one, as Nick read it (2026-12-16: "500 requests per
   day and 5 requests per minute ... sleep 12 seconds between calls"): one request each ``--pause`` (12) seconds, at
   most ``--per-run`` (480, a margin under 500) a day; ``--days`` batches, each 24 hours after the last one began;
   resumable; a 429 stops the run. 2026 is never fetched (held out), and the eras end in 2024.
"""
from __future__ import annotations

import argparse
import gzip
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades.store import EventStore  # noqa: E402
from exp_cascades_0134_1b import stamp  # noqa: E402

__wiring__ = "STANDALONE"

ARCHIVE = "https://api.nytimes.com/svc/archive/v1/{}/{}.json"
UA = "cubbyllm-research/0.1 (order 0134; internal research)"


def compact(rec: dict) -> dict:
    h = rec.get("headline") or {}
    return {"date": rec.get("pub_date"), "headline": h.get("main") if isinstance(h, dict) else h,
            "abstract": rec.get("abstract"), "section": rec.get("section_name"), "type": rec.get("type_of_material"),
            "keywords": [[k.get("name"), k.get("value")] for k in rec.get("keywords") or [] if isinstance(k, dict)]}


def months(first: str, last: str) -> list[tuple[int, int]]:
    (y, m), (ly, lm) = map(int, first.split("-")), map(int, last.split("-"))
    out = []
    while (y, m) <= (ly, lm):
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def write(out: pathlib.Path, y: int, m: int, recs: list[dict]) -> int:
    tmp = out / f"_{y}_{m:02d}.jsonl.gz"
    with gzip.open(tmp, "wt", encoding="utf-8", newline="\n") as fh:
        for r in recs:
            fh.write(json.dumps(compact(r), ensure_ascii=False) + "\n")
    tmp.replace(out / f"{y}_{m:02d}.jsonl.gz")                  # whole, or not there at all
    return len(recs)


def key_from(env: pathlib.Path) -> str:
    for line in env.read_text(encoding="utf-8").splitlines():
        if line.startswith("NYT_API_KEY="):
            return line.split("=", 1)[1].strip()
    sys.exit("NYT_API_KEY is not in validation/.env")


def run_compact(a, out: pathlib.Path) -> None:
    kept, empty = {}, []
    for f in sorted(pathlib.Path(a.held).glob("*_*.json")):
        y, m = map(int, f.stem.split("_"))
        recs = json.loads(f.read_text(encoding="utf-8"))
        recs = recs if isinstance(recs, list) else recs.get("response", {}).get("docs", [])
        if recs:
            kept[f"{y}-{m:02d}"] = write(out, y, m, recs)
        else:
            empty.append(f"{y}-{m:02d}")
    log = {"held_months": len(kept), "records": sum(kept.values()), "empty_files": empty,
           "bytes_kept": sum(p.stat().st_size for p in out.glob("*.jsonl.gz"))}
    (pathlib.Path(a.log) if a.log else stamp("nyt_archive_0134_compact")).write_text(
        json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(log, indent=1))


def run_fetch(a, out: pathlib.Path, get=None, sleep=time.sleep) -> dict:
    key = key_from(ROOT / "validation" / ".env") if get is None else "test"

    def default_get(url: str) -> tuple[int, bytes]:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b""
    get = get or default_get
    todo = [(y, m) for y, m in months(a.first, a.last) if y < 2026 and not (out / f"{y}_{m:02d}.jsonl.gz").exists()]
    t0, done, failed, stopped, n_bytes = time.time(), {}, {}, None, 0
    print(f"{len(todo)} months to fetch; at most {a.per_run} this run, one each {a.pause} s", flush=True)
    for i, (y, m) in enumerate(todo[:a.per_run]):
        if i:
            sleep(a.pause)
        try:
            code, body = get(ARCHIVE.format(y, m) + "?api-key=" + key)
        except Exception as e:                                      # noqa: BLE001 -- its type only: no URL, no key
            code, body = f"error ({type(e).__name__})", b""
        if code == 429:
            stopped = f"429 at {y}-{m:02d}: stopped, resumable"
            break
        if code != 200:
            failed[f"{y}-{m:02d}"] = code
            continue
        n_bytes += len(body)
        docs = json.loads(body).get("response", {}).get("docs", [])
        done[f"{y}-{m:02d}"] = write(out, y, m, docs)
        if len(done) % 25 == 0:
            print(f"  {len(done)} months ({time.time() - t0:.0f} s)", flush=True)
    log = {"months_left_before": len(todo), "fetched": len(done), "records": sum(done.values()),
           "empty_months": sorted(k for k, v in done.items() if not v), "failed": failed, "stopped": stopped,
           "bytes_received": n_bytes, "pause_s": a.pause, "per_run": a.per_run,
           "kept_months_now": len(list(out.glob("*.jsonl.gz"))), "wall_s": round(time.time() - t0, 1)}
    (pathlib.Path(a.log) if a.log else stamp("nyt_archive_0134_fetch")).write_text(
        json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "empty_months"}, indent=1))
    return log


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("compact", "fetch"))
    ap.add_argument("--store")
    ap.add_argument("--held")
    ap.add_argument("--first", default="1851-09")
    ap.add_argument("--last", default="2024-12")
    ap.add_argument("--pause", type=float, default=12)
    ap.add_argument("--per-run", type=int, default=480)
    ap.add_argument("--days", type=int, default=1, help="daily batches, each 24 h after the last began")
    ap.add_argument("--log")
    a = ap.parse_args()
    out = (EventStore(a.store) if a.store else EventStore()).path.parent / "nyt"
    out.mkdir(exist_ok=True)
    if a.cmd == "compact":
        return run_compact(a, out)
    for day in range(a.days):
        t0 = time.time()
        log = run_fetch(a, out)
        if log["stopped"] or not log["months_left_before"] - log["fetched"] or day == a.days - 1:
            break
        time.sleep(max(0.0, 24 * 3600 + 60 - (time.time() - t0)))


if __name__ == "__main__":
    main()
