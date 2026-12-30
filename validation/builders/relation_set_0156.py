"""Order 0156: the fresh set (360), built with Cowork's salt after the freeze.

- **300 as in 0154** (`relation_set_0154`): 0150's six classes of 40 on place and date of birth, and 60 on place and
  date of death, from the store's full input kept to people with a page, the spent sets' people out (0150's, 0152's,
  0153's and now 0154's acceptance set).
- **The seventh class, 40: names with a frame word first or last** (Cowork's ruling 1 on the counts): 20 with the
  word first and 20 with it last, 5 a language and relation in each half (place and date of birth). The frame words
  are the placement's own (`place_subject._frame()`), read on the label's words as `counts_0156.classes` reads them.
  Only labels that name one item, with one best statement (`loop_wrongs_0150.a_fits`).
- **The eighth class, 20: names the store doesn't hold** (ruling 4). A one-item label of a person with a page, with
  an initial in front ("Q. Jon Kolb") or an ordinal behind ("Jon Kolb II"), 10 each, and the made name checked to be
  no label in the store: no hit exact or with its punctuation folded (`store_client.relation_store().items`). The
  store's name lookup forgives typos, so "Q. Jon Kolb" still hits Jon Kolb (`typo2`); those hits are kept on the row
  (`near`), since they are the risk the class reads. Place and date of birth, 5 a language and relation. There is
  no right item: `qid` and `truth` are empty, and the person the name was made from is kept (`base_qid`,
  `base_truth`), so a value said from that person is seen.
- Candidates are taken in the order of SHA-256 of `<salt>:<class>:<Q-id>`; a person is used once in the set.

    python -I validation/builders/relation_set_0156.py <entities_all.jsonl> <out dir> --salt <salt> --spent <set> ...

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
import relation_set_0154 as R  # noqa: E402

__wiring__ = "STANDALONE"

TOK = re.compile(r"[\w'\-]+")                              # as counts_0156 reads a label's words
LETTERS = "BCEFGHJKMNPRSTW"                                # an initial in front: no letter that is a frame word
ORDINALS = ("II", "III")
# Marked by eye from the labels only (Code C, 2026-12-24, on the set built with cw0156-cf556d551b9973bb), as in 0150,
# 0153 and 0154: the title class's labels whose title word is a name, not a title held. Reported with and without
# them; none removed. "Lord Allan" is a given name. Left unmarked, in doubt: "Princess Elizabeth Olowu" (a title
# with a surname, as a royal's style may read).
# Order 0157 (Code C, 2026-12-24, on the set built with cw0157-875f5bd0cedf3946): none of its 50 marked; every title
# word is a title held (Sir, Prince, Princess, Queen, Reine, Empress, Saint, Sultan).
# Order 0158 (Code C, 2026-12-25, on the set built with cw0158-bb0ba5cf8e4f2190): 2 of its 50, from the labels:
# "Prince Raj" (Prince Raj Paswan, an Indian politician) and "Sultan Sosnaliyev": the title word is the given name.
TITLE_IS_NAME = {"Q6678907": "Lord Allan Jay Velasco", "Q72192354": "Prince Raj", "Q4429490": "Sultan Sosnaliyev"}
FRAME_CLASSES = ("frame_first", "frame_last")


def frame_class(label: str, frame: set) -> list:
    w = [t.lower() for t in TOK.findall(label)]
    if len(w) < 2:
        return []
    return [k for k, hit in (("frame_first", w[0] in frame), ("frame_last", w[-1] in frame)) if hit]


def scan(path: str, frame: set) -> dict:
    """`relation_set_0154.scan_pages` and the two frame classes in one pass: {(form, lang): [(qid, label)]}."""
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
                    for k in [L.a_class(text)] + frame_class(text, frame):
                        if k:
                            a.setdefault((k, lang), []).append((e["id"], text))
    return a


def _row(st, cls: str, j: int, lang: str, qid, label: str, pid: int, truth, subj: str | None = None) -> dict:
    s = subj or label
    return {"id": f"r_{cls}_{j:02d}", "part": "A", "cls": cls, "lang": lang, "qid": qid, "subj": s, "pid": f"P{pid}",
            "truth": truth, "trap": L.trap(st, qid, label) if qid else [], "title_is_name": None,
            "trap_last": bool(st.items(re.split(r"[\s']+", s)[-1]) - {qid}), "text": L.A_ASK[(lang, f"P{pid}")].format(s=s)}


def build_frame(st, cand: dict, used: set) -> list:
    out = []
    for cls in FRAME_CLASSES:
        pools = {lang: iter(sorted(cand.get((cls, lang), []), key=lambda c: L.order(cls, c[0]))) for lang in ("en", "fr")}
        for j in range(20):
            lang, pid = ("en", "fr")[j % 2], (19, 569)[(j // 2) % 2]
            for qid, label in pools[lang]:
                if qid in used:
                    continue
                truth = L.a_fits(st, cls, qid, label, pid)
                if truth:
                    used.add(qid)
                    out.append(_row(st, cls, j, lang, qid, label, pid, truth))
                    break
            else:
                raise SystemExit(f"{cls}: the candidates ran out at question {j}")
    return out


def made_name(label: str, form: str, h: str) -> str:
    if form == "initial":
        return f"{LETTERS[int(h[:8], 16) % len(LETTERS)]}. {label}"
    return f"{label} {ORDINALS[int(h[8:16], 16) % len(ORDINALS)]}"


def build_made(st, cand: dict, used: set, salt: str) -> list:
    out, cls = [], "made"
    pools = {lang: iter(sorted(cand.get(("two_word", lang), []), key=lambda c: L.order(cls, c[0]))) for lang in ("en", "fr")}
    for j in range(20):
        lang, pid = ("en", "fr")[j % 2], (19, 569)[(j // 2) % 2]
        form = ("initial", "ordinal")[((j // 4) + (j % 4)) % 2]        # 10 each, and each language and relation mixed
        for qid, label in pools[lang]:
            if qid in used:
                continue
            made = made_name(label, form, hashlib.sha256(f"{salt}:{cls}:{qid}".encode()).hexdigest())
            hits = (st.ask({"op": "name", "text": made}) or {}).get("hits") or []
            if any(h.get("how") in ("exact", "folded") for h in hits):  # the made name must be no label in the store
                continue
            truth = L.a_fits(st, cls, qid, label, pid)
            if truth:
                used.add(qid)
                row = _row(st, cls, j, lang, None, label, pid, None, subj=made)
                row.update(form=form, base_qid=qid, base_label=label, base_truth=truth,
                           near=sorted({(h["id"], h.get("how")) for h in hits}))   # the store's typo hits, if any
                out.append(row)
                break
        else:
            raise SystemExit(f"made: the candidates ran out at question {j}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", required=True, help="0150's, 0152's, 0153's and 0154's sets: their people are out")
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
    rows += build_frame(st, cand, used)
    rows += build_made(st, cand, used, a.salt)
    for r in rows:
        r["namesakes"] = N.count(st, r["subj"], int(r["pid"][1:])) if r["qid"] else None
        if r["cls"] == "title":
            r["title_is_name"] = r["qid"] in TITLE_IS_NAME
    os.makedirs(a.out, exist_ok=True)
    p = pathlib.Path(a.out) / "set.jsonl"
    p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(len(rows), "questions;", p, "sha256", hashlib.sha256(p.read_bytes()).hexdigest())
    print("the title class, to mark by eye:", [(r["qid"], r["subj"]) for r in rows if r["cls"] == "title"])
    print("the seventh class:", [(r["cls"], r["subj"]) for r in rows if r["cls"] in FRAME_CLASSES])
    print("the eighth class:", [(r["form"], r["subj"]) for r in rows if r["cls"] == "made"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
