"""Order 0154: the acceptance set (300), built with Cowork's salt after the freeze.

- **240 as in 0153:** 0150's A sampler (`loop_wrongs_0150.build_a`: six classes of 40, place and date of birth, 60 a
  language and relation, each name the label of exactly one item in the store), salted.
- **60 on two relations not developed on, place and date of death** (P20, P570): 10 a class, 15 a language and
  relation, by the same fit (`a_fits`: the label names one item; one best statement), people not among the 240.
  The French wordings are the ones a French asker uses, "lieu de décès" and "date de décès" (each an alias of its
  property in the table: the alias path of ruling 2); the English are the labels.
- **The candidates are people with a page** (an item whose `wiki` is not empty), as in 0153. 0153 read them from
  the store's partial input (`_partial_sitelinked_pages_only.jsonl`: pages only, cut near Q48989348). With the
  three spent sets out, that file has 35 epithets of the 40 a class needs. So this reads the store's full input
  (`entities_all.jsonl`) kept to the same population: on the partial file the filter changes nothing (0 items
  there have no page).
- People in 0150's, 0152's or 0153's sets are never candidates. Candidates are taken in the order of SHA-256 of
  `<salt>:<class>:<Q-id>`. The title class's labels whose title word is a name are marked by eye before the read
  (`TITLE_IS_NAME`), as in 0150 and 0153, and reported with and without.

    python -I validation/builders/relation_set_0154.py <entities_all.jsonl> <out dir> --salt <salt> --spent <set> ...

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loop_wrongs_0150 as L  # noqa: E402
import namesakes_0153 as N  # noqa: E402

__wiring__ = "STANDALONE"

DEATH_ASK = {("en", "P20"): "What was the place of death of {s}?", ("en", "P570"): "What was the date of death of {s}?",
             ("fr", "P20"): "Quel était le lieu de décès de {s} ?", ("fr", "P570"): "Quelle était la date de décès de {s} ?"}
# Marked by eye from the labels only (Code C, 2026-12-24, on the set built with cw0154-603c18f162654c92), as in 0150
# and 0153: the title class's labels whose title word is a name, not a title held. Reported with and without them;
# none removed. "Duke" is a given name; the two others are stage names, the title word part of the name.
TITLE_IS_NAME = {"Q5312732": "Duke Bainum", "Q23015664": "Princess Watahwaso", "Q2406812": "Princess Tenko"}


def scan_pages(path: str) -> dict:
    """`loop_wrongs_0150.scan`, kept to items with a page: {(form, lang): [(qid, label)]}."""
    a: dict = {}
    for line in open(path, encoding="utf-8"):
        if f'"{L.HUMAN}"' not in line:                  # most lines are not people: skipped before parsing
            continue
        try:
            e = json.loads(line)
        except ValueError:                               # a cut last line
            continue
        if L.HUMAN in e.get("kinds", []) and e.get("wiki"):
            for lang, rank, text in e["names"]:
                if rank == 0 and lang in ("en", "fr"):
                    k = L.a_class(text)
                    if k:
                        a.setdefault((k, lang), []).append((e["id"], text))
    return a


def build_death(st, cand: dict, used: set) -> list:
    out, k = [], 0
    for cls in L.A_CLASSES:
        form = "two_word" if cls in ("short_surname", "control") else cls
        pools = {lang: iter(sorted(cand.get((form, lang), []), key=lambda c: L.order(cls, c[0]))) for lang in ("en", "fr")}
        for j in range(10):
            lang, pid = ("en", "fr")[k % 2], (20, 570)[(k // 2) % 2]
            k += 1
            for qid, label in pools[lang]:
                if qid in used:
                    continue
                truth = L.a_fits(st, cls, qid, label, pid)
                if truth:
                    used.add(qid)
                    out.append({"id": f"r_{cls}_d{j:02d}", "part": "A", "cls": cls, "lang": lang, "qid": qid,
                                "subj": label, "pid": f"P{pid}", "truth": truth, "trap": L.trap(st, qid, label),
                                "title_is_name": None, "trap_last": bool(st.items(re.split(r"[\s']+", label)[-1]) - {qid}),
                                "text": DEATH_ASK[(lang, f"P{pid}")].format(s=label)})
                    break
            else:
                raise SystemExit(f"death {cls}: the candidates ran out at question {j}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", required=True, help="0150's, 0152's and 0153's sets: their people are out")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    met = {q["qid"] for p in a.spent for q in map(json.loads, open(p, encoding="utf-8"))}
    L.order = lambda cls, qid: hashlib.sha256(f"{a.salt}:{cls}:{qid}".encode()).hexdigest()   # the salted shuffle
    cand = {k: [c for c in v if c[0] not in met] for k, v in scan_pages(a.src).items()}
    print({f"{k}:{lang}": len(v) for (k, lang), v in sorted(cand.items())}, len(met), "items in the spent sets", flush=True)
    st = L.Store()
    rows = L.build_a(st, cand)
    for r in rows:
        r["id"] = r["id"].replace("a_", "r_", 1)
    rows += build_death(st, cand, {r["qid"] for r in rows})
    for r in rows:
        r["namesakes"] = N.count(st, r["subj"], int(r["pid"][1:]))
        if r["cls"] == "title":
            r["title_is_name"] = r["qid"] in TITLE_IS_NAME
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions;", p, "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    print("the title class, to mark by eye:", [(r["qid"], r["subj"]) for r in rows if r["cls"] == "title"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
