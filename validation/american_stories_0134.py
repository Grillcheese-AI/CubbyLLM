"""validation/american_stories_0134.py -- order 0134, step 1f: US newspapers' headlines, 1770 to 1964, as one more
long series (Cowork, 2026-12-16, 07:11: American Stories rather than the Library of Congress's page text; Nick,
2026-12-16: "stream every year and keep only dates and headlines").

    python validation/american_stories_0134.py [--store <events.sqlite>] [--years 1770 1964] [--workers 3]

American Stories (Melissa Dell, Jacob Carlson, Tom Bryan, Emily Silcock, Abhishek Arora, Zejiang Shen, Luca
D'Amico-Wong, Quan Le, Pablo Querubin and Leander Heldring, 2023, arXiv:2308.12477, as its card asks to be cited;
CC BY 4.0) is the article-level text of the Library of Congress's Chronicling America scans
(public domain), one ``faro_<year>.tar.gz`` a year on Hugging Face (340 GB in all), each holding one JSON a page scan
whose file name starts with the page's date. Each year's file is streamed once, never stored: of each article only
its date and its headline are kept (an empty headline is skipped), to ``american_stories/<year>.jsonl.gz`` beside the
store, one ``[date, headline]`` a line; no article text, byline, newspaper or layout is kept. A year is written whole
or not at all (resumable by year); a stream cut off is tried again twice. The log
``american_stories_0134_<date>.json``: per year, the scans and articles read, the headlines kept, the bytes
streamed.
"""
from __future__ import annotations

import argparse
import gzip
import json
import multiprocessing as mp
import pathlib
import sys
import tarfile
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

__wiring__ = "STANDALONE"

URL = "https://huggingface.co/datasets/dell-research-harvard/AmericanStories/resolve/main/faro_{}.tar.gz"
UA = "cubbyllm-research/0.1 (order 0134; internal research)"


class Counted:
    """A stream that counts the bytes read through it."""

    def __init__(self, raw):
        self.raw, self.n = raw, 0

    def read(self, size=-1):
        b = self.raw.read(size)
        self.n += len(b)
        return b


def headlines(stream) -> tuple[list[list[str]], dict]:
    """[date, headline] for every article with a headline in a year's tar stream, and the counts."""
    out, scans, articles, bad = [], 0, 0, 0
    with tarfile.open(fileobj=stream, mode="r|gz") as tar:
        for m in tar:
            if not m.isfile() or not m.name.endswith(".json"):
                continue
            f = tar.extractfile(m)
            try:
                data = json.loads(f.read().decode("utf-8"))
            except Exception:                                           # noqa: BLE001 -- counted, as the loader does
                bad += 1
                continue
            if not isinstance(data, dict) or "full articles" not in data:
                continue
            scans += 1
            date = m.name.split("/")[-1].split("_")[0]
            for a in data["full articles"]:
                articles += 1
                h = " ".join((a.get("headline") or "").split())
                if h:
                    out.append([date, h])
    return out, {"scans": scans, "articles": articles, "unreadable_scans": bad, "headlines": len(out)}


def one_year(args) -> dict:
    y, out = args
    dest = out / f"{y}.jsonl.gz"
    if dest.exists():
        return {"year": y, "skipped": "kept already"}
    t0, err = time.time(), None
    for attempt in range(3):
        try:
            req = urllib.request.Request(URL.format(y), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                c = Counted(r)
                rows, counts = headlines(c)
            tmp = out / f"_{y}.jsonl.gz"
            with gzip.open(tmp, "wt", encoding="utf-8", newline="\n") as fh:
                for row in rows:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            tmp.replace(dest)                                           # whole, or not there at all
            return {"year": y, **counts, "bytes_streamed": c.n, "bytes_kept": dest.stat().st_size,
                    "attempts": attempt + 1, "wall_s": round(time.time() - t0, 1)}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"year": y, "skipped": "no file for this year"}
            err = f"HTTP {e.code}"
        except Exception as e:                                          # noqa: BLE001 -- a cut stream: tried again
            err = type(e).__name__
        time.sleep(30)
    return {"year": y, "failed": err}


def main() -> None:
    from cubbyllm.cascades.store import EventStore
    from exp_cascades_0134_1b import stamp
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--store")
    ap.add_argument("--years", nargs=2, type=int, default=(1770, 1964))
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--log")
    a = ap.parse_args()
    out = (EventStore(a.store) if a.store else EventStore()).path.parent / "american_stories"
    out.mkdir(exist_ok=True)
    years = list(range(a.years[0], a.years[1] + 1))
    t0, res = time.time(), []
    with mp.Pool(a.workers) as pool:
        for r in pool.imap_unordered(one_year, [(y, out) for y in years]):
            res.append(r)
            print(json.dumps(r), flush=True)
    res.sort(key=lambda r: r["year"])
    done = [r for r in res if "headlines" in r]
    log = {"years": a.years, "workers": a.workers, "read": len(done),
           "headlines": sum(r["headlines"] for r in done), "articles": sum(r["articles"] for r in done),
           "gb_streamed": round(sum(r["bytes_streamed"] for r in done) / 1e9, 2),
           "gb_kept": round(sum(r["bytes_kept"] for r in done) / 1e9, 3),
           "failed": {r["year"]: r["failed"] for r in res if "failed" in r},
           "skipped": {r["year"]: r["skipped"] for r in res if "skipped" in r},
           "per_year": done, "wall_s": round(time.time() - t0, 1)}
    (pathlib.Path(a.log) if a.log else stamp("american_stories_0134")).write_text(
        json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "per_year"}, indent=1))


if __name__ == "__main__":
    main()
