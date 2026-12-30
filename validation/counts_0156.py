"""validation/counts_0156.py -- order 0156's item 1, before anything is built: (a) every relation conflict on the
spent sets, by the seat's wording (a label or only an alias; in the question or not), under today's rule and the
order's narrower one; (b) where 0153's placement cut the three names of 0154's read; (c) the store's people with a
page, by labels holding a frame word or starting with a one-letter initial, with a sample placed as today.

Offline: the real property table and the real store (`cubby_serve.board.store_client`), no seat and no walk. The
seat's plan is each read's own; the subject is the read's seed where it ran with `CB_PLACE_SUBJECT=1`, else 0153's
placement run here on the question (one name placed, or the row is counted as not reached).

    python validation/counts_0156.py $CUBBY_DATASETS/wikidata_0109/entities_all.jsonl --out validation/logs/counts_0156_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

LOGS = ROOT / "validation" / "logs"
# (name, set, read, whether the read placed its subject): the spent sets and their reads with the seat's plans
READS = [("0150", "$CUBBY_DATASETS/benches/loop_wrongs_0150/set.jsonl", "loop_wrongs_0150_served_2026-12-23", False),
         ("0152", "$CUBBY_DATASETS/benches/tier_0152/set.jsonl", "tier_0152_2026-12-24", False),
         ("0153", "$CUBBY_DATASETS/benches/subject_0153/set.jsonl", "subject_0153_2026-12-24", True),
         ("0154", "$CUBBY_DATASETS/benches/relation_0154/acceptance/set.jsonl", "acc0154_base_2026-12-24", True)]
SKIPPED = "dev0154_b0150_new_2026-12-24"                   # 0150's B with both flags: rows the hook never reached
CUT = {"r_short_surname_10": "Bradford How", "r_ordinal_27": "A. J. Cole III", "r_ordinal_37": "A. Lee Bentley, III"}
ASK = {"en": "What was the date of birth of {s}?", "fr": "Quelle était la date de naissance de {s} ?"}
INITIAL = re.compile(r"^\w\.?(?:\s|$)")
TOK = re.compile(r"[\w'\-]+")


def in_question(wording: str, question: str) -> bool:
    from cubbyllm.reasoning.planner import normalize
    return f" {normalize(wording)} " in f" {normalize(question)} "


def conflicts(T, store, labels) -> dict:
    """(a): per spent set, the hook's case on the seat's own plan, and every row either rule makes a conflict."""
    from cubbyllm.reasoning import place_relation as PR, place_subject as PS
    from cubbyllm.reasoning.planner import normalize
    skipped = {json.loads(l)["id"] for l in open(LOGS / f"{SKIPPED}.jsonl", encoding="utf-8")
               if not json.loads(l)["rec"].get("placed_relation")}
    out = {}
    for name, set_path, read, placed in READS:
        qs = {q["id"]: q for q in map(json.loads, open(expand(set_path), encoding="utf-8"))}
        c, rows = collections.Counter(), []
        for line in open(LOGS / f"{read}.jsonl", encoding="utf-8"):
            d = json.loads(line)
            q, rec = qs[d["id"]], d["rec"]
            rels = rec.get("plan") or []
            if name == "0150" and d["id"] in skipped:   # the ids are 0150's B rows (0152's set reuses the form)
                c["not reached (the everyday restatement)"] += 1
                continue
            if not rels:
                c["no plan"] += 1
                continue
            if len(rels) != 1:
                c["several hops"] += 1
                continue
            seed = rec.get("seed") if placed else None
            if not placed:
                got = PS.place(d["text"], [], labels)
                seed = got[0][0] if len(got) == 1 else None
            if not seed:
                c["no subject placed"] += 1
                continue
            g = PR.place(d["text"], seed, store, T)
            if g["case"] != "placed":
                c[f"placement: {g['case']}"] += 1
                continue
            key = normalize(rels[0])
            lab, ali = T["by_label"].get(key, set()), T["by_alias"].get(key, set()) - T["by_label"].get(key, set())
            today = len(lab | ali) == 1 and g["pid"] not in lab | ali
            inq = in_question(rels[0], d["text"])
            narrower = bool(lab) and g["pid"] not in lab if lab else (bool(ali) and inq and g["pid"] not in ali)
            c[f"placed; today {'conflict' if today else 'no conflict'}; 0156 {'conflict' if narrower else 'no conflict'}"] += 1
            if today or narrower or (lab | ali and g["pid"] not in lab | ali):
                rows.append({"id": d["id"], "lang": q.get("lang"), "question": d["text"], "seat": rels[0],
                             "seat_labels": sorted(lab), "seat_aliases_only": sorted(ali), "in_question": inq,
                             "placed": g["pid"], "asked": q.get("pid"), "today": today, "0156": narrower,
                             "said_today": rec.get("answer"), "reason_today": rec.get("reason")})
        out[name] = {"read": read, "cases": dict(sorted(c.items())), "rows": rows}
    return out


def cuts(labels) -> dict:
    """(b): the three names, as 0153's placement reads them: the raw runs, then what it places."""
    from cubbyllm.reasoning import place_subject as PS
    from cubbyllm.reasoning.slots import NameIndex
    qs = {q["id"]: q for q in map(json.loads, open(expand(READS[3][1]), encoding="utf-8"))}
    out = {}
    for i, name in CUT.items():
        text = qs[i]["text"]
        raw = NameIndex([]); raw.raw = True
        out[name] = {"question": text, "runs": [r[0] for r in raw.spans(text)],
                     "placed": [p[0] for p in PS.place(text, [], labels)], "whole_is_a_label": bool(labels(name))}
    return out


def classes(label: str, frame: set) -> list:
    w = [t.lower() for t in TOK.findall(label)]
    out = []
    if w and w[0] in frame:
        out.append("frame word first")
    if len(w) > 1 and w[-1] in frame:
        out.append("frame word last")
    if any(x in frame for x in w[1:-1]):
        out.append("frame word inside")
    if INITIAL.match(label):
        out.append("one-letter initial first")
    return out


def people(src: str, labels, sample: int) -> dict:
    """(c): rank-0 English and French labels of people with a page, by class; a sample of each placed as today."""
    from cubbyllm.reasoning import place_subject as PS
    from cubbyllm.reasoning.planner import normalize
    frame = PS._frame()
    n, by, words, pool = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter), {}
    for line in open(src, encoding="utf-8"):
        if '"Q5"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if "Q5" not in e.get("kinds", []) or not e.get("wiki"):
            continue
        for lang, rank, text in e["names"]:
            if rank != 0 or lang not in ("en", "fr"):
                continue
            n[lang] += 1
            ks = classes(text, frame)
            by[(lang, "any") if ks else (lang, "none")] += 1
            for k in ks:
                by[(lang, k)] += 1
                w = [t.lower() for t in TOK.findall(text)]
                words[(lang, k)].update([w[0]] if k.endswith("first") else [w[-1]] if k.endswith("last")
                                        else [x for x in w[1:-1] if x in frame])
                h = hashlib.sha256(f"{e['id']}|{lang}|{k}".encode()).hexdigest()
                pool.setdefault((lang, k), []).append((h, text))
    placed = {}
    for (lang, k), v in pool.items():
        got = collections.Counter()
        for _, text in sorted(v)[:sample]:
            p = PS.place(ASK[lang].format(s=text), [], labels)
            got["whole" if [normalize(x[0]) for x in p] == [normalize(text)] else "cut or other"] += 1
        placed[f"{lang} {k}"] = dict(got)
    return {"labels": dict(n), "by_class": {f"{a} {b}": v for (a, b), v in sorted(by.items())},
            "top_words": {f"{a} {b}": c.most_common(12) for (a, b), c in sorted(words.items())},
            f"placed_as_today_sample_{sample}": placed}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("entities")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sample", type=int, default=200)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    from cubby_serve.board.store_client import labels_fn, relation_store
    from cubbyllm.reasoning import place_relation as PR
    store, labels = relation_store(), labels_fn()
    PR.STORE = store
    T = PR.load()
    rep = {"a_conflicts": conflicts(T, store, labels), "b_cuts": cuts(labels), "c_people": people(a.entities, labels, a.sample)}
    pathlib.Path(a.out).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, v in rep["a_conflicts"].items():
        print(k, v["cases"], len(v["rows"]), "rows")
    print(json.dumps(rep["b_cuts"], ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in rep["c_people"].items() if k != "top_words"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
