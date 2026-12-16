"""validation/cascades_pages_0134_read.py -- order 0134, step 4 (items 11 and 12): every picked report's page fetched
once, then read for the causes it states.

    python validation/cascades_pages_0134_read.py fetch [--store <step 1's events.sqlite>] [--threads 4] [--timeout 20]

**fetch**: every distinct report in ``pages_pick.jsonl`` (``cascades_pages_0134.py pick``; a report two links share is
fetched once). Each export file once (the 15-minute file the report stamp names), the URL read at the row's gid, the
page through 0093's fetcher (``cubby_serve.sources.safe_fetch``: public hosts only, robots.txt, text or HTML, the page
cap). A page that is gone is counted with its reason, never guessed. Resumable: a record a report goes to
``pages_read.jsonl`` beside the store as it is fetched, and a report already there is skipped; pages go to ``pages/``,
gzipped. Up to ``--threads`` export files at a time (different files, mostly different sites; each page fetched once).
The log ``cascades_pages_0134_fetch_<date>.json``: what was read, what is gone and why, by the B happening's year,
and the bytes received. Nothing is read for causes here.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import gzip
import json
import pathlib
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades.store import EventStore  # noqa: E402
from cascades_pages_0134 import EXPORT, site  # noqa: E402
from exp_cascades_0134_1b import stamp  # noqa: E402

__wiring__ = "STANDALONE"

KEEP = ("gid", "stamp", "site", "b_day")


def urls_at(body: bytes, gids: set[int]) -> dict[int, str]:
    """{gid: URL} for the rows of one export file whose ids are in ``gids``."""
    from cubbyllm.cascades.read_gdelt import COL
    from cubbyllm.sources.news.gdelt import rows
    want, out = {str(g) for g in gids}, {}
    for row in rows(body):
        if row and row[0] in want and len(row) > COL["url"]:
            out[int(row[0])] = row[COL["url"]]
    return out


def page_of(url: str, out: pathlib.Path, timeout: float, robots: bool = True) -> dict:
    """The page's record: read (its bytes, language, text size; the body kept gzipped in ``out``) or gone with its
    reason. ``robots=False`` only where the caller has read the site's robots.txt itself (the Archive's)."""
    from cubby_serve.sources import safe_fetch
    from cubbyllm.sources.web_pages import parse_page
    t = time.time()
    try:
        page = safe_fetch.fetch(url, timeout=timeout, robots=robots)
    except safe_fetch.Refused as e:
        return {"page": "gone", "reason": e.reason, "page_bytes": 0, "seconds": round(time.time() - t, 1)}
    except Exception as e:                                              # noqa: BLE001 -- one page never stops the read
        return {"page": "gone", "reason": f"the fetch failed ({type(e).__name__})", "page_bytes": 0,
                "seconds": round(time.time() - t, 1)}
    text = parse_page(page["body"], page["content_type"])
    out.write_bytes(gzip.compress(page["body"]))
    return {"page": "read", "page_bytes": len(page["body"]), "hops": page["hops"], "final_url": page["final_url"],
            "final_site": site(page["final_url"].split("/")[2]), "content_type": page["content_type"],
            "lang": text["lang"], "text_chars": len(text["text"]), "seconds": round(time.time() - t, 1)}


def one_file(st: str, reps: list[dict], pages: pathlib.Path, timeout: float) -> list[dict]:
    from cubby_serve.sources.news import get
    try:
        code, body = get(EXPORT.format(st), 60)
    except Exception:                                                   # noqa: BLE001 -- counted as not fetched
        code, body = 0, b""
    urls = urls_at(body, {p["gid"] for p in reps}) if code == 200 else {}
    out = []
    for n, p in enumerate(reps):
        r = {k: p[k] for k in KEEP}
        r.update(export_status=code, export_bytes=len(body) if n == 0 else 0, url=urls.get(p["gid"]))
        if code != 200:
            r.update(page="no export", page_bytes=0)
        elif not r["url"]:
            r.update(page="no url", page_bytes=0)
        else:
            r.update(page_of(r["url"], pages / f"{p['gid']}.html.gz", timeout))
        out.append(r)
    return out


def summary(recs: list[dict]) -> dict:
    by_year = collections.defaultdict(collections.Counter)
    for r in recs:
        by_year[r["b_day"][:4]][r["page"]] += 1
    read = [r for r in recs if r["page"] == "read"]
    return {"reports": len(recs), "read": len(read), "share_read": round(len(read) / len(recs), 3) if recs else None,
            "not_read": dict(collections.Counter(r.get("reason", r["page"]) for r in recs if r["page"] != "read")
                             .most_common()),
            "by_year": {y: {"reports": sum(c.values()), "read": c["read"],
                            "share_read": round(c["read"] / sum(c.values()), 3)} for y, c in sorted(by_year.items())},
            "export_files": sum(1 for r in recs if r["export_bytes"]),
            "export_bytes": sum(r["export_bytes"] for r in recs), "page_bytes": sum(r["page_bytes"] for r in recs),
            "page_mean_read": round(sum(r["page_bytes"] for r in read) / len(read)) if read else None,
            "langs": dict(collections.Counter((r.get("lang") or "?").split("-")[0].lower() for r in read)
                          .most_common(12)),
            "sites_read": len({r["site"] for r in read})}


def fetch(a) -> None:
    t0 = time.time()
    folder = (EventStore(a.store) if a.store else EventStore()).path.parent
    picks = [json.loads(x) for x in (folder / "pages_pick.jsonl").read_text(encoding="utf-8").splitlines() if x]
    out = folder / "pages_read.jsonl"
    done = {json.loads(x)["gid"] for x in out.read_text(encoding="utf-8").splitlines() if x} if out.exists() else set()
    todo, seen = collections.defaultdict(list), set(done)
    for p in picks:
        if p["gid"] not in seen:
            seen.add(p["gid"])
            todo[p["stamp"]].append(p)
    pages = folder / "pages"
    pages.mkdir(exist_ok=True)
    n_todo = sum(map(len, todo.values()))
    print(f"{len(seen)} distinct reports; {len(done)} already fetched; {n_todo} to fetch from {len(todo)} files",
          flush=True)
    lock, got = threading.Lock(), 0
    with out.open("a", encoding="utf-8", newline="\n") as fh, cf.ThreadPoolExecutor(a.threads) as pool:
        futs = [pool.submit(one_file, st, reps, pages, a.timeout) for st, reps in sorted(todo.items())]
        for fut in cf.as_completed(futs):
            recs = fut.result()
            with lock:
                for r in recs:
                    fh.write(json.dumps(r) + "\n")
                fh.flush()
                got += len(recs)
            if got % 100 < len(recs):
                print(f"  {got}/{n_todo} ({time.time() - t0:.0f} s)", flush=True)
    recs = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x]
    log = dict(summary(recs), threads=a.threads, timeout_s=a.timeout, wall_s_this_run=round(time.time() - t0, 1))
    path = pathlib.Path(a.log) if a.log else stamp("cascades_pages_0134_fetch")
    path.write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(log, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--store")
    f.add_argument("--threads", type=int, default=4)
    f.add_argument("--timeout", type=float, default=20)
    f.add_argument("--log")
    a = ap.parse_args()
    {"fetch": fetch}[a.cmd](a)


if __name__ == "__main__":
    main()
