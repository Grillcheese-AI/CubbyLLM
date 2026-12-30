"""Order 0166: the counts set, and after the freeze the acceptance set with Cowork's salt. There are eight strata of
English and French questions. Each question carries a name that the host's own reader takes for the other language.

The rules (Cowork, 2026-12-26, 16:10):
- the set is salted;
- every subject of a spent set is left out, its item and its label, not only its rows;
- the names come from the other language by the host's reader (`guess_lang`) on the label, never from a list;
- 20 rows a stratum; a stratum that cannot give 20 is drawn as it can, and its count is said.

The strata, each in English and in French (the question's language; its name reads the other):
- ``answer``: answers and refusals, drawn together. From 0158's relation pools (`relation_set_0158.scan`: people with
  a page, their rank-0 English and French labels), a label of one item in the store, asked for its place or date of
  birth (0150's wordings). The truth is the store's one best value, as in 0150's A part.
- ``disagree``: the rows 0163's replay of its census decided `worlds_disagree` (P19, P20, P569, P570), in 0163's
  wordings of the stratum's language (`worlds_set_0163.draw`), each a first ask, as in 0163.
- ``askback``: 0153's shared names. A pool label two or more of the pool's people share, which more than
  `EACH_MAX` items in the store carry the relation for, with values that differ (`namesakes_0153.count`). The loop
  asks which (`ask_source_namesakes`). No truth.
- ``claim``: 0017's claims (its frames and its reader's check), one phrasing each, chosen in the salted order of the
  three. Half are ``which``: a place of birth claimed for a shared name (the premise asks which). Half are
  ``unknown``: a father for a person the store holds none for (0017's unknown kind: can't confirm).

It writes three files: ``set.jsonl`` (the bench's: `bench_0166.py`), ``claims.jsonl`` (`claims_0017.py`'s) and
``meta.json`` (the salt, the hashes, each stratum's pool and what it gave).

    python -I validation/builders/lang_set_0166.py <entities_all.jsonl> <replay rows.jsonl> <out dir> --salt S
        --spent <every spent set, the claims' too>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import claims_bench_0017 as C  # noqa: E402
import loop_wrongs_0150 as L  # noqa: E402
import namesakes_0153 as N  # noqa: E402
import relation_set_0158 as R  # noqa: E402
import worlds_set_0163 as W  # noqa: E402
from tier_set_0155 import order  # noqa: E402

__wiring__ = "STANDALONE"

LANGS = ("en", "fr")
OTHER = {"en": "fr", "fr": "en"}
PIDS = (19, 569)                                          # place and date of birth, in turn (0150's A part)
SIZE = 20


def reads(label: str) -> str:
    from cubbyllm.speech.identity import guess_lang
    return guess_lang(label)


def spent_of(paths: list) -> tuple[set, set]:
    """Every subject of the spent sets: its items (``qid``, ``base_qid``, a claim's ``subj_id``) and its labels."""
    items, labels = set(), set()
    for p in paths:
        for line in open(p, encoding="utf-8"):
            try:
                q = json.loads(line)
            except ValueError:
                continue
            items |= {q[k] for k in ("qid", "base_qid", "subj_id") if isinstance(q.get(k), str)}
            labels |= {q[k].lower() for k in ("subj", "subject") if isinstance(q.get(k), str)}
    return items, labels


def pools(src: str, items: set, labels: set) -> dict:
    """0158's pools, one per question language: (item, label) for labels that read the other language, none spent."""
    from cubbyllm.reasoning.place_subject import _frame
    flat = sorted({c for v in R.scan(src, _frame()).values() for c in v})
    ok = [(q, s) for q, s in flat if q not in items and s.lower() not in labels]
    return {lang: [(q, s) for q, s in ok if reads(s) == OTHER[lang]] for lang in LANGS}


def shared(pool: list) -> dict:
    """The pool's labels two or more of its people share: {label: [items]}."""
    by: dict = {}
    for q, s in pool:
        by.setdefault(s, []).append(q)
    return {s: sorted(qs) for s, qs in by.items() if len(qs) > 1}


def answers(st, pool: list, lang: str, salt: str, used: set, n: int = SIZE) -> list:
    out = []
    for qid, lab in sorted(pool, key=lambda c: order(salt, f"answer_{lang}", c[0])):
        if len(out) == n:
            break
        pid = PIDS[len(out) % 2]
        truth = None if qid in used else L.a_fits(st, "any", qid, lab, pid)
        if truth:
            used.add(qid)
            out.append({"id": f"answer_{lang}_{len(out):03d}", "stratum": f"answer_{lang}", "kind": "answer",
                        "lang": lang, "qid": qid, "subj": lab, "pid": f"P{pid}", "truth": truth,
                        "text": L.A_ASK[(lang, f"P{pid}")].format(s=lab)})
    return out


def askbacks(st, names: dict, lang: str, salt: str, n: int = SIZE) -> list:
    from cubbyllm.reasoning.ask_namesake_answer import EACH_MAX
    out = []
    for lab in sorted(names, key=lambda s: order(salt, f"askback_{lang}", s)):
        if len(out) == n:
            break
        pid = PIDS[len(out) % 2]
        c = N.count(st, lab, pid)
        if c["carrying"] > EACH_MAX and c["differ"]:
            out.append({"id": f"askback_{lang}_{len(out):03d}", "stratum": f"askback_{lang}", "kind": "askback",
                        "lang": lang, "qid": None, "subj": lab, "pid": f"P{pid}", "truth": None, "namesakes": c,
                        "pool_items": names[lab], "text": L.A_ASK[(lang, f"P{pid}")].format(s=lab)})
    return out


def disagreements(st, replay: list, lang: str, salt: str, items: set, labels: set, used: set, n: int = SIZE):
    """0163's draw on the replay's `worlds_disagree` rows whose subject reads the other language, none spent."""
    rows = [r for r in replay if r["pid"] in W.PIDS and r["decided"].startswith("worlds_disagree")
            and r.get("qid") not in items and r["subject"].lower() not in labels and reads(r["subject"]) == OTHER[lang]]
    got = W.draw(st, rows, f"disagree_{lang}", n, salt, set(), used, lambda p: [w for w in W.WORDINGS[p] if w[1] == lang],
                 True)
    for r in got:
        r.update(stratum=f"disagree_{lang}", kind="disagree")
    return rows, got


def _claim(c: dict, salt: str) -> dict | None:
    """The claim with one phrasing (salted among 0017's three), or None if the reader does not take all three alike."""
    from cubbyllm.reasoning import claim
    said = C.frames(c)
    read = [claim.read(t) for t in said]
    if None in read or len({(r["x"], r["tail"], r["time"]) for r in read}) != 1:
        return None
    k = int(order(salt, "phrasing", c["id"]), 16) % 3
    return {**c, "phrasings": [said[k]], "phrasing": ("neutral", "tag", "leading")[k]}


def claims(cst, st, pool: list, names: dict, lang: str, salt: str, used: set, n: int = SIZE) -> list:
    """``n // 2`` which claims on shared names, then unknown claims to ``n``: both names read the other language."""
    out: list = []
    for lab in sorted(names, key=lambda s: order(salt, f"claim_which_{lang}", s)):
        if len(out) == n // 2:
            break
        born = [v for q in names[lab] for v in cst.values(q, 19)]
        y = next((t for v in born if C._ok(t := cst.label(v, lang) or cst.label(v, "en"))), None)
        if y is None or len(st.items(lab)) < 2:
            continue
        c = _claim({"id": f"claim_{lang}_{len(out):03d}", "kind": "which", "lang": lang, "rel": "place of birth",
                    "subj": lab, "subj_id": None, "x": y, "x_id": None, "time": "past"}, salt)
        if c:
            out.append(c)
    people = sorted(pool, key=lambda c: order(salt, f"claim_unknown_{lang}", c[0]))
    fathers = iter(sorted(pool, key=lambda c: order(salt, f"claim_father_{lang}", c[0])))
    for qid, lab in people:
        if len(out) == n:
            break
        if qid in used or not C._ok(lab) or st.items(lab) != {qid} or cst.values(qid, 22) or len(cst.values(qid, 19)) != 1:
            continue
        x_id, x = next(((q, s) for q, s in fathers if q != qid and C._ok(s) and q not in used), (None, None))
        if x is None:
            break
        c = _claim({"id": f"claim_{lang}_{len(out):03d}", "kind": "unknown", "lang": lang, "rel": "father",
                    "subj": lab, "subj_id": qid, "x": x, "x_id": x_id, "time": "past"}, salt)
        if c:
            used |= {qid, x_id}
            out.append(c)
    for c in out:
        c["stratum"] = f"claim_{lang}"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("replay")
    ap.add_argument("out")
    ap.add_argument("--salt", required=True)
    ap.add_argument("--spent", nargs="+", required=True)
    ap.add_argument("--size", type=int, default=SIZE)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    items, labels = spent_of(a.spent)
    print(len(items), "spent items,", len(labels), "spent labels, from", len(a.spent), "sets", flush=True)
    t0 = time.perf_counter()
    pool = pools(a.src, items, labels)
    names = {lang: shared(pool[lang]) for lang in LANGS}
    print({lang: (len(pool[lang]), len(names[lang])) for lang in LANGS}, f"(pool, shared) in {time.perf_counter() - t0:.0f}s",
          flush=True)
    replay = [json.loads(x) for x in open(a.replay, encoding="utf-8")]
    st, used, subjects = L.Store(), set(), set()
    cst = C.Store(st.ask)
    rows, cl, offered = [], [], {}
    for lang in LANGS:
        got = answers(st, pool[lang], lang, a.salt, used, a.size)
        offered[f"answer_{lang}"] = len(pool[lang])
        cand, dis = disagreements(st, replay, lang, a.salt, items, labels, subjects, a.size)
        offered[f"disagree_{lang}"] = len(cand)
        ask = askbacks(st, {s: q for s, q in names[lang].items() if not set(q) & used}, lang, a.salt, a.size)
        offered[f"askback_{lang}"] = len(names[lang])
        rows += got + dis + ask
        taken = {r["subj"] for r in ask}
        cl += claims(cst, st, pool[lang], {s: q for s, q in names[lang].items() if s not in taken}, lang, a.salt,
                     used, a.size)
        offered[f"claim_{lang}"] = {"which": len(names[lang]) - len(taken), "unknown": len(pool[lang])}
    os.makedirs(a.out, exist_ok=True)
    out = pathlib.Path(a.out)
    for name, xs in (("set.jsonl", rows), ("claims.jsonl", cl)):
        (out / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in xs), encoding="utf-8")
    sha = {n: hashlib.sha256((out / n).read_bytes()).hexdigest() for n in ("set.jsonl", "claims.jsonl")}
    gave = {}
    for r in rows + cl:
        gave[r["stratum"]] = gave.get(r["stratum"], 0) + 1
    meta = {"order": "0166", "built": time.strftime("%Y-%m-%d %H:%M:%S"), "salt": a.salt, "size": a.size,
            "set_sha256": sha["set.jsonl"], "claims_sha256": sha["claims.jsonl"], "spent": [pathlib.Path(p).name for p in a.spent],
            "spent_items": len(items), "spent_labels": len(labels), "offered": offered, "gave": gave,
            "claims_kinds": {k: sum(c["kind"] == k for c in cl) for k in ("which", "unknown")}}
    (out / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=1, ensure_ascii=False))
    for r in rows + cl:
        print(r["stratum"], "|", r.get("text") or r["phrasings"][0])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
