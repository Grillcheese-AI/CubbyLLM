"""fiction_in_reality_0144 -- order 0144: fictional entities in the reality-tagged shards built from Wikidata items
(Cowork, 2026-12-26 01:37, before the world-leak set).

An item is **fictional** when one of its P31 classes is "fictional entity" (Q14897293) or under it by subclass of
(the store's own closure: ``<store>.cues.sqlite``'s ``fictional`` table, `wd_store_cues`), and a **character** when
that class also reaches "fictional character" (Q95074) by subclass of (walked here, each class's P279 in the store).
Three counts, each fictional and character:
- **the dev facts:** the entities of the facts file in the draw's order, as `dev_facts_0144.build` takes them (the
  first 21,500 with facts: the tiers' 19,500 and the 2,000 never shown; then the held-out tail's);
- **the facts shard's pool:** the top 200,000 items by Wikipedias (the dev facts' draw, 0109's held ones out), which
  the main facts are drawn from;
- **the entity lines** (0109's `entities` shard: every item with an English or French Wikipedia page): every item of
  a fictional class (``who P31``), kept when its English or French sitelink is in the store.
Counts only go to the log; the dev facts' fictional Q-ids go to ``--drop-out`` (a local file, one a line), which
``dev_facts_0144.py build --drop`` leaves out before the tiers are drawn.

  python validation/builders/fiction_in_reality_0144.py --facts <facts.local.jsonl> --drop-out <fictional.txt>
      [--no-lines] [--out validation/logs/fiction_in_reality_0144_<date>.json]

Wired: STANDALONE (a check; `dev_facts_0144` reads its drop file).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import sqlite3
import sys

__wiring__ = "STANDALONE"
HERE = os.path.dirname(os.path.abspath(__file__))
FICTIONAL_ENTITY, CHARACTER = "Q14897293", "Q95074"


def fictional_classes(cues: str) -> set:
    with sqlite3.connect(cues) as c:
        return {r[0] for r in c.execute("select qid from fictional")} | {FICTIONAL_ENTITY}


def character_classes(up, fictional: set) -> set:
    """The fictional classes that reach Q95074 by subclass of; ``up(q)`` -> q's P279 values."""
    memo: dict = {CHARACTER: True}

    def reaches(q, path=()):
        if q in memo:
            return memo[q]
        if q in path:                                   # a cycle of subclass-of edges
            return False
        memo[q] = any(reaches(p, path + (q,)) for p in up(q))
        return memo[q]
    return {q for q in fictional if reaches(q)}


def classify(types: dict, fictional: set, characters: set) -> dict:
    """q -> "character" or "fictional", from each item's P31 classes; items of neither left out."""
    out = {}
    for q, ts in types.items():
        ts = set(ts or ())
        if ts & characters:
            out[q] = "character"
        elif ts & fictional:
            out[q] = "fictional"
    return out


def en_or_fr(sitelinks) -> bool:
    """The store's sitelinks ([site's URL, title] pairs: it keeps enwiki and frwiki only) hold either page."""
    return any(str(s[0] if isinstance(s, (list, tuple)) and s else s).startswith(("https://en.wikipedia.org",
                                                                                 "https://fr.wikipedia.org"))
               for s in sitelinks or ())


def tally(qs, kinds: dict, known=None) -> dict:
    """The counts; ``known`` (the items the store holds) adds ``in_store``: the hot store keeps fewer items than the
    Wikipedias count ranks, and an item it lacks is in no shard built from it."""
    c = collections.Counter(kinds.get(q) for q in qs)
    out = {"entities": len(qs), "fictional": c["fictional"] + c["character"], "of_which_characters": c["character"]}
    return out if known is None else {"entities": len(qs), "in_store": sum(q in known for q in qs), **{
        k: v for k, v in out.items() if k != "entities"}}


def dev_groups(rows: list[dict], drawn: list[str]) -> dict:
    """The facts file's entities as dev_facts_0144 takes them: in the draw's order, those with facts."""
    sys.path.insert(0, HERE)
    import dev_facts_0144 as D
    by, _n = D.entities(rows)
    order = [q for q in drawn if q in by]
    return {"tiers_and_never": order[:D.N_ENT], "shown": order[:D.N_SHOWN], "never": order[D.N_SHOWN:D.N_ENT],
            "tail": order[D.N_ENT:]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--facts", required=True, help="the dev facts' facts file (core_facts_0144's walk)")
    ap.add_argument("--drop-out", required=True, help="the dev facts' fictional Q-ids, one a line (local)")
    ap.add_argument("--no-lines", action="store_true", help="skip the entity lines' count (every fictional class)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
    import numpy as np
    import dev_facts_0144 as D
    from cubbyllm.local_paths import value
    from cubby_serve.board.store_client import StoreClient
    store = os.path.normpath(value("CUBBY_WD_STORE"))
    ask = StoreClient(value("CUBBY_WDSTORE_EXE"), store).ask
    wp = np.load(os.path.join(os.path.dirname(store), "wikidata_sitelinks", "wikipedias_per_item.npy"))
    fictional = fictional_classes(store + ".cues.sqlite")
    gets: dict = {}

    def get(q):
        if q not in gets:
            gets[q] = ask({"op": "get", "id": q}) or {}
        return gets[q]

    def up(q):
        return [s["value"]["entity"] for s in get(q).get("statements", []) if s.get("pid") == 279
                and s.get("best") and isinstance(s.get("value"), dict) and "entity" in s["value"]]
    characters = character_classes(up, fictional)

    def types(ids):
        out = {}
        for i in range(0, len(ids), 1000):
            got = ask({"op": "brief", "ids": ids[i:i + 1000], "lang": "en"}) or {}
            out.update({q: b.get("types") for q, b in got.items() if isinstance(b, dict)})
        return out
    rows = [json.loads(t) for t in open(a.facts, encoding="utf-8")]
    drawn = D.draw(wp)
    groups = dev_groups(rows, drawn)
    pool = drawn
    typed = types(sorted(set(pool) | {q for g in groups.values() for q in g}))
    kinds = classify(typed, fictional, characters)
    res = {"order": "0144", "date": datetime.date.today().isoformat(), "classes": {
        "fictional": len(fictional), "characters": len(characters)},
        "dev_facts": {k: tally(v, kinds) for k, v in groups.items()},
        "facts_pool_top200k": tally(pool, kinds, set(typed))}
    drop = sorted({q for g in groups.values() for q in g if q in kinds}, key=lambda q: int(q[1:]))
    with open(a.drop_out, "w", encoding="utf-8") as f:
        f.writelines(q + "\n" for q in drop)
    if not a.no_lines:
        items: set = set()
        for c in sorted(fictional):
            got = ask({"op": "who", "pid": 31, "value": c, "limit": 1_000_000}) or {}
            items.update(h[0] for h in got.get("hits", []))
        paged = [q for q in items if 0 <= int(q[1:]) < len(wp) and wp[int(q[1:])] > 0]
        en_fr = [q for q in paged if en_or_fr(get(q).get("sitelinks"))]
        k2 = classify(types(en_fr), fictional, characters)
        res["entity_lines"] = {"fictional_items": len(items), "with_any_wikipedia": len(paged),
                               **tally(en_fr, k2)}
    out = a.out or os.path.join(os.path.dirname(HERE), "logs", f"fiction_in_reality_0144_{res['date']}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
