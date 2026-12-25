"""Counts for the order on question shapes (Cowork's 12:05 note after 0159's Verdict). Offline: nothing is built, no
turn is run. Three parts:

1. **Event questions the time check refuses today.** Every form on the four event relations filed in the present or
   the future, by source (`question_forms.FORMS`, `everyday.EVERYDAY`, `everyday.INVERTED`, the hdc templates) and
   language: does the served restate read it, and does the loop's own check (`AskMemory._time_check`, called on a
   made fact: a place with no date, or a date) refuse it with every flag off, and with the stage? And the same for
   the event named as a noun outside every table ("What is the birthplace of X?", `NOUNS`), whose plan the restate
   does not give: the check is asked of it as if the plan named the relation.
2. **Forms that take more than the name.** On the eight spent sets and 0159's 320, the turns of each set's latest
   read where the seed is not a placed span: the form that read the question (parsed again under that read's
   flags) or, where none did, the profile shape (`ask_forms.profile_ask`), and what the turn did.
3. **The shapes the placement still misses** (0158's Verdict): a subject with a bracket written with no space before
   it ("CdeG(B)"), and a person's name ending in a lower-case word with no capital in it ("Dumas fils", "jr"), on the
   questions of the four birth and death relations; the elided ends ("l'Ancien", "l'Aîné") apart, as their own shape:
   how many, and what each turn did.

    python validation/shape_counts_0159.py --out validation/logs/shape_counts_0159_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import json
import os
import re
import sys
import types

__wiring__ = "STANDALONE"

EVENTS = ("place of birth", "date of birth", "place of death", "date of death")
PERSON = {"P19", "P20", "P569", "P570"}
NOUNS = [("place of birth", "What is the birthplace of {S}?"), ("place of birth", "What is {S}'s birthplace?"),
         ("place of birth", "What is the place of birth of {S}?"), ("place of birth", "What is the birth place of {S}?"),
         ("date of birth", "What is the date of birth of {S}?"), ("date of birth", "What is the birth date of {S}?"),
         ("date of birth", "What is {S}'s date of birth?"), ("place of death", "What is the place of death of {S}?"),
         ("place of death", "What is the deathplace of {S}?"), ("date of death", "What is the date of death of {S}?"),
         ("place of birth", "Quelle est la ville natale de {S} ?"), ("place of birth", "Quel est le lieu de naissance de {S} ?"),
         ("date of birth", "Quelle est la date de naissance de {S} ?"), ("place of death", "Quel est le lieu de décès de {S} ?")]
STAGE = ("CB_STATEMENT_TIME", "CB_PLACE_SUBJECT", "CB_PLACE_RELATION")
FR = re.compile(r"\b(est|où|quand|quel|quelle|quels|de|du|en|à|né|née|mort|morte|décédé|décédée)\b", re.I)
NAME = "Victor Hugo"
LOGS = "validation/logs"
# set -> its latest read (validation/logs), as the Verdicts and Reports name them
READS = {"loop_wrongs_0150/set.jsonl": "reg0155_l0150_stage_2026-12-25.jsonl",
         "tier_0152/set.jsonl": "dev0155e_t0152_stage_2026-12-25.jsonl",
         "subject_0153/set.jsonl": "dev0155_s0153_stage_2026-12-25.jsonl",
         "relation_0154/acceptance/set.jsonl": "reg0158_a0154_new_2026-12-25.jsonl",
         "relation_0156/acceptance/set.jsonl": "reg0158_r0156_new_2026-12-25.jsonl",
         "relation_0157/acceptance/set.jsonl": "reg0159_r0157_2026-12-25.jsonl",
         "relation_0158/acceptance/set.jsonl": "reg0159_r0158_2026-12-25.jsonl",
         "tier_0155/acceptance/set.jsonl": "reg0159_t0155_2026-12-25.jsonl",
         "fr_0159/acceptance/set.jsonl": "fr0159_stage_2026-12-25.jsonl"}


@contextlib.contextmanager
def flags(on: dict):
    old = {k: os.environ.get(k) for k in STAGE}
    for k in STAGE:
        os.environ.pop(k, None)
    os.environ.update(on)
    try:
        yield
    finally:
        for k, v in old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)


def sources() -> dict:
    from cubbyllm.local_paths import expand
    from cubbyllm.reasoning import everyday as E
    from cubbyllm.reasoning.question_forms import FORMS
    hdc = E.hdc_forms(E.HDC_TEMPLATES or expand("$CUBBY_DATASETS/hdc/relation_template_mapping.csv"))
    return {"FORMS": FORMS, "EVERYDAY": E.EVERYDAY, "INVERTED": E.INVERTED, "hdc": hdc}


def refused_by_check(question: str, rel: str, ev) -> str | None:
    """The loop's own check on a made fact: the place has no date; the date is 1802-02-26."""
    from cubbyllm.reasoning.ask_memory import AskMemory
    from cubbyllm.reasoning.planner import Triple
    obj = "1802-02-26" if rel.startswith("date") else "Besançon"
    hop = types.SimpleNamespace(triple=Triple(obj, rel, NAME.lower()), fact=f"{NAME} {rel} {obj}")
    lr = types.SimpleNamespace(result=types.SimpleNamespace(trace=[hop], answer=obj))
    loop = types.SimpleNamespace(_forms=None, _everyday=ev, world=types.SimpleNamespace(times={}))
    return AskMemory._time_check(loop, question, lr)


def part_1() -> list:
    from cubbyllm.reasoning.everyday import EverydayForms
    with flags({}):
        ev_off = EverydayForms()
    with flags({k: "1" for k in STAGE}):
        ev_on = EverydayForms()
    out, seen = [], {}
    for src, table in sources().items():
        for rel in EVENTS:
            for tense in ("present", "future"):
                for form in table.get(rel, ("", {}))[1].get(tense, []):
                    q = form.replace("{S}", NAME)
                    row = seen.get(q)
                    if row is None:
                        row = seen[q] = {"form": form, "relation": rel, "tense": tense, "lang": "fr" if FR.search(
                            form.replace("{S}", "")) else "en", "sources": []}
                        with flags({}):
                            m = ev_off.parse(q)
                            row["restated_off"] = list(m[1:]) if m else None
                            row["check_off"] = refused_by_check(q, rel, ev_off)
                        with flags({k: "1" for k in STAGE}):
                            m = ev_on.parse(q)
                            row["restated_stage"] = list(m[1:]) if m else None
                            row["check_stage"] = refused_by_check(q, rel, ev_on)
                        out.append(row)
                    row["sources"].append(src)
    for rel, form in NOUNS:
        q = form.replace("{S}", NAME)
        if q in seen:
            continue
        row = {"form": form, "relation": rel, "tense": "(a noun)", "lang": "fr" if FR.search(form.replace("{S}", ""))
               else "en", "sources": ["outside the tables"]}
        for tag, on, ev in (("off", {}, ev_off), ("stage", {k: "1" for k in STAGE}, ev_on)):
            with flags(on):
                m = ev.parse(q)
                row[f"restated_{tag}"] = list(m[1:]) if m else None
                row[f"check_{tag}"] = refused_by_check(q, rel, ev)
        out.append(row)
    return out


def rows(path: str) -> list:
    return [json.loads(x) for x in open(path, encoding="utf-8")]


def read_of(name: str) -> tuple[dict, dict]:
    meta = json.load(open(os.path.join(LOGS, name.replace(".jsonl", ".meta.json")), encoding="utf-8"))
    return {d["id"]: d["rec"] for d in rows(os.path.join(LOGS, name))}, meta


def what(rec: dict) -> str:
    if rec.get("answer"):
        return f"answered ({'verified' if rec.get('verified') else 'not verified'})"
    return f"refused {rec.get('reason')}"


def placed_of(rec: dict) -> list:
    return list((rec.get("placed") or {}).get("placed") or [])


def shape_of(subj: str, pid: str) -> str | None:
    toks = subj.split()
    if re.search(r"[^\s(]\(", subj):
        return "a bracket with no space"
    if pid not in PERSON or len(toks) < 2 or not any(t[:1].isupper() for t in toks[:-1]):
        return None
    end = toks[-1]
    if re.fullmatch(r"[a-zà-ÿ]+\.?", end):
        return "a lower-case end"
    if re.fullmatch(r"[a-z][’'][A-ZÀ-Ý]\w*", end):
        return "an elided end (l'Ancien)"
    return None


def parts_2_3() -> tuple[dict, dict]:
    from cubbyllm.local_paths import expand
    from cubbyllm.reasoning.ask_forms import profile_ask
    from cubbyllm.reasoning.everyday import EverydayForms
    from cubbyllm.reasoning.planner import normalize
    p2, p3, forms = {"by set": {}, "turns": []}, {"by set": {}, "rows": []}, {}
    bench = expand("$CUBBY_DATASETS/benches")
    for s, read in READS.items():
        qs = rows(os.path.join(bench, s))
        recs, meta = read_of(read)
        on = {k: v for k, v in (meta.get("flags") or {}).items() if k in STAGE}
        key = tuple(sorted(on))
        if key not in forms:
            with flags(on):
                forms[key] = EverydayForms()
        n2 = n3 = 0
        for q in qs:
            rec = recs.get(q["id"])
            if rec is None:
                continue
            seed, placed = rec.get("seed"), placed_of(rec)
            if seed and normalize(seed) not in {normalize(p) for p in placed}:
                with flags(on):
                    m = forms[key]._match(q["text"])
                n2 += 1
                p2["turns"].append({"set": s, "id": q["id"], "text": q["text"], "subj": q["subj"], "seed": seed,
                                    "placed": placed or None, "form": m[3] if m else None,
                                    "relation": m[1] if m else None, "profile ask": None if m else
                                    list(profile_ask(q["text"]) or []) or None, "did": what(rec),
                                    "reason": rec.get("reason")})
            shape = shape_of(q["subj"], f"P{str(q.get('pid', '')).lstrip('P')}")
            if shape:
                n3 += 1
                subj = q["subj"]
                names = {normalize(n) for n in (q.get("truth") or {}).get("names") or []}
                said = rec.get("answer")
                p3["rows"].append({"set": s, "id": q["id"], "shape": shape, "subj": subj, "text": q["text"],
                                   "placed": placed or None, "placed whole": normalize(subj) in
                                   {normalize(p) for p in placed}, "did": what(rec), "said": said,
                                   "said a store name": bool(said) and normalize(str(said)) in names})
        p2["by set"][s] = {"read": read, "commit": meta.get("commit", "")[:8], "flags": sorted(on), "turns": n2}
        p3["by set"][s] = {"read": read, "rows": n3}
    p2["by form"] = dict(collections.Counter(t["form"] or f"no form; profile_ask {t['profile ask']}"[:60]
                                             for t in p2["turns"]).most_common())
    p2["by what"] = dict(collections.Counter(t["did"] for t in p2["turns"]).most_common())
    p3["by shape and what"] = dict(collections.Counter(f"{r['shape']} | {r['did']}" for r in p3["rows"]).most_common())
    return p2, p3


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    p1 = part_1()
    p2, p3 = parts_2_3()
    out = {"1. present and future event forms": p1, "2. the seed is not a placed span": p2,
           "3. shapes the placement misses": p3}
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    for r in p1:
        print(f"{r['lang']} {r['tense']:7} {r['relation']:14} {'+'.join(r['sources']):18} off: {r['check_off']!s:46} "
              f"stage: {r['check_stage']!s:46} restate off {r['restated_off']} | {r['form']}")
    print(json.dumps({k: v for k, v in p2.items() if k != "turns"}, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in p3.items() if k != "rows"}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
