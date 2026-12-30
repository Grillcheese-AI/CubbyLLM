"""validation/cache_inventory_0175.py -- order 0175, item 0: what the shared Wikidata cache holds, read-only.

Every file in the cache folder is read once and sorted by what its body is. The cache keys a file by a hash of the
request, so the body is the only witness:
- ``search_item`` / ``search_property``: a ``wbsearchentities`` answer. Its ``searchinfo.search`` is the text that was
  searched, which is an asker's words whenever the search came from a question.
- ``claims`` / ``labels`` / ``missing``: a ``wbgetentities`` answer: the world's record of items or properties.
- ``pageprops``: an ``action=query`` answer (the web source's title to item). Its ``normalized`` and ``redirects``
  hold the title that was asked.
- ``_links.json`` (the name table: fact text -> items) and ``_choices.json`` (the clarify picks: name|candidates ->
  votes by asker), beside the cache.
- the files a run sets aside: ``.torn``, ``.error``, ``.part``.

Nothing is moved, written or deleted in the cache. The output holds counts, and the texts of one window only (``--show``,
the minutes 0172's two-session reads wrote, whose turns were written for that order); no other search text is shown.

    python validation/cache_inventory_0175.py --out <json> [--show 2026-12-27T21:00 2026-12-27T21:05]

Wired: STANDALONE (validation; reads the data folder only).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
__wiring__ = "STANDALONE"


def kind(body) -> str:
    if not isinstance(body, dict):
        return "not_an_object"
    if "searchinfo" in body or ("search" in body and isinstance(body.get("search"), list)):
        ids = [h.get("id", "") for h in body.get("search") or [] if isinstance(h, dict)]
        return "search_property" if ids and all(i.startswith("P") for i in ids) else "search_item"
    if "entities" in body:
        ents = [e for e in (body.get("entities") or {}).values() if isinstance(e, dict)]
        if ents and all("missing" in e for e in ents):
            return "missing"
        return "claims" if any("claims" in e for e in ents) else "labels"
    if "query" in body:
        return "pageprops"
    return "other"


def asked(body, k: str) -> list[str]:
    """The asked text a body keeps: the search, or the title a page query normalized or followed."""
    if k.startswith("search"):
        return [str((body.get("searchinfo") or {}).get("search", ""))]
    if k == "pageprops":
        q = body.get("query") or {}
        return [str(x.get("from", "")) for x in (q.get("normalized") or []) + (q.get("redirects") or [])]
    return []


def scan(cache: pathlib.Path, show: tuple[float, float] | None) -> dict:
    out = {"cache": "$CUBBY_DATA/wikidata_cache", "files": 0, "bytes": 0, "by_kind": collections.Counter(),
           "bytes_by_kind": collections.Counter(), "keep_asked_text": collections.Counter(), "aside": collections.Counter(),
           "by_day": collections.Counter(), "window": [], "unreadable": 0}
    for p in cache.iterdir():
        if not p.is_file():
            continue
        st = p.stat()
        out["files"] += 1
        out["bytes"] += st.st_size
        day = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d")
        if p.name.startswith("_"):
            k, body = p.name, None
        elif p.suffix in (".torn", ".error", ".part"):
            out["aside"][p.suffix] += 1
            k, body = "aside" + p.suffix, None
        else:
            try:
                body = json.loads(p.read_text(encoding="utf-8"))
            except (ValueError, UnicodeDecodeError):
                out["unreadable"] += 1
                continue
            k = kind(body)
        out["by_kind"][k] += 1
        out["bytes_by_kind"][k] += st.st_size
        out["by_day"][day] += 1
        texts = [t for t in asked(body, k) if t] if body is not None else []
        if texts:
            out["keep_asked_text"][k] += 1
        if show and show[0] <= st.st_mtime <= show[1]:
            row = {"file": p.name, "kind": k, "mtime": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%H:%M:%S"),
                   "bytes": st.st_size}
            if texts:
                row["asked"] = texts
            if body is not None and k in ("claims", "labels"):
                row["items"] = sorted((body.get("entities") or {}))[:20]
            out["window"].append(row)
    out["window"].sort(key=lambda r: r["mtime"])
    return out


def tables(cache: pathlib.Path) -> dict:
    """The two tables beside the cache, by count: the name table's links, and the choice ledger's ambiguities,
    votes and askers (no key shown: a link's key is a fact text, which carries an asker's spelling of a name)."""
    got = {}
    p = cache / "_links.json"
    if p.exists():
        links = json.loads(p.read_text(encoding="utf-8"))
        got["_links.json"] = {"facts": len(links), "items": sum(len(v) for v in links.values()),
                              "facts_with_two_items": sum(1 for v in links.values() if len(v) > 1),
                              "mtime": datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")}
    p = cache / "_choices.json"
    if p.exists():
        ch = json.loads(p.read_text(encoding="utf-8"))
        votes = [v for amb in ch.values() if isinstance(amb, dict) for v in (amb.get("votes") or amb).values()
                 if isinstance(v, dict)]
        askers = {w for amb in ch.values() if isinstance(amb, dict) for w in (amb.get("votes") or amb)}
        got["_choices.json"] = {"ambiguities": len(ch), "votes": len(votes), "askers": len(askers),
                                "mtime": datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")}
    return got


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--show", nargs=2, metavar=("FROM", "TO"), help="local times, ISO: list this window's files")
    a = ap.parse_args(argv)
    from cubbyllm.sources.wikidata_aliases import CACHE
    show = tuple(datetime.datetime.fromisoformat(x).timestamp() for x in a.show) if a.show else None
    got = scan(pathlib.Path(CACHE), show)
    got["tables"] = tables(pathlib.Path(CACHE))
    got["by_day"] = dict(sorted(got["by_day"].items()))
    pathlib.Path(a.out).write_text(json.dumps(got, indent=1, ensure_ascii=False, default=dict) + "\n", encoding="utf-8")
    print(json.dumps({k: got[k] for k in ("files", "bytes", "by_kind", "keep_asked_text", "aside", "unreadable")},
                     default=dict), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
