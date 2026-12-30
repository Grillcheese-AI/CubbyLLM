"""validation/builders/precision_set_0169.py -- order 0169's sets: subjects whose store date of birth or death is held at
century, decade or year precision, and some at day precision, asked in 0162's wordings in both languages.

**The pool** (``pool``): one pass over order 0109's `wdstore sitelinked ... all` dump (every hot entity of the store, its
names, kinds and truthy dated statements with each value's precision and calendar; the store's own literals, in the RDF
dump's numbering). An entity is in the pool when it is a human (``Q5`` among its kinds), has an English or a French
Wikipedia page, and holds exactly one truthy value of the property (P569 or P570). Its class is that value's
precision: millennium (6), century (7), decade (8), year (9), month (10), day (11). A property with several truthy
values is left out and counted (a pick between them is not this order's). Written: the pool's rows (local, beside
the sets) and the counts by property, class and calendar.

**The draw** (``draw``): in each class and language, the pool's rows in the salted order (`tier_set_0155.order`), the
first that fit taken:
- **the store's truth:** the item's truthy statements of the property in the store, with their literals and
  precisions, exactly one, the pool's (the row's ``truth``, frozen; the scorer reads it at the store's precision);
- **the name:** the item's label in the row's language, which the store's name lookup (exact or folded) gives to that
  item alone among those holding the property (a shared name is its own order: left out, counted);
- **Cowork's rule (07:10, before the freeze and before any draw):** the store's date and the live item's agree on the
  property at the store's precision, read from the live item alone (Wikidata's JSON, its truthy values); no reply is
  read. **Amended (Cowork, 08:40; a rule written after the counts' rows were seen):** the live item's best value is
  *at* the store's precision, not finer (a live item that gained a finer date than the dump is the store's
  staleness, Nick's to rank). Every subject this drops is counted and listed (``dropped``);
- **a wording** of the property in the row's language that the item's sex lets it take, in the salted order;
- an unspent subject (``--spent``: every set given, by item and property, and by name), each subject once.

    python validation/builders/precision_set_0169.py pool <sitelinked.jsonl> <out dir>
    python validation/builders/precision_set_0169.py draw <pool dir> <out dir> --salt S --per N [--spent <set.jsonl> ...]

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
import time

__wiring__ = "STANDALONE"

PIDS = {569: "P569", 570: "P570"}
CLASS = {6: "millennium", 7: "century", 8: "decade", 9: "year", 10: "month", 11: "day"}
CALENDAR = {"wd:Q1985727": "gregorian", "wd:Q1985786": "julian"}
HUMAN = "Q5"
CLASSES = ("century", "decade", "year", "month", "day", "millennium")   # item 1's five; the millennium a reported
                                                                       # line (Cowork, 07:52, a)


def label(names: list, lang: str) -> str | None:
    """The entity's label in `lang` (rank 0), else its `mul` label."""
    own = [t for lg, r, t in names if lg == lang and r == 0]
    mul = [t for lg, r, t in names if lg == "mul" and r == 0]
    return (own or mul or [None])[0]


def rows_of(e: dict, c: collections.Counter) -> list:
    if HUMAN not in (e.get("kinds") or []) or not set(e.get("wiki") or []) & {"en", "fr"}:
        return []
    out, by = [], collections.defaultdict(list)
    for t in e.get("times") or []:
        if t[0] in PIDS:
            by[t[0]].append(t)
    for p, vals in sorted(by.items()):
        if len(vals) > 1:
            c[f"{PIDS[p]} several values, left out"] += 1
            continue
        _p, literal, prec, cal = vals[0]
        cls = CLASS.get(min(int(prec), 11), "coarser than a millennium")
        c[f"{PIDS[p]} {cls} {CALENDAR.get(cal, cal)}"] += 1
        out.append({"qid": e["id"], "pid": PIDS[p], "time": literal, "precision": int(prec), "class": cls,
                    "calendar": CALENDAR.get(cal, cal), "en": label(e.get("names") or [], "en"),
                    "fr": label(e.get("names") or [], "fr"), "wiki": sorted(e.get("wiki") or [])})
    return out


def pool(src: str, out_dir: str) -> dict:
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    c, n, t0 = collections.Counter(), 0, time.time()
    with open(out / "pool.local.jsonl", "w", encoding="utf-8") as w:
        for raw in open(src, encoding="utf-8"):
            n += 1
            for r in rows_of(json.loads(raw), c):
                if r["class"] != "day" or int(r["qid"][1:]) % 50 == 0:       # the days: one in fifty kept, enough
                    w.write(json.dumps(r, ensure_ascii=False) + "\n")
            if n % 2_000_000 == 0:
                print(f"{n:,} entities, {time.strftime('%H:%M:%S')}", flush=True)
    res = {"entities read": n, "minutes": round((time.time() - t0) / 60, 1), "counts": dict(sorted(c.items())),
           "days kept": "one in fifty (Q-id divisible by 50)"}
    (out / "pool_counts.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return res


WORDINGS = {   # property, language -> [(class, {form: template})]: 0162's date wordings (as 0163 drew them) and 0165's French
    ("P569", "en"): [("birthday_what", {"*": "What is {S}'s birthday?"}), ("dob_poss", {"*": "What is {S}'s date of birth?"})],
    ("P570", "en"): [("dod_poss", {"*": "What is {S}'s date of death?"})],
    ("P569", "fr"): [("f_annee", {"m": "En quelle année est né {S} ?", "f": "En quelle année est née {S} ?"}),
                     ("fr_dob_etait", {"*": "Quelle était la date de naissance de {S} ?"})],
    ("P570", "fr"): [("fr_dod_est", {"*": "Quelle est la date de décès de {S} ?"}),
                     ("fr_dod_etait", {"*": "Quelle était la date de décès de {S} ?"})],
}


def statements(st, qid: str, pid: str) -> list:
    """The store's truthy statements of the property, ``{"time", "precision"}``, the RDF dump's literals."""
    nodes = (st.entity(qid) or {}).get("nodes") or {}
    out = []
    for x in st.truthy(qid, int(pid[1:])):
        v = x.get("value") or {}
        if "typed" in v and v["typed"][1:] == ["xsd:dateTime"]:
            node = nodes.get(x.get("value_node") or "") or {}
            out.append({"time": v["typed"][0], "precision": int(node.get("wikibase:timePrecision") or 11)})
    return out


def live_agrees(claims: dict, pid: str, held: dict) -> tuple:
    """(agrees, the live item's truthy values): a live value at the store's precision (not finer: Cowork, 08:40) that
    meets the store's value there (the live JSON's BC numbering, the store's the RDF dump's)."""
    from cubbyllm.reasoning.worlds_agree_precision import meets
    from cubbyllm.sources import date_precision as D
    st = [x for x in claims.get(pid) or [] if x.get("rank") != "deprecated"]
    best = [x for x in st if x.get("rank") == "preferred"] or st
    vals = [((x.get("mainsnak") or {}).get("datavalue") or {}).get("value") or {} for x in best]
    vals = [(v.get("time"), int(v.get("precision") or 11)) for v in vals if v.get("time")]
    m = D.LITERAL.match(held["time"])
    s = (D.signed(m, rdf=True, prec=held["precision"]), min(held["precision"], 11), int(m[3]) or None, int(m[4]) or None)
    for t, p in vals:
        lm = D.LITERAL.match(t)
        if lm and min(p, 11) == s[1] and meets((D.signed(lm), min(p, 11), int(lm[3]) or None, int(lm[4]) or None), s):
            return True, vals
    return False, vals


def draw(st, ex, live, rows: list, salt: str, per, spent: set, used: set, classes=CLASSES) -> tuple:
    """`per` rows of each class and language (an int, or {class: n}); -> (rows, dropped). `live(qid)`: the live
    item's claims."""
    import fr_birth_set_0159 as F
    from tier_set_0155 import order
    out, dropped = [], collections.defaultdict(list)
    keys = [(c, lg) for c in classes for lg in ("en", "fr")]
    for cls, lang in keys:
        n, want = 0, per.get(cls) if isinstance(per, dict) else per
        for r in sorted((r for r in rows if r["class"] == cls and r.get(lang) and lang in r["wiki"]),
                        key=lambda r: order(salt, f"{cls}:{lang}", f"{r['qid']}|{r['pid']}")):
            if n == want:
                break
            name = r[lang]
            if name in used or (r["qid"], r["pid"]) in spent or r["qid"] in used:
                continue
            got = statements(st, r["qid"], r["pid"])
            if len(got) != 1 or got[0] != {"time": r["time"], "precision": r["precision"]}:
                dropped["the store's statements are not the pool's one"].append((r["qid"], r["pid"]))
                continue
            if {q for q in ex.items(name) if st.truthy(q, int(r["pid"][1:]))} != {r["qid"]}:
                dropped["the name places no single item"].append((r["qid"], r["pid"], name))
                continue
            ok, vals = live_agrees(live(r["qid"]), r["pid"], got[0])
            if not ok:
                dropped["the live item and the store disagree (Cowork, 07:10)"].append(
                    {"qid": r["qid"], "pid": r["pid"], "store": got[0], "live": vals})
                continue
            form = F.FORM.get(F.sex(st, r["qid"]))
            w = next(((c, a) for c, a in sorted(WORDINGS[(r["pid"], lang)], key=lambda w: order(salt, name, w[0]))
                      if "*" in a or form in a), None)
            if w is None:
                dropped["no wording the item's sex lets it take"].append((r["qid"], r["pid"]))
                continue
            text = w[1].get("*") or w[1][form]
            used.update({name, r["qid"]})
            out.append({"id": f"{cls}_{lang}_{n:03d}", "class": cls, "lang": lang, "block": "first", "qid": r["qid"],
                        "subj": name, "pid": r["pid"], "calendar": r["calendar"], "wording_class": w[0],
                        "text": text.replace("{S}", name), "truth": {"statements": got}, "live": vals})
            n += 1
        print(f"{cls} {lang}: {n} of {want}", flush=True)
    return out, {k: v for k, v in dropped.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pool")
    p.add_argument("src")
    p.add_argument("out")
    d = sub.add_parser("draw")
    d.add_argument("pool")
    d.add_argument("out")
    d.add_argument("--salt", required=True)
    d.add_argument("--per", type=int, required=True)
    d.add_argument("--spent", nargs="*", default=[])
    d.add_argument("--classes", nargs="*", default=list(CLASSES))
    d.add_argument("--size", nargs="*", default=[], help="class=n: that class's rows a language, else --per")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "pool":
        print(json.dumps(pool(a.src, a.out), indent=1, ensure_ascii=False))
        return 0
    sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
    from census_0163 import Exact
    from loop_wrongs_0150 import Store
    from cubby_serve.sources.http import wikidata
    from cubbyllm.sources.wikidata import WikidataSource
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    src = WikidataSource(cache_dir=str(out / "_live_cache"), sleep_s=0.2, offline=False, fetch=wikidata())
    spent, used = set(), set()
    for p in a.spent:
        for q in (json.loads(x) for x in open(p, encoding="utf-8") if x.strip()):
            spent.add((q.get("qid"), q.get("pid")))
            used.add(q.get("subj"))
    rows = [json.loads(x) for x in open(pathlib.Path(a.pool) / "pool.local.jsonl", encoding="utf-8")]
    st = Store()
    per = {c: a.per for c in a.classes} | {k: int(v) for k, v in (x.split("=") for x in a.size)}
    got, dropped = draw(st, Exact(st), src._claims, rows, a.salt, per, spent, used, a.classes)
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in got)
    (out / "set.jsonl").write_bytes(body.encode("utf-8"))      # the bytes hashed below (no "\r\n" on Windows)
    meta = {"order": "0169", "salt": a.salt, "per": per, "classes": a.classes, "rows": len(got), "spent sets": len(a.spent),
            "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            "by class and language": dict(collections.Counter(f"{r['class']} {r['lang']}" for r in got)),
            "dropped": {k: len(v) for k, v in dropped.items()}, "dropped, listed": dropped}
    (out / "set.meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("rows", "sha256", "by class and language", "dropped")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
