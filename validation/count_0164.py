"""validation/count_0164.py -- order 0164's item 0: of the wiki world's triples whose relation the boot store maps to a
time value, how many parse as a date and how many do not, by relation, over every subject. Reported before anything
is built; no set is read.

- **The wiki world** as the boot store mounts it: `wikikg.load_triples` through `hygiene`.
- **Its relations to a property:** as 0163's census reads them (`census_0163.relations`: the noun the world loads the
  relation as, placed by `place_relation.one`). A time relation is one whose property's datatype is `time`; a place
  relation one placed on P19 or P20. The value is the triple's object for the form "os" ("o is the noun of s") and its
  subject for the form "so", as the walk reads the fact.
- **The readers** (the walk's own; each is counted, none is chosen here):
  - `walk`: the pipeline's answer-type check (`plan_verify.value_kinds` holds "date": an ISO date with a 4-digit
    year, or a bare 3-4 digit year);
  - `class`: the ask's class check (`ask_class._DATE`, when the question names a date class);
  - `check`: 0163's reader (`worlds_agree_rules.as_date`: an ISO date with a 1-4 digit year, or one as said, "16 April
    1635", "86 BC").
  A value one reader takes and another does not is listed by its shape.
- **What a non-date is:** a value every reader refuses. Split by its shape, rule-based and reported only: `date-like`
  when it holds a 3-4 digit run ("c. 1836", "Date19940525"), else `no date in it` ("EdnaTexas"). The first run also
  took a month's name: it matched inside place names ("MarrickvilleNewSouthWales", "StadeSaintGermain"), and was
  dropped after those six values were seen.
- **The store:** for each non-date, whether the Wikidata store holds the subject's property under the name
  (`census_0163.Exact`, one item, several, or none): the subjects with no other world to catch them.
- **Calendar:** a parsed date whose month or day the calendar does not have, counted.

    python validation/count_0164.py --out validation/logs/count_0164_<date>.json [--seed 164]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import calendar
import collections
import json
import pathlib
import random
import re
import sys
import time

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]

__wiring__ = "STANDALONE"

PLACE_PIDS = ("P19", "P20")
YEARISH = re.compile(r"\d{3,4}")


def readers() -> dict:
    from cubbyllm.reasoning.ask_class import _DATE
    from cubbyllm.reasoning.plan_verify import value_kinds
    from cubbyllm.reasoning.worlds_agree_rules import as_date
    return {"walk": lambda v: "date" in value_kinds(v), "class": lambda v: bool(_DATE.match(v.strip())),
            "check": lambda v: as_date(v) is not None}


def shape(v: str) -> str:
    """The value's shape: digits as 9, a letter run as a, cut at 24 characters."""
    return re.sub(r"[A-Za-zÀ-ÿ]+", "a", re.sub(r"\d", "9", v))[:24]


def kind(v: str) -> str:
    return "date-like" if YEARISH.search(v) else "no date in it"


def impossible(v: str) -> bool:
    """A parsed date whose month or day the calendar does not have (years before 1 are not checked)."""
    from cubbyllm.reasoning.worlds_agree_rules import as_date
    d = as_date(v)
    if not d:
        return False
    y, m, day = d
    if m is not None and not 1 <= m <= 12:
        return True
    return bool(m and day and y >= 1 and not 1 <= day <= calendar.monthrange(y, m)[1])


def values(triples, rel: dict, pids) -> dict:
    """{relation: [(subject, value)]} for the relations placed on `pids`, read as the walk reads the fact."""
    from cubbyllm.worlds.wikikg_relations import relation_entry
    out = collections.defaultdict(list)
    for s, r, o in triples:
        if rel.get(r) in pids:
            out[r].append((o, s) if relation_entry(r)[2] == "so" else (s, o))
    return out


def held(st, decamel, subject: str, pid: str) -> str:
    items = [q for q in sorted(st.items(decamel(subject))) if st.truthy(q, int(pid[1:]))]
    return "none" if not items else "one" if len(items) == 1 else "several"


def count(by: dict, rel: dict, read: dict, st=None, decamel=None) -> tuple[dict, list]:
    res, bad = {}, []
    for r in sorted(by, key=lambda r: -len(by[r])):
        c, disputed = collections.Counter(), collections.Counter()
        for s, v in by[r]:
            got = {k: f(v) for k, f in read.items()}
            c["triples"] += 1
            for k, ok in got.items():
                c[f"{k}: date"] += ok
            if not any(got.values()):
                k = kind(v)
                c[f"non-date, {k}"] += 1
                where = held(st, decamel, s, rel[r]) if st is not None else None
                if where:
                    c[f"non-date, the store holds the subject: {where}"] += 1
                bad.append({"relation": r, "pid": rel[r], "subject": decamel(s) if decamel else s, "value": v,
                            "kind": k, "store": where})
            elif not all(got.values()):
                disputed[(shape(v), tuple(k for k, ok in got.items() if ok))] += 1
            c["impossible day"] += impossible(v)
        res[r] = {"pid": rel[r], **dict(c),
                  "taken by some readers only": [{"shape": sh, "taken by": list(ks), "triples": n}
                                                 for (sh, ks), n in disputed.most_common()]}
    return res, bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=164)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from census_0163 import Exact, relations
    from loop_wrongs_0150 import Store
    from cubbyllm.reasoning.place_relation import load
    from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE
    from cubbyllm.worlds.wikikg import TRIPLETS, decamel, hygiene, load_triples
    t0 = time.time()
    raw = load_triples(TRIPLETS)
    triples, mended = hygiene(raw)
    props = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8"))["properties"]
    rel = relations(triples, load())
    time_pids = {p for p in set(rel.values()) if props[p]["datatype"] == "time"}
    read = readers()
    st = Exact(Store())
    dates, bad = count(values(triples, rel, time_pids), rel, read, st, decamel)
    places = values(triples, rel, PLACE_PIDS)
    pick = random.Random(a.seed).sample(bad, min(20, len(bad)))
    res = {"triples": len(raw), "after hygiene": len(triples), "hygiene": mended,
           "time properties": {p: props[p]["label"].get("en") for p in sorted(time_pids)},
           "time relations": {r: rel[r] for r in sorted(rel) if rel[r] in time_pids},
           "seed": a.seed, "minutes": round((time.time() - t0) / 60, 1),
           "totals": dict(sum((collections.Counter({k: v for k, v in x.items() if isinstance(v, int)})
                               for x in dates.values()), collections.Counter())),
           "by relation": dates, "20 non-dates": pick, "every non-date": bad,
           "place relations, values that parse as a date": {
               r: {"pid": rel[r], "triples": len(rows), **{f"{k}: parses as a date": sum(f(v) for _, v in rows)
                                                          for k, f in read.items()}}
               for r, rows in sorted(places.items(), key=lambda x: -len(x[1]))},
           "place relations, every value some reader takes as a date": [
               {"relation": r, "subject": decamel(s), "value": v, "taken by": [k for k, f in read.items() if f(v)]}
               for r, rows in places.items() for s, v in rows if any(f(v) for f in read.values())]}
    pathlib.Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("triples", "after hygiene", "time relations", "totals", "minutes")},
                     ensure_ascii=False, indent=1))
    for r, x in dates.items():
        print(r, x["pid"], {k: v for k, v in x.items() if isinstance(v, int)})
    for r, x in res["place relations, values that parse as a date"].items():
        print("place", r, x)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
