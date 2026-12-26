"""Order 0160's counts (item 1, a to f), before anything is built. Offline: no turn is run, nothing in `cubbyllm`
changes; the tree is 0159's frozen one (no change under `cubbyllm/` or `cubby_serve/` since `059f0363`).

a. the names: the property table's label and aliases, English and French, of the four event relations; which everyday
   nouns (`EVERYDAY_NOUNS`, a list for this count only) it holds and which it lacks;
b. the shapes: every question of the nine spent sets and of 0159's probe that names one of the four as a noun ("the N
   of X", "X's N", "le / la N de X"; and, apart, "N of X" with no article), by the table's names and the everyday
   nouns; with the tense the check gives it today (no flag; and under its read's flags) and what its turn did;
c. the forms: every form on an event relation, in every table (hdc's too), filed under the present or the future: a
   noun's (by the table's names, or by a name the table lacks) or the event's own verb;
d. what must stay refused: the verb forms of (c), the rows of the sets they take and what each turn did;
e. the profile question (`counts_0160_profile.py`): its shapes and its guards that are lists of words; the turns of the reads that took the
   profile route, the entity against the name the placement places, and what the rule "the entity is a placed span,
   or the shape does not take the question" would change;
f. 0159's unseen wordings the seat stopped, and "Où est décédé(e) X ?": one form per gender, what each takes on its own
   rows and what else it takes on the sets (a form must not take a question it reads wrong).

    python validation/counts_0160.py --out validation/logs/counts_0160_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shape_counts_0159 as S  # noqa: E402
from counts_0160_profile import part_e  # noqa: E402

__wiring__ = "STANDALONE"

FOUR = {"P19": "place of birth", "P569": "date of birth", "P20": "place of death", "P570": "date of death"}
PID = {v: k for k, v in FOUR.items()}
EVERYDAY_NOUNS = {   # for this count only: which of these the table holds
    "place of birth": ["birthplace", "birth place", "place of birth", "hometown", "lieu de naissance", "ville natale",
                       "ville de naissance"],
    "date of birth": ["birthday", "birth date", "birthdate", "date of birth", "date de naissance", "anniversaire",
                      "jour de naissance"],
    "place of death": ["deathplace", "death place", "place of death", "lieu de décès", "lieu de mort", "lieu du décès"],
    "date of death": ["death date", "deathdate", "date of death", "date de décès", "date de mort", "date du décès"]}
VERB_FIRST = {"born", "died", "killed", "dead", "né", "née", "natif", "native", "décédé", "décédée", "mort", "morte",
              "disparu", "disparue", "decede"}
READS = dict(S.READS, **{"fr_0159/probe_noun/set.jsonl": "probe0159_noun_2026-12-25.jsonl"})
STAGE = {k: "1" for k in S.STAGE}


def table() -> dict:
    from cubbyllm.sources.wikidata_aliases import PROPERTY_TABLE
    return json.loads(PROPERTY_TABLE.read_text(encoding="utf-8"))["properties"]


def names(prop: dict, lang: str) -> list:
    return [w for w in [(prop.get("label") or {}).get(lang)] + list((prop.get("aliases") or {}).get(lang) or []) if w]


def words_of(T: dict) -> dict:
    """relation -> [(name, in the table)]: the table's names, then the everyday nouns it lacks."""
    out = {}
    for pid, rel in FOUR.items():
        held = [w for lang in ("en", "fr") for w in names(T[pid], lang)]
        low = {w.lower() for w in held}
        out[rel] = [(w, True) for w in held] + [(w, False) for w in EVERYDAY_NOUNS[rel] if w not in low]
    return out


def part_a(T: dict) -> dict:
    from cubbyllm.reasoning.question_forms import FORMS, Forms
    out = {}
    for pid, rel in FOUR.items():
        held = {w.lower() for lang in ("en", "fr") for w in names(T[pid], lang)}
        out[rel] = {"pid": pid, **{lang: {"nouns": [w for w in names(T[pid], lang) if w.split()[0].lower() not in VERB_FIRST],
                                          "verbs": [w for w in names(T[pid], lang) if w.split()[0].lower() in VERB_FIRST]}
                                   for lang in ("en", "fr")},
                    "everyday nouns held": [n for n in EVERYDAY_NOUNS[rel] if n in held],
                    "everyday nouns not held": [n for n in EVERYDAY_NOUNS[rel] if n not in held]}
    f = Forms()
    out["other event relations (aspect 'event')"] = sorted(r for r in FORMS if f.aspect(r) == "event" and r not in PID)
    return out


def shapes_of(question: str, W: dict) -> list:
    """[{rel, name, in_table, shape}] the question names as a noun; where two names overlap, the longer is kept."""
    raw = " ".join((question or "").lower().replace("’", "'").split())    # one string: the spans compare
    hits = []
    for rel, ws in W.items():
        for w, held in ws:
            e = r"\s+".join(map(re.escape, w.lower().split()))
            for shape, rx in (("the N of X", rf"\bthe\s+(?P<w>{e})\s+of\b"), ("X's N", rf"'s\s+(?P<w>{e})\b"),
                              ("le / la N de X", rf"(?:\b(?:le|la|les)\s+|\bl')(?P<w>{e})\s+(?:de\b|du\b|des\b|d')"),
                              ("N of X, no article", rf"(?:^|[^\w'])(?<!the )(?P<w>{e})\s+(?:of\b|de\b|du\b|des\b|d')")):
                m = re.search(rx, raw)
                if m:
                    hits.append({"rel": rel, "name": w, "in_table": held, "shape": shape, "span": (m.start("w"), m.end("w"))})
                    break
    keep = [h for h in hits if not any(o is not h and o["span"][0] <= h["span"][0]
                                       and h["span"][1] <= o["span"][1] and o["span"][1] - o["span"][0] >
                                       h["span"][1] - h["span"][0] for o in hits)]
    return [{k: h[k] for k in ("rel", "name", "in_table", "shape")} for h in keep]


def tense_read(question: str, rel: str, ev) -> tuple:
    """(the tense the time check reads, why it refuses or None), on S's made fact."""
    from cubbyllm.reasoning import question_forms as Q
    got, real = {}, Q.time_check

    def spy(kind, tense, year, when, value, now):
        got["tense"] = tense
        return real(kind, tense, year, when, value, now)
    Q.time_check = spy
    try:
        why = S.refused_by_check(question, rel, ev)
    finally:
        Q.time_check = real
    return got.get("tense", "not read"), why


class Ev:
    """EverydayForms built once per flag set."""
    def __init__(self):
        self.c = {}

    def __call__(self, on: dict):
        from cubbyllm.reasoning.everyday import EverydayForms
        k = tuple(sorted(on))
        if k not in self.c:
            with S.flags(on):
                self.c[k] = EverydayForms()
        return self.c[k]


def sets():
    """[(set, read, flags, questions, records by id, meta)] of the nine sets and the probe."""
    from cubbyllm.local_paths import expand
    bench = expand("$CUBBY_DATASETS/benches")
    for s, read in READS.items():
        recs, meta = S.read_of(read)
        on = {k: v for k, v in (meta.get("flags") or {}).items() if k in S.STAGE}
        yield s, read, on, S.rows(os.path.join(bench, s)), recs, meta


def part_b(W: dict, ev: Ev, data: list) -> dict:
    out, c = [], collections.Counter()
    for s, read, on, qs, recs, _ in data:
        for q in qs:
            for h in shapes_of(q["text"], W):
                rec = recs.get(q["id"]) or {}
                with S.flags({}):
                    t_off = tense_read(q["text"], h["rel"], ev({}))
                with S.flags(on):
                    t_on = tense_read(q["text"], h["rel"], ev(on))
                asks = f"P{str(q.get('pid', '')).lstrip('P')}" == PID[h["rel"]]
                row = {"set": s, "id": q["id"], "text": q["text"], "pid": q.get("pid"), **h, "asks it": asks,
                       "tense off": t_off[0], "check off": t_off[1], "tense, read's flags": t_on[0],
                       "check, read's flags": t_on[1], "read's flags": sorted(on), "did": S.what(rec),
                       "time_read": rec.get("time_read")}
                out.append(row)
                c[f"{h['shape']} | {'table' if h['in_table'] else 'not in the table'} | asks it {asks} | off: "
                  f"{t_off[0]}, {'refused' if t_off[1] else 'passes'} | {row['did']}"] += 1
    return {"by shape": dict(sorted(c.items())), "rows": out}


def classify(form: str, rel: str, W: dict) -> str:
    hits = [h for h in shapes_of(form.replace("{S}", "Victor Hugo"), W) if h["rel"] == rel]
    if any(h["in_table"] and h["shape"] != "N of X, no article" for h in hits):
        return "a noun, by the table's names"
    return "a noun, by a name the table lacks" if hits else "the event's own verb"


def part_cd(W: dict, data: list) -> tuple:
    from cubbyllm.reasoning.question_forms import _pattern
    out, seen = [], {}
    for src, tab in S.sources().items():
        for rel in sorted(set(tab) & set(PID)):
            aspect, by = tab[rel]
            for tense, forms in by.items():
                for form in forms:
                    row = seen.get(form)
                    if row is None:
                        row = seen[form] = {"form": form, "relation": rel, "tense": tense, "sources": [],
                                            "reads as": classify(form, rel, W)}
                        out.append(row)
                    row["sources"].append(src)
    pf = [r for r in out if r["tense"] in ("present", "future")]
    kill = [dict(r, rows={}) for r in pf if r["reads as"] == "the event's own verb"]
    for k in kill:
        rx = _pattern(k["form"])
        for s, read, on, qs, recs, _ in data:
            for q in qs:
                if rx.match(q["text"]):
                    k["rows"].setdefault(s, []).append({"id": q["id"], "text": q["text"], "did": S.what(recs.get(q["id"]) or {})})
    tally = collections.Counter((r["tense"], r["reads as"], "+".join(r["sources"])) for r in out)
    return ({"present and future": pf, "all forms by tense, reading and source": {" | ".join(k): v for k, v in
                                                                                  sorted(tally.items())}}, kill)


def part_f(data: list, ev: Ev) -> dict:
    from cubbyllm.local_paths import expand
    from cubbyllm.reasoning.planner import normalize
    from cubbyllm.reasoning.question_forms import _pattern
    wordings = [w for w in json.load(open(expand("$CUBBY_DATASETS/benches/fr_0159/unseen_wordings.json"), encoding="utf-8"))
                if w["m"] != "What is the birthplace of {S}?"]
    old = ev({})
    out = []
    for w in wordings:
        forms = sorted({w["m"], w["f"]})
        rxs = {f: _pattern(f) for f in forms}
        own, other, placed = collections.Counter(), [], 0
        for s, read, on, qs, recs, _ in data:
            for q in qs:
                took = [f for f, rx in rxs.items() if (m := rx.match(q["text"])) and m.group("S")]
                mine = q.get("wording") in forms
                if mine:
                    rec = recs.get(q["id"]) or {}
                    placed += normalize(q["subj"]) in {normalize(p) for p in S.placed_of(rec)}
                    m = next((m for rx in rxs.values() if (m := rx.match(q["text"]))), None)   # its gender's form
                    own["taken, its subject whole" if m and m.group("S") == q["subj"] else
                        f"taken as {m.group('S')!r}" if m else "not taken"] += 1
                elif took:
                    with S.flags({}):
                        had = old._match(q["text"])
                    other.append({"set": s, "id": q["id"], "text": q["text"], "pid": q.get("pid"), "form": took[0],
                                  "reads it right": f"P{str(q.get('pid', '')).lstrip('P')}" == PID[w["relation"]],
                                  "a form takes it today": list(had[1:]) if had else None})
        out.append({"relation": w["relation"], "lang": w["lang"], "forms": forms, "its own rows": dict(own),
                    "its rows whose subject the placement placed (the stage read)": placed, "takes elsewhere": other})
    return {"wordings": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    T = table()
    W = words_of(T)
    ev, data = Ev(), list(sets())
    a_ = part_a(T)
    b = part_b(W, ev, data)
    c, d = part_cd(W, data)
    e = part_e(data)
    f = part_f(data, ev)
    out = {"a. the names": a_, "b. the shapes": b, "c. the forms": c, "d. what must stay refused": d,
           "e. the profile question": e, "f. the wordings the seat stops": f,
           "reads": {s: {"read": r, "commit": m.get("commit", "")[:8], "flags": sorted(on)} for s, r, on, _, _, m in data}}
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print("c", [(r["tense"], r["form"], r["reads as"], r["sources"]) for r in c["present and future"]])
    print("d", {k["form"]: {s: len(v) for s, v in k["rows"].items()} for k in d})
    print("e", {k: v for k, v in e.items() if k not in ("turns", "shapes", "guards that are lists of words")})
    for w in f["wordings"]:
        print("f", w["forms"], w["its own rows"], "placed", w["its rows whose subject the placement placed (the stage read)"],
              "elsewhere", len(w["takes elsewhere"]), sum(not x["reads it right"] for x in w["takes elsewhere"]), "wrong")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
