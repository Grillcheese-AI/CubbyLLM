"""exp_0100_wiki -- order 0100's new text: Wikipedia articles first created in the 30 days before the read.

For each language (en, fr): the page creations in the article namespace over the window (the wiki's recent-changes
list, ``rctype=new``, redirects left out), in a seeded order (the SHA-256 of ``0100:wiki:<lang>:<pageid>``); each
article's plain text as it stands now (TextExtracts) with its current revision id; kept when it is still an article
(not a redirect, not a disambiguation page) with at least ``--min-bytes`` of text, until ``--n`` are kept.

Each article is cut at paragraph ends into pieces of at most 2,000 bytes; a paragraph longer than that is cut at
sentence ends, and a sentence longer than that at the byte limit (on a character boundary). Every piece is scored
alone from the model's start token (``exp_0100_run.py --set wiki_<lang>``); bits a byte is the total of -log2 p over
the total bytes.

The text stays off the repo (``$CUBBY_DATASETS/wiki_new_0100/``: ``<lang>_articles.jsonl``, ``<lang>_pieces.jsonl``);
the repo keeps titles, page ids, revision ids, creation times and sizes
(``validation/logs/exp_0100_wiki_ids_<date>.json``). The requests name a generic client and wait between calls.

  <python> validation/exp_0100_wiki.py --lang en --lang fr [--n 500] [--days 30]

Wired: STANDALONE (order 0100's read).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
UA = "CubbyLLM-eval/0.1 (research evaluation)"
MAX_BYTES = 2000
SENT_END = re.compile(r"(?<=[.!?…])\s+")


def get(lang: str, params: dict, wait: float = 0.3) -> dict:
    q = urllib.parse.urlencode({"format": "json", "formatversion": 2, "maxlag": 5, **params})
    req = urllib.request.Request(f"https://{lang}.wikipedia.org/w/api.php?{q}", headers={"User-Agent": UA})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:              # too many requests / busy: wait as asked, then again
            if e.code not in (429, 503):
                raise
            pause = min(float(e.headers.get("Retry-After") or 0) or 10 * (attempt + 1), 120)
            print(f"  {lang}: HTTP {e.code}, waiting {pause:.0f}s", file=sys.stderr, flush=True)
            time.sleep(pause)
            continue
        except (TimeoutError, urllib.error.URLError) as e:     # a dropped connection: again, after a pause
            print(f"  {lang}: {e!r}, again in 10s", file=sys.stderr, flush=True)
            time.sleep(10)
            continue
        if d.get("error", {}).get("code") != "maxlag":
            time.sleep(wait)
            return d
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"{lang}: the wiki stayed busy")


def creations(lang: str, start: str, end: str, fetch=get) -> list[dict]:
    """Page creations in the article namespace between two ISO times (start older), redirects out."""
    out, cont = [], {}
    while True:
        d = fetch(lang, {"action": "query", "list": "recentchanges", "rctype": "new", "rcnamespace": 0,
                         "rcshow": "!redirect", "rcprop": "title|ids|timestamp", "rclimit": "max",
                         "rcstart": end, "rcend": start, "rcdir": "older", **cont})
        out += [{"pageid": c["pageid"], "title": c["title"], "created": c["timestamp"]}
                for c in d["query"]["recentchanges"]]
        print(f"  {lang}: {len(out)} creations so far", file=sys.stderr, flush=True)
        if "continue" not in d:
            return out
        cont = d["continue"]


def seeded(lang: str, pages: list[dict]) -> list[dict]:
    key = lambda p: hashlib.sha256(f"0100:wiki:{lang}:{p['pageid']}".encode()).hexdigest()  # noqa: E731
    seen, out = set(), []
    for p in sorted(pages, key=key):
        if p["pageid"] not in seen:
            seen.add(p["pageid"])
            out.append(p)
    return out


def article(lang: str, pageid: int, fetch=get) -> dict | None:
    d = fetch(lang, {"action": "query", "prop": "extracts|revisions|pageprops", "explaintext": 1,
                     "exsectionformat": "plain", "rvprop": "ids|timestamp", "pageids": pageid})
    pages = d.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing") or pages[0].get("ns") != 0:
        return None
    p = pages[0]
    if "redirect" in p or "disambiguation" in (p.get("pageprops") or {}):
        return None
    rev = (p.get("revisions") or [{}])[0]
    return {"pageid": p["pageid"], "title": p["title"], "revid": rev.get("revid"), "revised": rev.get("timestamp"),
            "text": (p.get("extract") or "").strip()}


def _cut_bytes(s: str, limit: int) -> list[str]:
    out, b = [], s.encode("utf-8")
    while len(b) > limit:
        head = b[:limit].decode("utf-8", errors="ignore")
        out.append(head)
        b = b[len(head.encode("utf-8")):]
    return out + ([b.decode("utf-8")] if b else [])


def pieces(text: str, limit: int = MAX_BYTES) -> list[str]:
    """Paragraphs packed into pieces of at most ``limit`` bytes; a longer paragraph by sentences, then by bytes."""
    units = []
    for para in (p.strip() for p in text.split("\n")):
        if not para:
            continue
        if len(para.encode("utf-8")) <= limit:
            units.append(para)
            continue
        for sent in SENT_END.split(para):
            units += _cut_bytes(sent, limit) if len(sent.encode("utf-8")) > limit else [sent]
    out, cur = [], ""
    for u in units:
        joined = f"{cur}\n{u}" if cur else u
        if len(joined.encode("utf-8")) <= limit:
            cur = joined
        else:
            out.append(cur)
            cur = u
    return out + ([cur] if cur else [])


def collect(lang: str, n: int, days: int, min_bytes: int, now: dt.datetime, fetch=get) -> tuple[list, dict]:
    end = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    start = (now - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cands = seeded(lang, creations(lang, start, end, fetch))
    kept, why = [], {"gone_or_redirect": 0, "too_short": 0}
    for c in cands:
        if len(kept) >= n:
            break
        a = article(lang, c["pageid"], fetch)
        if a is None:
            why["gone_or_redirect"] += 1
        elif len(a["text"].encode("utf-8")) < min_bytes:
            why["too_short"] += 1
        else:
            kept.append(a | {"created": c["created"]})
            if len(kept) % 50 == 0:
                print(f"  {lang}: {len(kept)} kept", file=sys.stderr, flush=True)
    return kept, {"window": [start, end], "creations": len(cands), "looked_at": sum(why.values()) + len(kept),
                  "kept": len(kept), "left_out": why}


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", action="append", required=True)
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--min-bytes", type=int, default=500)
    a = ap.parse_args(argv)
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    out = pathlib.Path(expand("$CUBBY_DATASETS")) / "wiki_new_0100"
    out.mkdir(parents=True, exist_ok=True)
    log = {"order": "0100", "date": now.strftime("%Y-%m-%d"), "fetched_at": now.isoformat(), "client": UA,
           "max_piece_bytes": MAX_BYTES, "min_article_bytes": a.min_bytes, "langs": {}}
    for lang in a.lang:
        kept, info = collect(lang, a.n, a.days, a.min_bytes, now)
        with open(out / f"{lang}_articles.jsonl", "w", encoding="utf-8") as fa, \
             open(out / f"{lang}_pieces.jsonl", "w", encoding="utf-8") as fp:
            for art in kept:
                fa.write(json.dumps(art, ensure_ascii=False) + "\n")
                for j, t in enumerate(pieces(art["text"])):
                    fp.write(json.dumps({"id": f"{art['pageid']}/{j}", "title": art["title"], "revid": art["revid"],
                                         "text": t}, ensure_ascii=False) + "\n")
        log["langs"][lang] = info | {"articles": [{"pageid": x["pageid"], "title": x["title"], "revid": x["revid"],
                                                   "created": x["created"], "bytes": len(x["text"].encode("utf-8")),
                                                   "pieces": len(pieces(x["text"]))} for x in kept]}
        print(lang, {k: v for k, v in info.items()}, flush=True)
    p = ROOT / "validation" / "logs" / f"exp_0100_wiki_ids_{log['date']}.json"
    p.write_text(json.dumps(log, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("->", p.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
