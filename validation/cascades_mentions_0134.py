"""validation/cascades_mentions_0134.py -- order 0134, step 4 (item 11, read through GDELT's mentions; Nick, 2026-12-16,
"perfect that will help a lot", on GDELT 2.0's codebook and its mentions files): up to two reports of each B episode
from different sites, from every article GDELT saw mention the event, where the export row names only its first.

    python validation/cascades_mentions_0134.py pick [--store <step 1's events.sqlite>] [--threads 4] [--seed 0]
    python validation/cascades_mentions_0134.py fetch [--store ...] [--threads 4] [--timeout 20]

1. **pick**: for each export row ``cascades_pages_0134.py pick`` chose (``pages_pick.jsonl``), the mentions file its
   report stamp names (``<stamp>.mentions.CSV.zip``: every article in that 15-minute update that mentions an event).
   The event's web mentions (MentionType 1) published before the cutoff (MentionTimeDate) are pooled over the
   episode's rows; one a site (``site_of``: registrable domains, mirrors folded), its most confident mention, then
   the earliest; of those sites, up to 2 (seed 0). Written beside the store (``mentions_pick.jsonl``); the log
   ``cascades_mentions_0134_pick_<date>.json`` (mentions, sites and GDELT's confidence per episode, the bytes).
2. **fetch**: every distinct URL picked, once, through 0093's fetcher as the export read does
   (``cascades_pages_0134_read.page_of``): records to ``mentions_read.jsonl`` keyed by the URL's hash, pages to
   ``pages_m/``, gzipped; resumable. A URL the export read already fetched is not fetched again. The log
   ``cascades_mentions_0134_fetch_<date>.json``.

``cascades_causes_0134.py --source mentions`` reads them as it reads the export rows' pages.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import csv
import hashlib
import io
import json
import pathlib
import sys
import time
import zipfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades.store import EventStore  # noqa: E402
from cascades_pages_0134_read import page_of, summary  # noqa: E402
from exp_cascades_0134_1b import stamp  # noqa: E402

__wiring__ = "STANDALONE"

MENTIONS = "https://data.gdeltproject.org/gdeltv2/{}.mentions.CSV.zip"
CUTOFF = "20260101000000"
REPORTS = 2
# GDELT 2.0 mentions columns (codebook V2.0)
EVENT, MENTION_TIME, TYPE, URL, SENTENCE, RAW, CONF = 0, 2, 3, 5, 6, 10, 11


def key_of(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]


def mentions_in(body: bytes, gids: set[int], cutoff: str = CUTOFF) -> dict[int, list[dict]]:
    """{gid: [mention]} for the web mentions of ``gids`` in one mentions file, published before ``cutoff``."""
    from cubbyllm.sources.web_pages import site_of
    want, out = {str(g) for g in gids}, collections.defaultdict(list)
    z = zipfile.ZipFile(io.BytesIO(body))
    with z.open(z.namelist()[0]) as f:
        for r in csv.reader(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), delimiter="\t"):
            if len(r) > CONF and r[EVENT] in want and r[TYPE] == "1" and r[MENTION_TIME] < cutoff:
                site = site_of(r[URL])
                if site:
                    out[int(r[EVENT])].append({"url": r[URL], "site": site, "time": r[MENTION_TIME],
                                               "sentence": int(r[SENTENCE] or 0), "raw": int(r[RAW] or 0),
                                               "conf": int(r[CONF] or 0)})
    return out


def two_sites(ms: list[dict], rng) -> list[dict]:
    """One mention a site (the most confident, then the earliest), then up to ``REPORTS`` sites chosen with ``rng``."""
    best = {}
    for m in sorted(ms, key=lambda m: (-m["conf"], m["time"], m["url"])):
        best.setdefault(m["site"], m)
    names = sorted(best)
    if len(names) > REPORTS:
        names = [names[i] for i in sorted(rng.choice(len(names), REPORTS, replace=False))]
    return [best[s] for s in names]


def _file(st: str, gids: set[int]) -> tuple[str, int, int, dict]:
    from cubby_serve.sources.news import get
    try:
        code, body = get(MENTIONS.format(st), 60)
    except Exception:                                                   # noqa: BLE001 -- counted as not fetched
        code, body = 0, b""
    try:
        got = mentions_in(body, gids) if code == 200 else {}
    except Exception:                                                   # noqa: BLE001 -- a bad zip: counted
        code, got = -1, {}
    return st, code, len(body), got


def pick(a) -> None:
    t0 = time.time()
    folder = (EventStore(a.store) if a.store else EventStore()).path.parent
    rows = [json.loads(x) for x in (folder / "pages_pick.jsonl").read_text(encoding="utf-8").splitlines() if x]
    by_stamp = collections.defaultdict(set)
    for p in rows:
        by_stamp[p["stamp"]].add(p["gid"])
    found, status, size = {}, collections.Counter(), 0
    with cf.ThreadPoolExecutor(a.threads) as pool:
        for n, (st, code, nb, got) in enumerate(pool.map(lambda kv: _file(*kv), sorted(by_stamp.items())), 1):
            status[code] += 1
            size += nb
            found.update(got)
            if n % 200 == 0:
                print(f"  {n}/{len(by_stamp)} files ({time.time() - t0:.0f} s)", flush=True)
    episodes = collections.defaultdict(list)
    for p in rows:
        episodes[(p["link"], p["episode"])].append(p)
    rng, out, per_ep = np.random.default_rng(a.seed), [], []
    for (lid, ep), ps in sorted(episodes.items()):
        ms = [m for p in ps for m in found.get(p["gid"], [])]
        per_ep.append((len(ms), len({m["site"] for m in ms})))
        for m in two_sites(ms, rng):
            out.append({"link": lid, "episode": ep, "gid": ps[0]["gid"], "b": ps[0]["b"], "b_day": ps[0]["b_day"],
                        "key": key_of(m["url"]), **m})
    with (folder / "mentions_pick.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in out:
            fh.write(json.dumps(r) + "\n")
    sites = collections.Counter(min(s, 3) for _, s in per_ep)
    log = {"cutoff": CUTOFF, "seed": a.seed, "files": len(by_stamp), "file_status": dict(status), "bytes": size,
           "episodes": len(per_ep), "episodes_by_sites": {"0": sites[0], "1": sites[1], "2": sites[2], "3+": sites[3]},
           "mentions_median": float(np.median([m for m, _ in per_ep])) if per_ep else None,
           "reports": len(out), "distinct_urls": len({r["key"] for r in out}),
           "confidence": dict(sorted(collections.Counter(r["conf"] for r in out).items())),
           "in_raw_text": sum(r["raw"] for r in out), "wall_s": round(time.time() - t0, 1)}
    path = pathlib.Path(a.log) if a.log else stamp("cascades_mentions_0134_pick")
    path.write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(log, indent=1))


def fetch(a) -> None:
    t0 = time.time()
    folder = (EventStore(a.store) if a.store else EventStore()).path.parent
    picks = [json.loads(x) for x in (folder / "mentions_pick.jsonl").read_text(encoding="utf-8").splitlines() if x]
    out, pages = folder / "mentions_read.jsonl", folder / "pages_m"
    pages.mkdir(exist_ok=True)
    done = {json.loads(x)["key"] for x in out.read_text(encoding="utf-8").splitlines() if x} if out.exists() else set()
    if (folder / "pages_read.jsonl").exists():                          # a URL the export read fetched is not again
        done |= {key_of(r["url"]) for r in map(json.loads, (folder / "pages_read.jsonl").read_text(
            encoding="utf-8").splitlines()) if r.get("url")}
    todo = list({p["key"]: p for p in picks if p["key"] not in done}.values())
    print(f"{len({p['key'] for p in picks})} distinct URLs; {len(done)} already fetched; {len(todo)} to fetch",
          flush=True)

    def one(p):
        r = {k: p[k] for k in ("key", "gid", "site", "b_day", "url", "conf")}
        return dict(r, export_bytes=0, **page_of(p["url"], pages / f"{p['key']}.html.gz", a.timeout))
    with out.open("a", encoding="utf-8", newline="\n") as fh, cf.ThreadPoolExecutor(a.threads) as pool:
        for n, r in enumerate(pool.map(one, todo), 1):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            if n % 200 == 0:
                print(f"  {n}/{len(todo)} ({time.time() - t0:.0f} s)", flush=True)
    recs = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x]
    log = dict(summary(recs), threads=a.threads, timeout_s=a.timeout, wall_s_this_run=round(time.time() - t0, 1))
    log.pop("export_files"), log.pop("export_bytes")
    path = pathlib.Path(a.log) if a.log else stamp("cascades_mentions_0134_fetch")
    path.write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(log, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("pick", "fetch"):
        s = sub.add_parser(name)
        s.add_argument("--store")
        s.add_argument("--threads", type=int, default=4)
        s.add_argument("--log")
    sub.choices["pick"].add_argument("--seed", type=int, default=0)
    sub.choices["fetch"].add_argument("--timeout", type=float, default=20)
    a = ap.parse_args()
    {"pick": pick, "fetch": fetch}[a.cmd](a)


if __name__ == "__main__":
    main()
