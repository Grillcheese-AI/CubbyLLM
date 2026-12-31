"""cubby_serve/sources/news.py -- the news archive's network part (order 0024; moved out of
``cubbyllm/sources/news/archive.py`` in order 0031, verbatim): the GET (``get``: the poller's name ``CubbyLLM/0.1``,
gzip read either way), the hourly poller thread the chat server runs (``start_poller``) and the command line. The
archive itself (its day files, robots and crawl delay over the fetch it is handed, the feeds' parsing) is
``cubbyllm.sources.news.archive.Archive``.

    python -m cubby_serve.sources.news --root <dir> --once       a manual or catch-up poll
    python -m cubby_serve.sources.news --root <dir> --every 3600 the loop
    python -m cubby_serve.sources.news --root <dir> --stats      items per feed per day, duplicates, size
    python -m cubby_serve.sources.news --once --health --stop-under-gb 5     the hourly task's run (order 0185)
    python -m cubby_serve.sources.news --gdelt-range FROM TO --stop-under-gb 5   GDELT's gap, by hand (0185, item 4)
(``python standin/news_archive.py ...`` runs this too, for one cycle.) The root defaults to ``CUBBY_NEWS_ARCHIVE`` (the
environment, then ``paths.local.json``). Every runner skips a poll while ``<root>/PAUSE-NEWS`` exists (absent, nothing
changes); ``--health`` (off by default) writes ``<root>/_health.json`` after the run and, with ``--stop-under-gb``,
fetches nothing while the archive's drive is under that line (``cubbyllm.sources.news.health``).

Wired: WIRED (the server's ``--news-archive``; the plugins' fetch).
"""
from __future__ import annotations

import argparse
import json
import threading
import time
import urllib.error
import urllib.request

from cubbyllm.local_paths import value
from cubbyllm.sources.news import gdelt_range as gr
from cubbyllm.sources.news import health as nh
from cubbyllm.sources.news.archive import MANIFEST, Archive, stats

__wiring__ = "WIRED"

# The poller's one name. The server sets it here and sends no other: the polite logic (robots read and obeyed, the
# crawl delay) is `cubbyllm`'s over the fetch it is handed, the name is the fetch's (Cowork, answer 2 in 0031's
# review; order 0033). `cubbyllm.sources.news.feeds.UA` reads robots for the same name; a test pins the two equal.
NAME = "CubbyLLM/0.1"


def get(url: str, timeout: int = 20) -> tuple[int, bytes]:
    """The poll's GET, as `NAME` always: (status, body), gzip read either way."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": NAME}), timeout=timeout) as r:
            body = r.read()
            if r.headers.get("Content-Encoding", "").lower() == "gzip" or body[:2] == b"\x1f\x8b":
                import gzip
                body = gzip.decompress(body)              # UN News answers gzip even when asked for plain bytes
            return r.status, body
    except urllib.error.HTTPError as e:
        return e.code, b""


def start_poller(root, every_s: int = 3600, manifest=MANIFEST, log=print) -> threading.Thread:
    """The hourly poll in a daemon thread (the chat server's; order 0024, Nick's choice)."""
    def run():
        while True:
            try:
                if nh.paused(root):
                    log("news archive: PAUSE-NEWS in place; nothing fetched")
                    time.sleep(every_s)
                    continue
                rows = Archive(root, fetch=get).poll_all(manifest)
                log(f"news archive: +{sum(r['new'] for r in rows)} items from {len(rows)} feeds")
            except FileExistsError:
                log("news archive: another poller holds the lock; skipped")
            except Exception as e:                            # noqa: BLE001 -- the server keeps serving
                log(f"news archive: poll failed: {type(e).__name__}: {e}")
            time.sleep(every_s)
    t = threading.Thread(target=run, name="news-archive", daemon=True)
    t.start()
    return t


def run_once(root, manifest=MANIFEST, fetch=get, stop_under_gb: float = 0.0) -> dict:
    """One poll with its health line (order 0185, the hourly task): the pause and the disk line are read before
    anything is fetched; the line is written whatever the run did, and returned."""
    if nh.paused(root):
        h = nh.health(root, [], note=f"paused: {nh.PAUSE} in place; nothing fetched", is_paused=True)
    elif stop_under_gb and nh.free_gb(root) < stop_under_gb:
        h = nh.health(root, [], note=f"stopped: the drive is under {stop_under_gb:g} GB free; nothing fetched",
                      stopped=True)
    else:
        try:
            h = nh.health(root, Archive(root, fetch=fetch).poll_all(manifest))
        except FileExistsError:
            h = nh.health(root, [], note="another poller holds the lock; skipped")
    nh.write(root, h)
    return h


def run_range(root, frm: str, to: str, manifest=MANIFEST, limit: int = gr.LIMIT, fetch=get,
              stop_under_gb: float = 0.0) -> dict:
    """GDELT's gap by a range (order 0185, item 4), by hand between the hourly polls: under the archive's lock, no
    feed and no change scan; stopped before the next set by the pause or the disk line."""
    def stop() -> bool:
        return nh.paused(root) or bool(stop_under_gb and nh.free_gb(root) < stop_under_gb)
    return gr.run(Archive(root, fetch=fetch), frm, to, manifest, limit, stop)


def main() -> None:
    ap = argparse.ArgumentParser(description="the news archive's poller (order 0024)")
    ap.add_argument("--root", default=value("CUBBY_NEWS_ARCHIVE"), help="the archive folder (CUBBY_NEWS_ARCHIVE)")
    ap.add_argument("--manifest", default=str(MANIFEST))
    ap.add_argument("--once", action="store_true", help="one poll, then exit")
    ap.add_argument("--every", type=int, default=0, help="poll every N seconds until stopped")
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--health", action="store_true", help="write <root>/_health.json after the run (order 0185)")
    ap.add_argument("--stop-under-gb", type=float, default=0.0, help="with --health or a range: fetch nothing under it")
    ap.add_argument("--gdelt-range", nargs=2, metavar=("FROM", "TO"), help="GDELT's sets in [FROM, TO] not yet taken")
    ap.add_argument("--gdelt-limit", type=int, default=gr.LIMIT, help="with --gdelt-range: at most this many sets")
    a = ap.parse_args()
    if not a.root:
        ap.error("give --root or set CUBBY_NEWS_ARCHIVE")
    if a.stats:
        print(json.dumps(stats(a.root, a.manifest), indent=1))
        return
    if a.gdelt_range:
        row = run_range(a.root, *a.gdelt_range, a.manifest, a.gdelt_limit, stop_under_gb=a.stop_under_gb)
        print(json.dumps(row, ensure_ascii=False), flush=True)
        return
    if a.health and (a.once or not a.every):
        print(json.dumps(run_once(a.root, a.manifest, stop_under_gb=a.stop_under_gb), ensure_ascii=False), flush=True)
        return
    while True:
        if nh.paused(a.root):
            print(json.dumps({"feed": "pause", "new": 0, "note": f"{nh.PAUSE} in place; nothing fetched"}), flush=True)
        else:
            for r in Archive(a.root, fetch=get).poll_all(a.manifest):
                print(json.dumps(r, ensure_ascii=False), flush=True)
        if not a.every or a.once:
            return
        time.sleep(a.every)


if __name__ == "__main__":
    main()
