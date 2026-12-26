"""validation/probe_prominence_0147.py -- why item 4's rule took none of the fresh set's shared names (0147; a probe).

On 0147's acceptance read, 15 claims asked their subject back ("which one do you mean?"), with the prominence rule
on (``CB_CLAIM_PROMINENT=1``). The rule (``claim_prominent.picker``) takes a shared name's item only when all hold:
the store's ``name`` lookup is not ``too_many``; at most ``CANDIDATES_MAX`` items; the top item has at least
``RATIO`` times the runner-up's in-links and ``FLOOR`` of its own; and that item is one of the loop's namesakes
for the name (``worlds[0].namesakes``: the board's ``Stores``, whose first read-only world with an answer is the
store's). This probe asks each condition apart, on the store world built as the board builds it
(``cubby_serve.wd_world.build``): CPU only (the ``wdstore`` process), no model, no card.

    python validation/probe_prominence_0147.py --rows validation/logs/claims_0147_fresh_2026-12-26.jsonl \
        --out validation/logs/prominence_fresh_0147_<date>.json --local <names.local.json> [--code <the freeze>]

``--out`` (committed) keeps each claim's conditions and counts, no name and no label; ``--local`` keeps them too.
``--code``: the checkout whose code is probed (the read's freeze), ahead of this one on the path.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
__wiring__ = "STANDALONE"


def asked_back(rows: list) -> list:
    """(claim, subject, lang) for each claim whose turns asked the name back, in the file's order."""
    seen, out = set(), []
    for r in rows:
        if r.get("verdict") == "which" and r["claim"] not in seen:
            seen.add(r["claim"])
            out.append((r["claim"], r.get("want_subj"), r.get("lang", "en")))
    return out


def probe(world, name: str, lang: str) -> dict:
    """Each of the rule's conditions for ``name``, and the first one that fails."""
    from cubbyllm.reasoning import claim_prominent as P
    ask = world.ask
    by = world.namesakes(name) or {}
    got = ask({"op": "name", "text": str(name)}) or {}
    out = {"name": name, "lang": lang, "loop_namesakes": len(by), "too_many": "too_many" in got}
    if out["too_many"]:
        return {**out, "fails": "too_many"}
    cands = {h["id"] for h in got.get("hits", []) if h.get("id") and h.get("how") in ("exact", "folded")
             and h.get("kind") in (0, 1) and h.get("lang") in ("en", "fr", "mul")}
    out["candidates"] = len(cands)
    if len(cands) > P.CANDIDATES_MAX:
        return {**out, "fails": "candidates_max"}
    links = {c: int((ask({"op": "pointing_at", "value": c, "limit": 1}) or {}).get("total", 0)) for c in cands}
    ranked = sorted(links.items(), key=lambda kv: (-kv[1], kv[0]))
    out["top4"] = [{"id": q, "in_links": n, "label": P.label(ask, q, lang), "in_loop_namesakes": q in by}
                   for q, n in ranked[:4]]
    first = ranked[0][1] if ranked else 0
    second = ranked[1][1] if len(ranked) > 1 else 0
    out["ratio"] = round(first / second, 2) if second else None
    taken = P.top(links)
    if taken is None:
        return {**out, "fails": "floor" if first < P.FLOOR else "ratio"}
    out["taken"] = taken
    if len(by) <= 1:                                     # claim_turn._taken: a name one item holds is not shared
        return {**out, "fails": "not_shared_in_loop"}
    return {**out, "fails": None if taken in by else "not_in_loop_namesakes"}


def bare(g: dict) -> dict:
    """``g`` without the names: the subject and the candidates' labels go only to the local file."""
    out = {k: v for k, v in g.items() if k not in ("name", "top4")}
    if "top4" in g:
        out["top4"] = [{k: v for k, v in t.items() if k != "label"} for t in g["top4"]]
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--local", required=True, help="the names and labels too (never committed)")
    ap.add_argument("--code")
    a = ap.parse_args(argv)
    if a.code:
        sys.path.insert(0, str(pathlib.Path(a.code).resolve()))
    from cubby_serve import wd_world
    from cubbyllm.reasoning import claim_prominent as P
    rows = [json.loads(x) for x in open(a.rows, encoding="utf-8")]
    world = wd_world.build(log=print, strict=False)
    got = [{"claim": c, **probe(world, s, lang)} for c, s, lang in asked_back(rows)]
    fails = {}
    for g in got:
        fails[str(g["fails"])] = fails.get(str(g["fails"]), 0) + 1
    rep = {"what": "order 0147: item 4's rule, condition by condition, on the fresh set's asked-back names (a probe)",
           "rows": pathlib.Path(a.rows).name, "rule": {"ratio": P.RATIO, "floor": P.FLOOR, "max": P.CANDIDATES_MAX},
           "fails": fails}
    pathlib.Path(a.local).write_text(json.dumps({**rep, "names": got}, ensure_ascii=False, indent=1), encoding="utf-8")
    pathlib.Path(a.out).write_text(json.dumps({**rep, "claims": [bare(g) for g in got]}, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
    print(json.dumps(fails))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
