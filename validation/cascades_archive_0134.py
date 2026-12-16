"""validation/cascades_archive_0134.py -- order 0134, step 4, item 11's archived copies (Nick's yes through Cowork,
2026-12-16, 06:14, with Cowork's three conditions; written into the order, ``8b4a42a``, before any is read).

    python validation/cascades_archive_0134.py fetch [--store <step 1's events.sqlite>] [--pause 1.5] [--timeout 30]

For each B happening the widened read (``cascades_coverage_0134.py fetch``) left with fewer than 2 live reports, its
gone pages, in that read's order (seed 0), are looked for in the Internet Archive only (the Wayback Machine's CDX
index: the last capture with status 200 taken before 2026, ``to=20251231235959``), until the happening has 2 reports.
The capture is read raw (``/web/<timestamp>id_/<url>``: the page as captured, without the Archive's own frame) through
0093's fetcher (``cascades_pages_0134_read.page_of``). A page kept is one whose final address stays on the Archive
and whose capture is from before 2026; anything else is counted as gone, with its reason.

The Archive publishes no number for its rate limits; its page for automated clients asks for delays between
requests, for 429 and Retry-After to be honoured, and for a descriptive User-Agent (0093's names the tool, its version
and a contact). So: one request at a time, ``--pause`` seconds between requests, its robots.txt read once (each request
then skips the per-page read, halving the requests), a 429 waits 60 s, doubling each time (0093's fetcher does not
hand back Retry-After, so the wait is set long), and three in a row stop the run (resumable). Each look to
``archive_read.jsonl`` (marked ``archived``), pages to ``pages_a/``, each happening's outcome to
``archive_done.jsonl``; ``cascades_causes_0134.py --source coverage_archive`` counts them beside the live pages'
count (``--source coverage``), never pooled silently.
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.robotparser

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades.store import EventStore  # noqa: E402
from cascades_pages_0134_read import page_of  # noqa: E402
from exp_cascades_0134_1b import stamp  # noqa: E402

__wiring__ = "STANDALONE"

HOST = "web.archive.org"
CDX = "https://web.archive.org/cdx/search/cdx?"
TO = "20251231235959"                       # captures taken before 2026: the no-look-ahead pin
REPORTS = 2


def lines(path: pathlib.Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x] if path.exists() else []


class TooMany(Exception):
    pass


class Archive:
    """One request at a time to the Archive, a pause between, 429 honoured."""

    def __init__(self, pause: float, timeout: float, fetch=None, read=None, sleep=time.sleep):
        from cubby_serve.sources import safe_fetch
        self.safe, self.pause, self.timeout, self.sleep, self.last = safe_fetch, pause, timeout, sleep, 0.0
        self.fetch, self.read = fetch or safe_fetch.fetch, read or page_of
        self.requests, self.waited, self.backoff = 0, 0.0, 60.0
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(self._get(f"https://{HOST}/robots.txt", robots=True).decode("utf-8", "replace").splitlines())
        from cubbyllm.sources.web_search import UA
        self.allowed = {p: rp.can_fetch(UA, f"https://{HOST}{p}") for p in ("/cdx/search/cdx", "/web/2015id_/x")}

    def _turn(self) -> None:
        self.sleep(max(0.0, self.pause - (time.time() - self.last)))
        self.last, self.requests = time.time(), self.requests + 1

    def _strike(self, strikes: int) -> int:
        if strikes + 1 == 3:
            raise TooMany()
        self.waited += self.backoff
        self.sleep(self.backoff)
        self.backoff *= 2
        return strikes + 1

    def _get(self, url: str, robots: bool = False):
        strikes = 0
        while True:
            self._turn()
            try:
                return self.fetch(url, timeout=self.timeout, robots=robots)["body"]
            except self.safe.Refused as e:
                if "429" not in e.reason:
                    raise
                strikes = self._strike(strikes)

    def page(self, url: str, out: pathlib.Path) -> dict:
        strikes = 0
        while True:
            self._turn()
            r = self.read(url, out, self.timeout, robots=False)
            if r["page"] == "read" or "429" not in r.get("reason", ""):
                return r
            strikes = self._strike(strikes)

    def capture(self, url: str) -> str | None:
        """The last capture's timestamp (status 200, before 2026), or None."""
        q = urllib.parse.urlencode({"url": url, "to": TO, "filter": "statuscode:200", "limit": "-1",
                                    "fl": "timestamp,original"})
        body = self._get(CDX + q).decode("utf-8", "replace").split()
        return body[0] if body and body[0].isdigit() and body[0] <= TO else None


def look(arc: Archive, c: dict, out: pathlib.Path) -> dict:
    """One gone page looked for in the Archive: its record, marked archived."""
    base = {"key": c["key"], "url": c["url"], "site": c["site"], "archived": True}
    if not all(arc.allowed.values()):
        return dict(base, page="gone", reason="the Archive's robots.txt does not allow it", page_bytes=0)
    try:
        ts = arc.capture(c["url"])
    except arc.safe.Refused as e:
        return dict(base, page="gone", reason=f"the index: {e.reason}", page_bytes=0)
    if not ts:
        return dict(base, page="gone", reason="no capture before 2026", page_bytes=0)
    r = arc.page(f"https://{HOST}/web/{ts}id_/{c['url']}", out)
    final = r.get("final_url", "")
    seg = final.split("/web/")[1].split("/")[0][:14] if "/web/" in final else ""
    if r["page"] == "read" and (final.split("/")[2] != HOST or not seg.isdigit() or seg > TO):
        r = {"page": "gone", "reason": "the capture left the Archive or is from 2026", "page_bytes": 0}
    return dict(base, snapshot=ts, **r)


def fetch(a, folder: pathlib.Path, arc: Archive | None = None) -> None:
    t0, arc = time.time(), arc or Archive(a.pause, a.timeout)
    order = {h["b"]: h for h in lines(folder / "coverage_order.jsonl")}
    state = {}
    for name in ("pages_read.jsonl", "mentions_read.jsonl", "coverage_read.jsonl"):
        for r in lines(folder / name):
            k = r.get("key")
            if k is None and r.get("url"):
                from cascades_mentions_0134 import key_of
                k = key_of(r["url"])
            if k and state.get(k) != "read":
                state[k] = r["page"]
    done_path, read_path, pages = folder / "archive_done.jsonl", folder / "archive_read.jsonl", folder / "pages_a"
    pages.mkdir(exist_ok=True)
    finished = {r["b"] for r in lines(done_path)}
    looked = {r["key"]: r for r in lines(read_path)}
    short = [r for r in lines(folder / "coverage_done.jsonl") if len(r["read"]) < REPORTS and r["b"] not in finished]
    print(f"{len(short)} happenings short of {REPORTS} live reports; {len(looked)} looked for already", flush=True)
    stopped = None
    with read_path.open("a", encoding="utf-8", newline="\n") as rf, done_path.open("a", encoding="utf-8",
                                                                                   newline="\n") as df:
        for n, h in enumerate(short, 1):
            got = []
            try:
                for c in order[h["b"]]["candidates"]:
                    if len(h["read"]) + len(got) == REPORTS:
                        break
                    if state.get(c["key"]) != "gone" or c["key"] in h["read"]:
                        continue
                    if c["key"] not in looked:
                        looked[c["key"]] = r = dict(look(arc, c, pages / f"{c['key']}.html.gz"),
                                                    b=h["b"], b_day=order[h["b"]]["b_day"])
                        rf.write(json.dumps(r) + "\n")
                    if looked[c["key"]]["page"] == "read":
                        got.append(c["key"])
            except TooMany:
                stopped = "three 429s in a row: stopped, resumable"
                break
            df.write(json.dumps({"b": h["b"], "live": h["read"], "archived": got}) + "\n")
            if n % 100 == 0:
                rf.flush(), df.flush()
                print(f"  {n}/{len(short)} ({time.time() - t0:.0f} s, {arc.requests} requests)", flush=True)
    recs, done = lines(read_path), lines(done_path)
    c = collections.Counter(len(r["live"]) + len(r["archived"]) for r in done)
    log = {"happenings_short": len(done), "with_reports_after": {str(k): c[k] for k in sorted(c)},
           "looked_for": len(recs), "read_archived": sum(r["page"] == "read" for r in recs),
           "not_read": dict(collections.Counter(r.get("reason", "") for r in recs if r["page"] != "read")
                            .most_common(10)),
           "page_bytes": sum(r.get("page_bytes", 0) for r in recs), "requests_this_run": arc.requests,
           "waited_s_on_429": arc.waited, "pause_s": arc.pause, "stopped": stopped,
           "wall_s_this_run": round(time.time() - t0, 1)}
    (pathlib.Path(a.log) if a.log else stamp("cascades_archive_0134_fetch")).write_text(
        json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(log, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("fetch",))
    ap.add_argument("--store")
    ap.add_argument("--pause", type=float, default=1.5)
    ap.add_argument("--timeout", type=float, default=30)
    ap.add_argument("--log")
    a = ap.parse_args()
    fetch(a, (EventStore(a.store) if a.store else EventStore()).path.parent)


if __name__ == "__main__":
    main()
