"""validation/census_0163.py -- order 0163's item 0: where the boot store's wiki world and the Wikidata store both hold
a value for one subject and one property, how many agree. Reported before anything is built; no set is read.

- **The wiki world** as the boot store mounts it: `wikikg.load_triples` through `hygiene` (the mount's mending).
- **Its relation to a property:** the noun the world loads the relation as (`wikikg_relations.relation_entry`), read
  against the property table by `place_relation.one` (a label first, else a single alias), as a placement would. A
  relation whose noun names no single property is left out, and counted.
- **The reading** (item 0b, Cowork 05:02): a relation of the form "os" ("o is the noun of s") is s's property, one of
  the form "so" ("s is the noun of o") o's, as the walk reads the fact. The first run (`census_0163_2026-12-26`) read
  every relation as s's: wrong on the form "so", 2,109 rows not the same and 144 on mixed forms.
- **The rows file** keeps every compared row, the same ones too (0b: the agreement class is drawn from them).
- **The subject:** the de-camel-cased name, looked up in the store's name index (`op: name`), its exact and folded
  hits as the placement keeps them (`store_client.relation_store`). The items that carry the property (truthy
  statements) are kept. One item: compared. Several: a shared name, counted apart (shared names
  are their own order). None: the store holds no value under that name, counted.
- **The comparison** (`compare`), per value the wiki world holds, against every truthy store value:
  - an item: `same` when the wiki value's words equal one of the item's EN, FR or mul labels or aliases (the
    scorer's `norm`). `more words` when they begin with one of them and go on ("Indianapolis Indiana US" against
    "Indianapolis"). Those words are the same place when they name the store item's own containers, its P131 chain
    or its P17, by the store (Cowork, 03:25: `contained`): then `same`. When the words left are, whole, the store's
    name of another place (an item with P131 or P17 that is no container: "Springfield Illinois" against a
    Springfield in Missouri): `differ`. Else it stays `more words`, counted apart. Else `differ`;
  - a date, at the store's precision as the walk says it (`wd_store_values.say_time`: the year, the month, or the
    day; a Julian date as its year): `same` or `differ` at that precision, or `coarser` when the wiki world gives
    fewer parts than the store says (and whether the parts it gives agree);
  - any other datatype: `not compared`.
  A subject's outcome is its worst value's: differ, then more words, then coarser, then same.
- **The constraints** each compared property carries in the store (truthy P2302 values): the single-value
  constraint (Q19474404) and the single-best-value constraint (Q52060874), for item 2.

    python validation/census_0163.py --out validation/logs/census_0163_<date>.json [--limit N] [--seed 163]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import random
import re
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]

__wiring__ = "STANDALONE"

WORST = ("differ", "more words", "coarser", "same")
CONSTRAINTS = {"Q19474404": "single value", "Q52060874": "single best value"}
ISO = re.compile(r"^(-?\d{1,4})(?:-(\d{2}))?(?:-(\d{2}))?$")
SAID = re.compile(r"^(?:(?:(\d{1,2}) )?([A-Z][a-z]+) )?(\d{1,4})( BC)?$")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


def norm(s) -> str:
    from loop_wrongs_0150_score import norm as n
    return n(s)


def wiki_date(text: str) -> tuple | None:
    """(year, month or None, day or None) of a wiki date as written ("1848-03-10", "218", "1972-03")."""
    m = ISO.match(str(text).strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)) if m.group(2) else None, int(m.group(3)) if m.group(3) else None


def said_date(said: str) -> tuple | None:
    """(year, month or None, day or None) of a date as `say_time` says it ("16 April 1635", "April 1635", "86 BC")."""
    m = SAID.match(said or "")
    if not m or (m.group(2) and m.group(2) not in MONTHS):
        return None
    y = int(m.group(3)) * (-1 if m.group(4) else 1)
    return y, MONTHS.index(m.group(2)) + 1 if m.group(2) else None, int(m.group(1)) if m.group(1) else None


def compare(wiki: str, store: list) -> str:
    """One wiki value against the store's values: {"names": [...]} items or {"date": (y, m, d)} dates (module doc)."""
    if not store:
        return "not compared"
    if "date" in store[0]:
        w = wiki_date(wiki)
        if w is None:
            return "differ"
        out = set()
        for s in store:
            parts = [i for i in range(3) if s["date"][i] is not None]
            if any(w[i] is None for i in parts):
                given = [i for i in parts if w[i] is not None]
                out.add("coarser" if all(w[i] == s["date"][i] for i in given) else "differ")
            else:
                out.add("same" if all(w[i] == s["date"][i] for i in parts) else "differ")
        return min(out, key=lambda o: -WORST.index(o))
    v, names = norm(wiki), {norm(n) for s in store for n in s["names"]} - {""}
    if v in names:
        return "same"
    if any(v.startswith(n + " ") for n in names):
        return "more words"
    return "differ"


def entity(s: dict) -> str | None:
    """A statement's item value; None for a date, a string, or "somevalue" / "novalue" (a bare string)."""
    v = s.get("value")
    return v.get("entity") if isinstance(v, dict) else None


def contained(rest: str, names: list) -> bool:
    """Whether the words left after the store's name are, whole, a run of its containers' names (each as `norm`)."""
    words, cut = rest.split(), [n.split() for n in {norm(x) for x in names} - {""}]
    def at(i: int) -> bool:
        return i == len(words) or any(words[i:i + len(c)] == c and at(i + len(c)) for c in cut)
    return bool(words) and at(0)


def containers(st, qid: str, depth: int = 8) -> tuple:
    """(names, ids) of an item's P131 chain and the P17 of each item in it, by the store."""
    out, seen, todo = [], {qid}, [qid]
    for _ in range(depth):
        nxt = []
        for q in todo:
            for s in st.truthy(q, 131) + st.truthy(q, 17):
                c = entity(s)
                if c and c not in seen:
                    seen.add(c)
                    out += st.names(c)
                    if s["pid"] == 131:
                        nxt.append(c)
        todo = nxt
    return out, seen - {qid}


def settle(st, wiki: str, store: list) -> str:
    """`compare`, then a `more words` read against the containers of each store value whose name it begins with."""
    out = compare(wiki, store)
    if out != "more words":
        return out
    v, rests = norm(wiki), []
    for s in store:
        for n in {norm(x) for x in s["names"]} - {""}:
            if v.startswith(n + " ") and s.get("id"):
                names, ids = containers(st, s["id"])
                if contained(v[len(n) + 1:], names):
                    return "same"
                rests.append((v[len(n) + 1:], ids))
    for rest, ids in rests:
        if any(st.truthy(q, 131) or st.truthy(q, 17) for q in st.items(rest) - ids):
            return "differ"
    return out


def constraints(st, pid: str) -> list:
    """The P2302 constraints of `CONSTRAINTS` a property carries in the store (truthy statements)."""
    return sorted({CONSTRAINTS[e] for s in st.truthy(pid, 2302) if (e := entity(s)) in CONSTRAINTS})


class Exact:
    """The store, its name lookups kept to exact and folded hits (as `store_client.relation_store().items`)."""

    def __init__(self, st):
        self.st = st

    def items(self, text: str) -> set:
        hits = (self.st.ask({"op": "name", "text": text}) or {}).get("hits") or []
        return {h["id"] for h in hits if h.get("how") in ("exact", "folded") and h.get("id")}

    def __getattr__(self, k):
        return getattr(self.st, k)


def worst(outcomes: list) -> str:
    return min(outcomes, key=WORST.index)


def store_values(st, qid: str, pid: int, datatype: str) -> list:
    """The store's truthy values of one item and property, as `compare` reads them."""
    from cubbyllm.worlds.wd_store_values import say_time
    out = []
    for s in st.truthy(qid, pid):
        v = s.get("value") if isinstance(s.get("value"), dict) else {}
        if datatype == "wikibase-item" and "entity" in v:
            out.append({"id": v["entity"], "names": st.names(v["entity"])})
        elif datatype == "time" and "typed" in v:
            node = (st.entity(qid).get("nodes") or {}).get(s.get("value_node") or "")
            d = said_date(say_time(v["typed"][0], node) or "")
            if d:
                out.append({"date": d, "said": say_time(v["typed"][0], node)})
    return out


def relations(triples, table: dict) -> dict:
    """{relation: pid} for each relation whose loaded noun names one property (`place_relation.one`)."""
    from cubbyllm.reasoning.place_relation import one
    from cubbyllm.worlds.wikikg_relations import relation_entry
    out = {}
    for r in {r for _, r, _ in triples}:
        pid = one(relation_entry(r)[0], table)
        if pid is not None:
            out[r] = pid
    return out


def census(triples, rel: dict, props: dict, st, decamel, limit=None, log=None) -> dict:
    by = collections.defaultdict(lambda: collections.defaultdict(list))     # pid -> subject -> [wiki values]
    from cubbyllm.worlds.wikikg_relations import relation_entry
    for s, r, o in triples:
        if r in rel:                                     # 0b: "s is the noun of o" (form so) is o's property, s its value
            s, o = (o, s) if relation_entry(r)[2] == "so" else (s, o)
            by[rel[r]][s].append((r, decamel(o) if props[rel[r]]["datatype"] == "wikibase-item" else o))
    res, rows = {}, []
    for pid in sorted(by, key=lambda p: -len(by[p])):
        dt, c, n = props[pid]["datatype"], collections.Counter(), 0
        if dt not in ("wikibase-item", "time"):
            c["not compared (datatype)"] = len(by[pid])
        for subj, vals in by[pid].items() if not c else ():
            if limit is not None and n >= limit:
                break
            n += 1
            name = decamel(subj)
            items = [q for q in sorted(st.items(name)) if st.truthy(q, int(pid[1:]))]
            if not items:
                c["the store holds no value under the name"] += 1
                continue
            if len(items) > 1:
                c["shared name"] += 1
                continue
            sv = store_values(st, items[0], int(pid[1:]), dt)
            if not sv:
                c["not compared (store value)"] += 1
                continue
            out = worst([settle(st, v, sv) for _, v in vals])
            c[out] += 1
            c["several wiki values"] += len({v for _, v in vals}) > 1
            rows.append({"pid": pid, "subject": name, "qid": items[0], "relations": sorted({r for r, _ in vals}),  # 0b:
                         "wiki": sorted({v for _, v in vals}), "store": [x.get("said") or x["names"][:3] for x in sv],
                         "outcome": out})                # every compared row, the same ones too
        if log:
            log(f"{pid} {n} subjects, {time.strftime('%H:%M:%S')}")
        compared = sum(c[k] for k in WORST)
        res[pid] = {"label": props[pid]["label"].get("en"), "datatype": dt,
                    "constraints": constraints(st, pid) if compared else None,
                    "relations": sorted({r for r, p in rel.items() if p == pid}), "subjects": len(by[pid]),
                    "both hold one item's value": compared, **dict(c)}
    return {"properties": res, "rows": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=None, help="subjects a property (a pilot)")
    ap.add_argument("--seed", type=int, default=163)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from cubbyllm.reasoning.place_relation import load
    from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE
    from cubbyllm.worlds.wikikg import TRIPLETS, decamel, hygiene, load_triples
    from loop_wrongs_0150 import Store
    t0 = time.time()
    raw = load_triples(TRIPLETS)
    triples, mended = hygiene(raw)
    props = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8"))["properties"]
    rel = relations(triples, load())
    out = census(triples, rel, props, Exact(Store()), decamel, a.limit, log=lambda s: print(s, flush=True))
    rows = out.pop("rows")
    differ = [r for r in rows if r["outcome"] != "same"]
    pick = random.Random(a.seed).sample(differ, min(20, len(differ)))
    tot = collections.Counter()
    for p in out["properties"].values():
        tot.update({k: v for k, v in p.items() if isinstance(v, int)})
    res = {"triples": len(raw), "after hygiene": len(triples), "hygiene": mended,
           "relations named one property": len(rel), "properties": len(out["properties"]),
           "limit": a.limit, "seed": a.seed, "minutes": round((time.time() - t0) / 60, 1), "totals": dict(tot),
           "by property": out["properties"], "not the same, every row": sum(r["outcome"] != "same" for r in rows),
           "rows kept (the same too)": len(rows), "sampled": pick,
           "not the same, by property": dict(collections.Counter(r["pid"] for r in rows if r["outcome"] != "same").most_common())}
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    pathlib.Path(a.out).with_suffix(".rows.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("by property", "sampled")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
