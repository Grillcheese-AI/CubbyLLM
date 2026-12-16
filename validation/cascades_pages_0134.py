"""validation/cascades_pages_0134.py -- order 0134, step 4 (item 11): which reports' pages are read, and a measured
sample of them before the whole read.

    python validation/cascades_pages_0134.py pick [--store <step 1's events.sqlite>] [--cutoff 2026-01-01]
        [--first-day 2015-02-18]
    python validation/cascades_pages_0134.py sample [--n 20] [--seed 0] [--store ...]

1. **pick** (offline, no request): for each root-19 link learned in step 1b (``links_learned_1b.jsonl`` beside the
   store), its episodes are found again as the miner found them: the same frame (reported before the cutoff), the same
   sampled A happenings, B at the shortest lag within the link's L days and D km. Each link's rate and episode count
   are checked against its learned record (a link that differs is logged, never adjusted). Up to 20 episodes a link
   (seed 0; ``--episodes 0``: every one, Nick 2026-12-16, to ``pages_pick_all.jsonl``), the episode's first followed
   A and its B; of each B happening, up to 2 reports from different sites (seed 0): GDELT rows of that happening (the
   frame's merge key), each with its gid, report stamp and host. Written beside the store (``pages_pick.jsonl``); the
   log ``cascades_pages_0134_pick_<date>.json``.
2. **sample**: n of the picked reports (seed 0). Each one's export file (the 15-minute file its stamp names) is fetched
   and the URL read at the row's gid; the page through 0093's fetcher (``cubby_serve.sources.safe_fetch``: public
   hosts only, robots.txt, text or HTML, the page cap). Bytes are counted as received. A page that is gone is counted
   with its reason, never guessed. Pages go beside the store, gzipped (``pages/``); the log
   ``cascades_pages_0134_sample_<date>.json`` holds the measured sizes and what the whole pick would take at them.

Only reports before the cutoff are picked. No model reads a page; no cause is read here (``causes.read`` waits for the
read's size to be agreed).
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import gzip
import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "validation"))

from cubbyllm.cascades import fresh, mine  # noqa: E402
from cubbyllm.cascades.event import date_of, day_of  # noqa: E402
from cubbyllm.cascades.frame import Frame  # noqa: E402
from cubbyllm.cascades.link import Link  # noqa: E402
from cubbyllm.cascades.store import EventStore  # noqa: E402
from exp_cascades_0134_1b import stamp  # noqa: E402

__wiring__ = "STANDALONE"

UTC = dt.timezone.utc
B_ROOT = "cameo:19"
EPISODES, REPORTS = 20, 2
EXPORT = "https://data.gdeltproject.org/gdeltv2/{}.export.CSV.zip"
MEMBERS = """SELECT k.bid, h.gid, h.reported, h.host FROM history h CROSS JOIN keys k
 ON k.day = h.day AND k.code = h.code AND k.rlat = round(h.lat / 10000.0, 1) AND k.rlon = round(h.lon / 10000.0, 1)
 AND k.country = COALESCE(h.country, '') AND k.region = COALESCE(h.region, '') AND k.actors = COALESCE(h.actors, '')
 WHERE h.reported < ? AND h.n_sources >= ? AND h.lat IS NOT NULL"""


def site(host: str) -> str | None:
    from cubbyllm.sources.web_pages import site_of
    return site_of(f"https://{host}/") if host else None


def episodes_of(miner: mine.Miner, pats: dict, link: Link, kb: int) -> tuple[float, dict]:
    """(the link's rate over its sampled A happenings, {episode: (A, B)}), the miner's own search."""
    f, di = miner.f, mine.KMS.index(link.km)
    a_ix = mine._sample(pats[(link.a.kinds[0], link.a.place)], mine.SAMPLE)
    hits, eps = 0, {}
    for i in a_ix:
        a = f.h[i]
        minlag, arg = miner.search(a, 0)
        if minlag[di, kb] <= link.lag:
            hits += 1
            eps.setdefault((date_of(a.day).isocalendar()[:2], a.region), (a, f.h[int(arg[di, kb])]))
    return hits / len(a_ix), eps


def members(store: EventStore, f: Frame, bs: dict, cut: int) -> dict[str, list[tuple]]:
    """{B's id: [(gid, reported, host)]}: the GDELT rows each B happening merged (one scan of the history)."""
    db = store.db
    db.execute("CREATE TEMP TABLE IF NOT EXISTS keys(bid TEXT, code TEXT, day INTEGER, rlat REAL, rlon REAL, "
               "country TEXT, region TEXT, actors TEXT)")
    db.execute("CREATE INDEX IF NOT EXISTS temp.keys_dc ON keys(day, code)")
    db.execute("DELETE FROM keys")
    for bid, j in bs.items():
        db.execute("INSERT INTO keys VALUES (?,?,?,round(?,1),round(?,1),?,?,?)",
                   (bid, f.names["kind"][f.kind[j]][1], int(f.day[j]), float(f.lat[j]), float(f.lon[j]),
                    f.names["country"][f.country_id[j]], f.names["region"][f.region_id[j]],
                    f.names["actors"][f.actors_id[j]]))
    out = collections.defaultdict(list)
    for bid, gid, rep, host in db.execute(MEMBERS, (cut, mine.MIN_SOURCES)):
        out[bid].append((gid, rep, host or ""))
    return out


def two_sites(rows: list[tuple], rng) -> list[tuple]:
    """Up to ``REPORTS`` rows from different sites (each site's first report), the sites chosen with ``rng``."""
    first = {}
    for gid, rep, host in sorted(rows):
        s = site(host)
        if s and s not in first:
            first[s] = (gid, rep, host, s)
    names = sorted(first)
    if len(names) > REPORTS:
        names = [names[i] for i in sorted(rng.choice(len(names), REPORTS, replace=False))]
    return [first[s] for s in names]


def pick(a) -> None:
    t0 = time.time()
    store = EventStore(a.store) if a.store else EventStore()
    folder, cut = store.path.parent, dt.datetime.fromisoformat(a.cutoff).replace(tzinfo=UTC)
    links = [Link.from_dict(json.loads(x)) for x in
             (folder / "links_learned_1b.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    links = sorted((l for l in links if fresh.b_root(l) == a.b_root), key=lambda l: l.id)
    print(f"{len(links)} {a.b_root} links; building the frame", flush=True)
    f = Frame.from_store(store, cut, mine.MIN_SOURCES, day_of(dt.date.fromisoformat(a.first_day)))
    miner = mine.Miner(f, cut)
    pats, kb, rng = miner.patterns(), f.roots.index(a.b_root), np.random.default_rng(a.seed)
    print(f"frame: {len(f)} happenings ({time.time() - t0:.0f} s)", flush=True)
    chosen, differ, bs = {}, [], {}
    for l in links:
        p, eps = episodes_of(miner, pats, l, kb)
        if round(p, 4) != l.p or len(eps) != l.episodes:
            differ.append({"id": l.id, "p": [l.p, round(p, 4)], "episodes": [l.episodes, len(eps)]})
        keys = list(eps)
        if a.episodes and len(keys) > a.episodes:
            keys = [keys[i] for i in sorted(rng.choice(len(keys), a.episodes, replace=False))]
        chosen[l.id] = [eps[k] for k in keys]
        for _, b in chosen[l.id]:
            bs[b.id] = b.idx
    print(f"episodes: {sum(map(len, chosen.values()))}, B happenings {len(bs)} ({time.time() - t0:.0f} s); "
          f"scanning the history", flush=True)
    rows = members(store, f, bs, int(cut.timestamp()))
    out, no_rows, one_site = [], 0, 0
    for lid, pairs in chosen.items():
        for n, (ah, bh) in enumerate(pairs):
            got = two_sites(rows.get(bh.id, []), rng)
            no_rows += not got
            one_site += len(got) == 1
            for gid, rep, host, s in got:
                out.append({"link": lid, "episode": n, "a": ah.id, "a_day": str(date_of(ah.day)), "b": bh.id,
                            "b_day": str(date_of(bh.day)), "gid": gid,
                            "stamp": dt.datetime.fromtimestamp(rep, UTC).strftime("%Y%m%d%H%M%S"),
                            "host": host, "site": s})
    suffix = "" if a.episodes == EPISODES else "_all" if not a.episodes else f"_{a.episodes}"
    with (folder / f"pages_pick{suffix}.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in out:
            fh.write(json.dumps(r) + "\n")
    log = {"cutoff": a.cutoff, "first_day": a.first_day, "seed": a.seed, "b_root": a.b_root, "links": len(links),
           "episodes_a_link": a.episodes or "all",
           "links_differing_from_record": differ, "episodes": sum(map(len, chosen.values())),
           "b_happenings": len(bs), "b_with_no_rows": no_rows, "b_with_one_site": one_site, "reports": len(out),
           "sites": len({r["site"] for r in out}), "export_files": len({r["stamp"] for r in out}),
           "by_year": dict(sorted(collections.Counter(r["b_day"][:4] for r in out).items())),
           "wall_s": round(time.time() - t0, 1)}
    path = pathlib.Path(a.log) if a.log else stamp(f"cascades_pages_0134_pick{suffix}")
    path.write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "links_differing_from_record"}, indent=1))
    print(f"links differing from their record: {len(differ)}; log {path.name}")


def url_at(body: bytes, gid: int) -> str | None:
    from cubbyllm.cascades.read_gdelt import COL
    from cubbyllm.sources.news.gdelt import rows
    for row in rows(body):
        if row and row[0] == str(gid):
            return row[COL["url"]] if len(row) > COL["url"] else None
    return None


def sample(a) -> None:
    from cubby_serve.sources import safe_fetch
    from cubby_serve.sources.news import get
    from cubbyllm.sources.web_pages import parse_page
    t0 = time.time()
    folder = (EventStore(a.store) if a.store else EventStore()).path.parent
    picks = [json.loads(x) for x in (folder / "pages_pick.jsonl").read_text(encoding="utf-8").splitlines() if x]
    rng = np.random.default_rng(a.seed)
    chosen = [picks[i] for i in sorted(rng.choice(len(picks), min(a.n, len(picks)), replace=False))]
    pages = folder / "pages"
    pages.mkdir(exist_ok=True)
    got = []
    for p in chosen:
        try:
            code, body = get(EXPORT.format(p["stamp"]), 60)
        except Exception as e:                                          # noqa: BLE001 -- said in the log
            code, body = 0, b""
            print(f"export {p['stamp']}: {type(e).__name__}", flush=True)
        r = {k: p[k] for k in ("link", "b", "b_day", "gid", "stamp", "site")}
        r.update(export_status=code, export_bytes=len(body), url=url_at(body, p["gid"]) if code == 200 else None)
        if r["url"]:
            t1 = time.time()
            try:
                page = safe_fetch.fetch(r["url"])
                text = parse_page(page["body"], page["content_type"])
                r.update(page="read", page_bytes=len(page["body"]), hops=page["hops"], lang=text["lang"],
                         text_chars=len(text["text"]), final_site=site(page["final_url"].split("/")[2]))
                (pages / f"{p['gid']}.html.gz").write_bytes(gzip.compress(page["body"]))
            except safe_fetch.Refused as e:
                r.update(page="gone", reason=e.reason, page_bytes=0)
            r["seconds"] = round(time.time() - t1, 1)
        else:
            r.update(page="no url", page_bytes=0)
        got.append(r)
        print(f"{p['b_day']} {p['site']}: {r['page']} {r.get('reason', '')} {r['page_bytes']} B", flush=True)
    with (folder / "pages_sample.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in got:
            fh.write(json.dumps(r) + "\n")
    pick_log = json.loads(sorted((ROOT / "validation" / "logs").glob("cascades_pages_0134_pick_*.json"))[-1]
                          .read_text(encoding="utf-8"))
    read = [r for r in got if r["page"] == "read"]
    ex = [r["export_bytes"] for r in got if r["export_status"] == 200]
    mean_ex = sum(ex) / len(ex) if ex else 0
    mean_page = sum(r["page_bytes"] for r in read) / len(read) if read else 0
    whole_ex = pick_log["export_files"] * mean_ex
    whole_pages = pick_log["reports"] * len(read) / len(got) * mean_page if got else 0
    log = {"n": len(got), "seed": a.seed, "read": len(read),
           "gone": dict(collections.Counter(r.get("reason", r["page"]) for r in got if r["page"] != "read")),
           "export_bytes": sum(ex), "export_mean": round(mean_ex), "page_bytes": sum(r["page_bytes"] for r in got),
           "page_mean_read": round(mean_page), "page_max": max((r["page_bytes"] for r in read), default=0),
           "langs": dict(collections.Counter(r.get("lang") or "?" for r in read)),
           "whole_pick": {"reports": pick_log["reports"], "export_files": pick_log["export_files"],
                          "export_gb": round(whole_ex / 1e9, 2), "pages_gb": round(whole_pages / 1e9, 2),
                          "total_gb": round((whole_ex + whole_pages) / 1e9, 2)},
           "pages": [{k: v for k, v in r.items() if k != "url"} for r in got], "wall_s": round(time.time() - t0, 1)}
    path = pathlib.Path(a.log) if a.log else stamp("cascades_pages_0134_sample")
    path.write_text(json.dumps(log, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "pages"}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("pick", "sample"):
        s = sub.add_parser(name)
        s.add_argument("--store")
        s.add_argument("--seed", type=int, default=0)
        s.add_argument("--log")
    sub.choices["pick"].add_argument("--cutoff", default="2026-01-01")
    sub.choices["pick"].add_argument("--first-day", default="2015-02-18")
    sub.choices["pick"].add_argument("--episodes", type=int, default=EPISODES,
                                     help="episodes a link (seed 0); 0: every one (Nick, 2026-12-16), to pages_pick_all")
    sub.choices["pick"].add_argument("--b-root", default=B_ROOT, help="the B root the links share (a trial store's)")
    sub.choices["sample"].add_argument("--n", type=int, default=20)
    a = ap.parse_args()
    {"pick": pick, "sample": sample}[a.cmd](a)


if __name__ == "__main__":
    main()
