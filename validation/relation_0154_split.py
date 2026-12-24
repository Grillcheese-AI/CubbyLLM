"""validation/relation_0154_split.py -- order 0154's development table (Cowork, 14:24): two reads of one spent set at
two commits, the gain split by cause where the rows let it be. A question answered right in the new read and refused
in the base is put under one cause, the first that holds:

- **an error body** (the cache): one of the base walk's searches (the walked entity, and its bare key) hashes to a
  body moved aside on 2026-12-24 (`e65f7b7`'s fix; the base commit predates it);
- **the tail pin** (the base walk's entity differs from its seed: the tail was re-cut);
- **the relation placed** (French, or English refused on coverage or the relation): the new record's placement
  replaced the seat's wording;
- **the item read by its id** (English, base `retrieval_exhausted`): the new placement handed the item to the source;
- otherwise **other**, listed.

A question right in the base and not in the new read is listed (regression), as is a wrong answer in either.

    python validation/relation_0154_split.py <set> <base read> <new read> <moved bodies dir> --out <split.json>
        [--base-history <the base read's history, when it is not beside the read>]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relation_0154_score import _right, _wrong, outcomes, walked  # noqa: E402

__wiring__ = "STANDALONE"

COVER = {"plan_does_not_cover_question", "unknown_relation", "ambiguous_relation"}


def search_key(text: str) -> str:
    """The source's cache key for its name search (`wikidata_resolve`: en, limit 5; `_get` adds format=json)."""
    params = {"action": "wbsearchentities", "search": text, "language": "en", "limit": 5, "format": "json"}
    return hashlib.sha256(urllib.parse.urlencode(sorted(params.items())).encode()).hexdigest()[:24]


def cause(q, base, new, ents, seed, bodies) -> str:
    from cubbyllm.sources.wikidata_resolve import bare_key
    keys = {search_key(e) for e in ents} | {search_key(bare_key(e)) for e in ents}
    if keys & bodies:
        return "an error body (the cache)"
    if ents and any(e != seed for e in ents):
        return "the tail pin"
    pr = new.get("placed_relation") or {}
    if pr.get("case") != "placed":
        return "other"
    if q["lang"] == "fr" or base.get("reason") in COVER:
        return "the relation placed"
    if base.get("reason") == "retrieval_exhausted":
        return "the item read by its id"
    return "other"


def split(qs_list: list, base_read: str, new_read: str, bodies_dir: str, base_history: str | None = None) -> dict:
    from loop_wrongs_0150 import Store
    qs = {q["id"]: q for q in qs_list}
    st = Store()
    b, n, walks = outcomes(qs, base_read, st.names), outcomes(qs, new_read, st.names), walked(base_read, base_history)
    bodies = {p.stem for p in pathlib.Path(bodies_dir).glob("*.json")}
    table, lists = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for i, (bd, bs) in b.items():
        if i not in n:
            continue
        nd, ns = n[i]
        q = qs[i]
        row = f"{q['lang']} {q['pid']}"
        if _right(bs) and _right(ns):
            table[row]["right in both"] += 1
        elif _right(ns):
            ents, _ = walks.get(bd["text"], ([], None))
            c = cause(q, bd["rec"], nd["rec"], ents, bd["rec"].get("seed"), bodies)
            table[row]["gained: " + c] += 1
            lists[c].append({"id": i, "text": q["text"], "base_reason": bd["rec"].get("reason")})
        elif _right(bs):
            table[row]["lost"] += 1
            lists["lost"].append({"id": i, "text": q["text"], "new_reason": nd["rec"].get("reason")})
        else:
            table[row][f"refused in both: {nd['rec'].get('reason')}"] += 1
        for tag, s, d in (("base", bs, bd), ("new", ns, nd)):
            if _wrong(s):
                table[row][f"wrong in {tag}"] += 1
                lists[f"wrong in {tag}"].append({"id": i, "text": q["text"], "answer": d["rec"].get("answer")})
    return {"table": {k: dict(sorted(v.items())) for k, v in sorted(table.items())}, "lists": dict(lists),
            "bodies": len(bodies)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("base")
    ap.add_argument("new")
    ap.add_argument("bodies")
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-history", help="the base read's history file, when it is not beside the read")
    a = ap.parse_args(argv)
    rep = split([json.loads(x) for x in open(a.set, encoding="utf-8")], a.base, a.new, a.bodies, a.base_history)
    rep.update(base=pathlib.Path(a.base).name, new=pathlib.Path(a.new).name)
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in rep["table"].items():
        print(k, v)
    for k, v in rep["lists"].items():
        print(f"{k}: {len(v)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
