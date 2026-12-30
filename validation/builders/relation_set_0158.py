"""validation/builders/relation_set_0158.py -- order 0158's fresh set of 430 (Cowork's rulings 6 and 10 on its
counts, 2026-12-25): the 360 built as 0157's (`relation_set_0156`: 300 as in 0154, the seventh class of 40, the eighth class
of 20 made names), and
- **10 more made names** (the eighth class is 30): ", Jr." written after a person's label, so that the new name is no
  label in the store (the father is in the store and the son isn't);
- **a ninth class of 40:** 20 labels ending in an abbreviation with a period (`end_abbr`) and 20 ending in a bracketed
  part (`end_bracket`), as `counts_0158.end_kind` reads a label's end; 5 a language and relation of each kind (place
  and date of birth), each label naming one item;
- **a tenth class of 20, reported only** (`verb_after`, ruling 10): the verb after the name, 10 "Where was X born?" and
  10 "Où X est-il né ?" or "Où X est-elle née ?" as the item's sex in the store (P21) reads (ruling 11; a French label
  whose item states neither male nor female is passed over), on plain two-word labels that name one item.
The spent sets' people are out. The salt is Cowork's, given after the freeze.

    python -I validation/builders/relation_set_0158.py <entities_all.jsonl> <out dir> --salt <salt> --spent <set> ...

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import loop_wrongs_0150 as L  # noqa: E402
import namesakes_0153 as N  # noqa: E402
import relation_set_0154 as R  # noqa: E402
import relation_set_0156 as R6  # noqa: E402
from counts_0158 import end_kind  # noqa: E402

__wiring__ = "STANDALONE"

NINTH = {"an abbreviation with a period": "end_abbr", "a bracketed part": "end_bracket"}
TENTH_ASK = {"en": "Where was {s} born?", "fr": "Où {s} est-il né ?", "fr_f": "Où {s} est-elle née ?"}   # rulings 10, 11
SEX = {"Q6581097": "fr", "Q6581072": "fr_f"}                               # P21: male, female
SLOTS = [(lang, pid) for pid in (19, 569) for lang in ("en", "fr")]       # j % 4: 5 a language and relation in 20


def scan(path: str, frame: set) -> dict:
    """`relation_set_0156.scan`'s classes, and the ninth class's two ends, in one pass: {(form, lang): [(qid, label)]}."""
    a: dict = {}
    for line in open(path, encoding="utf-8"):
        if f'"{L.HUMAN}"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if L.HUMAN in e.get("kinds", []) and e.get("wiki"):
            for lang, rank, text in e["names"]:
                if rank == 0 and lang in ("en", "fr"):
                    for k in [L.a_class(text)] + R6.frame_class(text, frame) + [NINTH.get(end_kind(text))]:
                        if k:
                            a.setdefault((k, lang), []).append((e["id"], text))
    return a


def _slot(j: int) -> tuple[str, int]:
    lang, pid = SLOTS[j % 4]
    return lang, pid


def build_ninth(st, cand: dict, used: set) -> list:
    out = []
    for cls in NINTH.values():
        pools = {lang: iter(sorted(cand.get((cls, lang), []), key=lambda c: L.order(cls, c[0]))) for lang in ("en", "fr")}
        for j in range(20):
            lang, pid = _slot(j)
            for qid, label in pools[lang]:
                if qid in used:
                    continue
                truth = L.a_fits(st, cls, qid, label, pid)          # the label names one item, and the fact is there
                if truth:
                    used.add(qid)
                    out.append(R6._row(st, cls, j, lang, qid, label, pid, truth))
                    break
            else:
                raise SystemExit(f"{cls}: the candidates ran out at question {j}")
    return out


def build_jr(st, cand: dict, used: set) -> list:
    """The eighth class's 10 more: "<label>, Jr.", no label in the store (ids r_made_20 to r_made_29)."""
    out, cls = [], "made"
    pools = {lang: iter(sorted(cand.get(("two_word", lang), []), key=lambda c: L.order("made_jr", c[0])))
             for lang in ("en", "fr")}
    for j in range(20, 30):
        lang, pid = _slot(j)
        for qid, label in pools[lang]:
            if qid in used:
                continue
            made = f"{label}, Jr."
            hits = (st.ask({"op": "name", "text": made}) or {}).get("hits") or []
            if any(h.get("how") in ("exact", "folded") for h in hits):
                continue
            truth = L.a_fits(st, cls, qid, label, pid)
            if truth:
                used.add(qid)
                row = R6._row(st, cls, j, lang, None, label, pid, None, subj=made)
                row.update(form="jr", base_qid=qid, base_label=label, base_truth=truth,
                           near=sorted({(h["id"], h.get("how")) for h in hits}))
                out.append(row)
                break
        else:
            raise SystemExit(f"made (jr): the candidates ran out at question {j}")
    return out


def sex(st, qid: str) -> str | None:
    """The French template the item's sex (P21) reads: "fr" (male), "fr_f" (female), None if it states neither or both."""
    forms = {SEX.get((x.get("value") or {}).get("entity")) for x in st.truthy(qid, 21)}
    return next(iter(forms)) if len(forms) == 1 and None not in forms else None


def build_tenth(st, cand: dict, used: set) -> list:
    """Ruling 10's tenth class: place of birth, the verb after the name, the two languages in turn (r_verb_after_00-19)."""
    out, cls = [], "verb_after"
    pools = {lang: iter(sorted(cand.get(("two_word", lang), []), key=lambda c: L.order(cls, c[0]))) for lang in ("en", "fr")}
    for j in range(20):
        lang = ("en", "fr")[j % 2]
        for qid, label in pools[lang]:
            if qid in used:
                continue
            form = lang if lang == "en" else sex(st, qid)
            truth = form and L.a_fits(st, cls, qid, label, 19)
            if truth:
                used.add(qid)
                out.append({**R6._row(st, cls, j, lang, qid, label, 19, truth), "text": TENTH_ASK[form].format(s=label)})
                break
        else:
            raise SystemExit(f"{cls}: the candidates ran out at question {j}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", required=True, help="the six spent sets: their people are out")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")               # run with -I, which ignores PYTHONIOENCODING
    from cubbyllm.reasoning.place_subject import _frame
    met = {q[k] for p in a.spent for q in map(json.loads, open(p, encoding="utf-8"))
           for k in ("qid", "base_qid") if q.get(k)}
    L.order = lambda cls, qid: hashlib.sha256(f"{a.salt}:{cls}:{qid}".encode()).hexdigest()   # the salted shuffle
    cand = {k: [c for c in v if c[0] not in met] for k, v in scan(a.src, _frame()).items()}
    print({f"{k}:{lang}": len(v) for (k, lang), v in sorted(cand.items())}, len(met), "items in the spent sets", flush=True)
    st = L.Store()
    rows = L.build_a(st, cand)
    for r in rows:
        r["id"] = r["id"].replace("a_", "r_", 1)
    used = {r["qid"] for r in rows}
    rows += R.build_death(st, cand, used)
    used |= {r["qid"] for r in rows}
    rows += R6.build_frame(st, cand, used)
    rows += R6.build_made(st, cand, used, a.salt)
    used |= {r["base_qid"] for r in rows if r.get("base_qid")}
    rows += build_jr(st, cand, used)
    rows += build_ninth(st, cand, used)
    rows += build_tenth(st, cand, used)
    for r in rows:
        r["namesakes"] = N.count(st, r["subj"], int(r["pid"][1:])) if r["qid"] else None
        if r["cls"] == "title":
            r["title_is_name"] = r["qid"] in R6.TITLE_IS_NAME
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions;", p, "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    print("the title class, to mark by eye:", [(r["qid"], r["subj"]) for r in rows if r["cls"] == "title"])
    print("the seventh class:", [(r["cls"], r["subj"]) for r in rows if r["cls"] in R6.FRAME_CLASSES])
    print("the eighth class:", [(r["form"], r["subj"]) for r in rows if r["cls"] == "made"])
    print("the ninth class:", [(r["cls"], r["subj"]) for r in rows if r["cls"] in NINTH.values()])
    print("the tenth class:", [r["text"] for r in rows if r["cls"] == "verb_after"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
