"""validation/census_places_0163.py -- order 0163's census, items 2b and 2c (Cowork, 2026-12-26, 04:01): the census's
rows that are not the same, read again on the place properties, and the subject a name may not place.

Read from `census_0163`'s rows file (every row not the same, with the store item found by the subject's name):

- **The place rows:** the rows of a property that carries a one-value constraint (`census_0163.constraints`) and
  whose store value is a place (an item with P131 or P17). No list of properties is written.
- **Each place row, by kind** (`kind`):
  - `nested`: a place the wiki value names and the store's value lie one inside the other in the store's P131
    chain, either way. No conflict (item 2b). The wiki value names the places its exact or folded name hits are,
    whole, else those of its longest leading run of words that has any ("Hilton Village" of "Hilton Village Newport
    News Virginia"); which way it resolved is counted;
  - `the store's name, then another place`: the wiki value starts with the store value's name and goes on with the
    name of a place outside its chain ("Kennington Surrey England": a historical county). It stays `differ` by the
    rule and is counted apart, for the parked list;
  - `side by side`: the wiki value names a place, and none of its places nests with the store's value (Cambridge
    City and Hagerstown);
  - `unresolved`: the wiki value names no place in the store;
  - `more words`: the census's own, left as it is.
- **The subject in doubt** (item 2c), on every row the census read, place or date: the store item found by the name
  and the wiki subject disagree on another identifying property both hold. For a place row, the date of birth, else
  the date of death. For a date row, the place of birth, else the place of death. Place against place takes 2b's
  nesting as no disagreement. Counted by property, beside the row's kind.

    python validation/census_places_0163.py validation/logs/census_0163_<date>.rows.jsonl --out <json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]

import census_0163 as C  # noqa: E402

__wiring__ = "STANDALONE"

IDENT = {"place": ("P569", "P570"), "date": ("P19", "P20")}       # item 2c: the other identifying property, in order
WIKI = {"P19": "BORN_IN", "P20": "DIED_IN", "P569": "BORN_ON", "P570": "DIED_ON"}


def chain(st, qid: str, depth: int = 12) -> set:
    """The items above one in the store's P131 chain."""
    out, todo = set(), [qid]
    for _ in range(depth):
        nxt = [c for q in todo for s in st.truthy(q, 131) if (c := C.entity(s)) and c not in out]
        out.update(nxt)
        todo = nxt
    return out


def is_place(st, qid: str) -> bool:
    return bool(st.truthy(qid, 131) or st.truthy(qid, 17))


def nested(st, a: str, b: str) -> bool:
    return a == b or b in chain(st, a) or a in chain(st, b)


def places_of(st, wiki: str) -> tuple:
    """(the places a wiki value names, "whole" | "a leading run" | None): its own name, else its longest leading run's."""
    words = wiki.split()
    for k in range(len(words), 0, -1):
        got = [q for q in st.items(" ".join(words[:k])) if is_place(st, q)]
        if got:
            return got, "whole" if k == len(words) else "a leading run"
    return [], None


def kind(st, wiki: str, store_ids: list, outcome: str, how: collections.Counter | None = None) -> str:
    """One wiki place value against the store's place values (the module doc's kinds)."""
    if outcome == "more words":
        return "more words"
    v = C.norm(wiki)
    if any(v.startswith(n + " ") for s in store_ids for n in {C.norm(x) for x in st.names(s)} - {""}):
        return "the store's name, then another place"      # the census's containers check failed: checked first
    places, way = places_of(st, wiki)
    if how is not None and way:
        how[f"resolved {way}"] += 1
    if any(nested(st, p, s) for p in places for s in store_ids):
        return "nested"
    return "side by side" if places else "unresolved"


def worst_kind(kinds: list) -> str:
    order = ("side by side", "the store's name, then another place", "unresolved", "more words", "nested")
    return min(kinds, key=order.index)


def in_doubt(st, qid: str, subject_facts: dict, what: str) -> str:
    """Item 2c: "in doubt", "agrees" or "not both held", on the first identifying property both hold."""
    for pid in IDENT[what]:
        wiki = subject_facts.get(WIKI[pid]) or []
        if what == "place":
            store = C.store_values(st, qid, int(pid[1:]), "time")
            if wiki and store:
                return "agrees" if any(C.compare(w, store) in ("same", "coarser") for w in wiki) else "in doubt"
        else:
            ids = [C.entity(s) for s in st.truthy(qid, int(pid[1:]))]
            ids = [i for i in ids if i]
            if wiki and ids:
                names = [{"id": i, "names": st.names(i)} for i in ids]
                if any(C.settle(st, w, names) == "same" for w in wiki):
                    return "agrees"
                places = [p for w in wiki for p in places_of(st, w)[0]]
                return "agrees" if any(nested(st, p, i) for p in places for i in ids) else "in doubt"
    return "not both held"


def read(rows: list, st, facts: dict, log=None, kept: list | None = None) -> dict:
    """The rows by property: each place row's kind, and the subject in doubt on every row of the four properties.
    `kept`, if given, gets each row read with its kind and its subject's line."""
    single, out, n = {}, collections.defaultdict(collections.Counter), 0
    for r in rows:
        pid = r["pid"]
        if pid not in single:
            single[pid] = bool(C.constraints(st, pid))
        if not single[pid]:
            continue
        ids = [C.entity(s) for s in st.truthy(r["qid"], int(pid[1:]))]
        ids = [i for i in ids if i]
        what = "place" if ids and all(is_place(st, i) for i in ids) else "date" if pid in ("P569", "P570") else None
        if what is None:
            continue
        n += 1
        c = out[pid]
        c[f"rows ({what})"] += 1
        k = worst_kind([kind(st, w, ids, r["outcome"], c) for w in r["wiki"]]) if what == "place" else None
        if k:
            c[k] += 1
        doubt = in_doubt(st, r["qid"], facts.get(r["subject"], {}), what)
        c[f"subject {doubt}"] += 1
        if kept is not None:
            kept.append({**r, "kind": k, "subject": r["subject"], "subject_line": doubt})
        if log and n % 200 == 0:
            log(f"{n} rows, {time.strftime('%H:%M:%S')}")
    return {p: dict(v) for p, v in sorted(out.items(), key=lambda x: -sum(x[1].values()))}


def wiki_facts(triples, decamel) -> dict:
    """{subject name: {relation: [values]}} for the four relations item 2c reads."""
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for s, r, o in triples:
        if r in WIKI.values():
            out[decamel(s)][r].append(decamel(o) if r in ("BORN_IN", "DIED_IN") else o)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("rows")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from cubbyllm.worlds.wikikg import TRIPLETS, decamel, hygiene, load_triples
    from loop_wrongs_0150 import Store
    t0 = time.time()
    rows = [json.loads(x) for x in open(a.rows, encoding="utf-8") if x.strip()]
    facts = wiki_facts(hygiene(load_triples(TRIPLETS))[0], decamel)
    kept = []
    res = {"rows file": a.rows, "rows": len(rows),
           "by property": read(rows, C.Exact(Store()), facts, log=lambda s: print(s, flush=True), kept=kept)}
    pathlib.Path(a.out).with_suffix(".rows.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in kept), encoding="utf-8")
    res["minutes"] = round((time.time() - t0) / 60, 1)
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
