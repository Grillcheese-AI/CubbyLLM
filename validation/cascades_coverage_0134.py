"""validation/cascades_coverage_0134.py -- order 0134, step 4, item 11's widened coverage (Nick, 2026-12-16: "3 I
approve / in fact I approve all"; written into the order before any page it adds is read): every episode of a link,
each event's mentions over the hours after its first report, and pages fetched until 2 load.

    python validation/cascades_coverage_0134.py plan  [--store <step 1's events.sqlite>] [--hours 24]
    python validation/cascades_coverage_0134.py scan  [--store ...] [--threads 6]
    python validation/cascades_coverage_0134.py order [--store ...] [--seed 0]
    python validation/cascades_coverage_0134.py fetch [--store ...] [--threads 4] [--timeout 20]

1. **plan**: the export rows of every episode (``pages_pick_all.jsonl``, ``cascades_pages_0134.py pick --episodes
   0``); each row's window, the mentions files from its report stamp over ``--hours`` (none from 2026 on). Their
   size at the mean the first mentions read measured; if it passes Nick's space for 0134 (20% of the data disk's free
   space), the window is the most whole hours that fit. ``coverage_plan.json`` beside the store, and a log.
2. **scan**: each planned file streamed once (nothing kept but the lines that matter): the web mentions of the picked
   rows' events, published before 2026 (``cascades_mentions_0134.mentions_in``), to ``coverage_mentions.jsonl``;
   resumable (``coverage_scanned.tsv``: stamp, status, bytes).
3. **order**: each B happening's sites, one mention a site (its most confident, then the earliest), the export row's
   own URL among them where the first read fetched it; the sites in an order drawn with seed 0, the happenings in id
   order. ``coverage_order.jsonl``.
4. **fetch**: for each B happening, its sites in that order until 2 pages load, through 0093's fetcher
   (``cascades_pages_0134_read.page_of``); a page either earlier read fetched is not fetched again. Each fetch to
   ``coverage_read.jsonl`` (gone pages with their reasons), pages to ``pages_c/``; each happening's outcome to
   ``coverage_done.jsonl``. Resumable by happening.

``cascades_causes_0134.py --source coverage`` counts what was read.
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import shutil
import sys
import threading
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades.store import EventStore  # noqa: E402
from cascades_mentions_0134 import CUTOFF, MENTIONS, key_of, mentions_in  # noqa: E402
from cascades_pages_0134_read import page_of  # noqa: E402
from exp_cascades_0134_1b import stamp  # noqa: E402

__wiring__ = "STANDALONE"

SHARE = 0.20                        # Nick, 2026-12-16: "up to 20% of space left for this one"
REPORTS = 2
FMT = "%Y%m%d%H%M%S"


def lines(path: pathlib.Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x] if path.exists() else []


def write_log(a, name: str, obj: dict) -> None:
    path = pathlib.Path(a.log) if a.log else stamp(f"cascades_coverage_0134_{name}")
    path.write_text(json.dumps(obj, indent=1) + "\n", encoding="utf-8")


def window(st: str, hours: int) -> list[str]:
    t, end = dt.datetime.strptime(st, FMT), min(dt.datetime.strptime(st, FMT) + dt.timedelta(hours=hours),
                                                dt.datetime.strptime(CUTOFF, FMT))
    out = []
    while t < end:
        out.append(t.strftime(FMT))
        t += dt.timedelta(minutes=15)
    return out


def plan(a, folder: pathlib.Path) -> None:
    rows = lines(folder / "pages_pick_all.jsonl")
    first = json.loads(sorted((ROOT / "validation" / "logs").glob("cascades_mentions_0134_pick_*.json"))[-1]
                       .read_text(encoding="utf-8"))
    mean = first["bytes"] / first["files"]
    free = shutil.disk_usage(folder).free
    allowed, hours = SHARE * free, a.hours
    stamps_of = lambda h: sorted({s for r in rows for s in window(r["stamp"], h)})
    stamps = stamps_of(hours)
    while hours > 1 and len(stamps) * mean > allowed:
        hours -= 1
        stamps = stamps_of(hours)
    out = {"hours": hours, "asked_hours": a.hours, "rows": len(rows), "gids": len({r["gid"] for r in rows}),
           "files": len(stamps), "mean_file_bytes": round(mean), "estimate_gb": round(len(stamps) * mean / 1e9, 1),
           "free_gb": round(free / 1e9, 1), "allowed_gb": round(allowed / 1e9, 1)}
    (folder / "coverage_plan.json").write_text(json.dumps(dict(out, stamps=stamps)) + "\n", encoding="utf-8")
    write_log(a, "plan", out)
    print(json.dumps(out, indent=1))


def scan(a, folder: pathlib.Path) -> None:
    from cubby_serve.sources.news import get
    t0, p = time.time(), json.loads((folder / "coverage_plan.json").read_text(encoding="utf-8"))
    gids = {r["gid"] for r in lines(folder / "pages_pick_all.jsonl")}
    log_path, out_path = folder / "coverage_scanned.tsv", folder / "coverage_mentions.jsonl"
    done = {x.split("\t")[0] for x in log_path.read_text(encoding="utf-8").splitlines()} if log_path.exists() else set()
    todo = [s for s in p["stamps"] if s not in done]
    print(f"{len(p['stamps'])} files planned ({p['hours']} h); {len(done)} scanned; {len(todo)} to scan", flush=True)

    def one(st):
        try:
            code, body = get(MENTIONS.format(st), 60)
            got = mentions_in(body, gids) if code == 200 else {}
        except Exception:                                               # noqa: BLE001 -- counted, rescanned later
            code, body, got = 0, b"", {}
        return st, code, len(body), got
    lock = threading.Lock()
    with log_path.open("a", encoding="utf-8", newline="\n") as lf, out_path.open("a", encoding="utf-8",
                                                                                 newline="\n") as of, \
            cf.ThreadPoolExecutor(a.threads) as pool:
        for n, (st, code, nb, got) in enumerate(pool.map(one, todo), 1):
            with lock:
                for gid, ms in got.items():
                    for m in ms:
                        of.write(json.dumps(dict(m, gid=gid, file=st)) + "\n")
                if code == 200:                                         # a failed file stays to scan again
                    lf.write(f"{st}\t{code}\t{nb}\n")
                if n % 500 == 0:
                    lf.flush(), of.flush()
                    print(f"  {n}/{len(todo)} ({time.time() - t0:.0f} s)", flush=True)
    scanned = [x.split("\t") for x in log_path.read_text(encoding="utf-8").splitlines()]
    out = {"planned": len(p["stamps"]), "scanned": len(scanned), "bytes": sum(int(x[2]) for x in scanned),
           "mentions": sum(1 for _ in out_path.open(encoding="utf-8")), "wall_s_this_run": round(time.time() - t0, 1)}
    write_log(a, "scan", out)
    print(json.dumps(out, indent=1))


def order(a, folder: pathlib.Path) -> None:
    from cubbyllm.sources.web_pages import site_of
    rows = lines(folder / "pages_pick_all.jsonl")
    by_gid = collections.defaultdict(list)
    for m in lines(folder / "coverage_mentions.jsonl"):
        by_gid[m["gid"]].append(m)
    export = {r["gid"]: r["url"] for r in lines(folder / "pages_read.jsonl") if r.get("url")}
    happ = collections.defaultdict(lambda: {"gids": set()})
    for r in rows:
        happ[r["b"]]["gids"].add(r["gid"])
        happ[r["b"]]["b_day"] = r["b_day"]
    rng, out, n_sites = np.random.default_rng(a.seed), [], []
    for b in sorted(happ):
        best = {}
        ms = [m for g in sorted(happ[b]["gids"]) for m in by_gid[g]]
        for m in sorted(ms, key=lambda m: (-m["conf"], m["time"], m["url"])):
            best.setdefault(m["site"], m)
        for g in sorted(happ[b]["gids"]):
            s = site_of(export[g]) if g in export else None
            if s and s not in best:
                best[s] = {"url": export[g], "site": s, "conf": None, "raw": None, "time": None}
        sites = sorted(best)
        cands = [{"key": key_of(best[s]["url"]), **{k: best[s][k] for k in ("url", "site", "conf", "raw")}}
                 for s in (sites[i] for i in rng.permutation(len(sites)))]
        n_sites.append(len(cands))
        out.append({"b": b, "b_day": happ[b]["b_day"], "gids": sorted(happ[b]["gids"]), "candidates": cands})
    with (folder / "coverage_order.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in out:
            fh.write(json.dumps(r) + "\n")
    c = collections.Counter(min(n, 5) for n in n_sites)
    log = {"happenings": len(out), "sites_median": float(np.median(n_sites)) if n_sites else None,
           "by_sites": {("5+" if k == 5 else str(k)): v for k, v in sorted(c.items())},
           "candidates": sum(n_sites), "seed": a.seed}
    write_log(a, "order", log)
    print(json.dumps(log, indent=1))


def fetch(a, folder: pathlib.Path) -> None:
    from cascades_causes_0134 import pooled
    t0, todo = time.time(), lines(folder / "coverage_order.jsonl")
    done_path, read_path, pages = folder / "coverage_done.jsonl", folder / "coverage_read.jsonl", folder / "pages_c"
    pages.mkdir(exist_ok=True)
    finished = {r["b"] for r in lines(done_path)}
    known = {k: r["page"] for k, r in pooled(folder, "pool")[1].items()}
    known.update({r["key"]: r["page"] for r in lines(read_path)})
    todo = [h for h in todo if h["b"] not in finished]
    print(f"{len(todo)} happenings to read; {len(known)} pages already fetched", flush=True)
    lock = threading.Lock()

    def one(h):
        got, tried, recs = [], 0, []
        for c in h["candidates"]:
            if len(got) == REPORTS:
                break
            tried += 1
            with lock:
                state = known.get(c["key"])
            if state is None:
                r = dict(c, gid=h["gids"][0], b_day=h["b_day"], export_bytes=0,
                         **page_of(c["url"], pages / f"{c['key']}.html.gz", a.timeout))
                recs.append(r)
                state = r["page"]
                with lock:
                    known[c["key"]] = state
            if state == "read":
                got.append(c["key"])
        return h, got, tried, recs
    with read_path.open("a", encoding="utf-8", newline="\n") as rf, done_path.open("a", encoding="utf-8",
                                                                                   newline="\n") as df, \
            cf.ThreadPoolExecutor(a.threads) as pool:
        for n, (h, got, tried, recs) in enumerate(pool.map(one, todo), 1):
            for r in recs:
                rf.write(json.dumps(r) + "\n")
            df.write(json.dumps({"b": h["b"], "read": got, "tried": tried, "sites": len(h["candidates"])}) + "\n")
            if n % 200 == 0:
                rf.flush(), df.flush()
                print(f"  {n}/{len(todo)} ({time.time() - t0:.0f} s)", flush=True)
    done = lines(done_path)
    c = collections.Counter(len(r["read"]) for r in done)
    recs = lines(read_path)
    log = {"happenings": len(done), "with_reads": {str(k): c[k] for k in sorted(c)},
           "fetched_here": len(recs), "read_here": sum(r["page"] == "read" for r in recs),
           "page_bytes_here": sum(r["page_bytes"] for r in recs), "tried": sum(r["tried"] for r in done),
           "not_read_here": dict(collections.Counter(r.get("reason", r["page"]) for r in recs
                                                     if r["page"] != "read").most_common(12)),
           "wall_s_this_run": round(time.time() - t0, 1)}
    write_log(a, "fetch", log)
    print(json.dumps(log, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("plan", "scan", "order", "fetch"))
    ap.add_argument("--store")
    ap.add_argument("--hours", type=int, default=24)
    ap.add_argument("--threads", type=int, default=None)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--timeout", type=float, default=20)
    ap.add_argument("--log")
    a = ap.parse_args()
    a.threads = a.threads or (6 if a.cmd == "scan" else 4)
    folder = (EventStore(a.store) if a.store else EventStore()).path.parent
    {"plan": plan, "scan": scan, "order": order, "fetch": fetch}[a.cmd](a, folder)


if __name__ == "__main__":
    main()
