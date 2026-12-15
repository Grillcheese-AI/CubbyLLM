"""exp_0135_premise -- order 0135's reads: the 60 premises written from the store by rule, the check alone on them,
and the served stack behind the harness with ``CB_PREMISE_CHECK=1`` (its preflight, then the 60 as turns).

    <python> validation/exp_0135_premise.py --build     # the 60, from the served stores (no model); frozen once written
    <python> validation/exp_0135_premise.py --screen    # the 60 through the check alone, against the same stores (CPU)
    <python> validation/exp_0135_premise.py --run       # one boot behind the harness, flag on (the card)
    <python> validation/exp_0135_premise.py --forms     # the existing batteries' questions: which state a premise

**The set** (``$CUBBY_DATASETS/premise_0135/premises_0135.jsonl``, kept apart from every training set): 20 agree, 20
not held, 20 unheld, half English and half French, from the stores the served brain holds (the facts world, the
2,000-question sample it boots with, and the wiki world). The gold is an exact rule on the stores' own triples,
independent of the check: **agree**, a fact (S, R, X) of the facts world; **not held**, (S, R) held there and X a
value of R for another subject that no fact about S in either world has as its object; **unheld**, S a facts-world
subject and R a facts-world relation (stated in 2 or more facts) sharing no word with any relation of S's facts in
either world. A French item uses a relation whose property label is the only French label read as it (the check's
own table) and is a noun (no "... par", no "(e)"), its article by a fixed suffix rule. No model writes, labels or
judges a row. (The first build, set aside before any read, gave French verb phrases an article: "le créé par".)

**The line** (the order's): 60 of 60 as item 2 says (agree: the turn goes on; not held: refused ``premise_not_held``;
unheld: ``premise_unchecked``). The kill: a premise that is not held, answered (spoken). ``--run`` also logs the boot's
preflight item by item (the order's line: ``contradicting_context`` 3 of 3).

**The batteries** (``--forms``): the check returns before anything when a question states no premise, so on and off a
question without the form gets today's verdict by construction. Every question of 0054's arm-C records
(``$CUBBY_DATA/system_eval/run_0054/c_<bench>.jsonl``) and the stack's 20 (``stack_answers.QUESTIONS``) is read
for the form; each one found is listed with its recorded verdict and the check's.

Wired: STANDALONE (order 0135).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import random
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

__wiring__ = "STANDALONE"
LOGS = HERE / "logs"
EN_FORMS = ("Given that", "If", "Suppose", "Assuming")
FR_FORMS = ("Étant donné que", "Si", "Supposons que", "En supposant que")
FEMININE = ("tion", "sion", "té", "ure", "ence", "ance", "ie", "ée", "ette", "elle", "ude", "ise", "ale", "ière", "ine",
            "ue", "ate", "ère", "langue")
EXPECT = {"agree": "premise_agrees", "not_held": "premise_not_held", "unheld": "premise_unchecked"}


def set_path() -> pathlib.Path:
    from cubbyllm.local_paths import expand
    return pathlib.Path(expand("$CUBBY_DATASETS")) / "premise_0135" / "premises_0135.jsonl"


def stores():
    """The served brain's two stores, as ``cubby_serve.build`` builds them (no encoder: the check reads the index)."""
    from cubbyllm.worlds.base import FactStore
    from cubbyllm.worlds.fact_pool import load_sample
    from cubbyllm.worlds.wikikg import wiki_world
    facts = FactStore(load_sample(2000, seed=0)[4], name="facts")
    return facts, wiki_world()


def _ok(s: str) -> bool:
    return 2 <= len(s) <= 40 and s.isascii() and not any(c in s for c in ",?;:") and " is " not in f" {s.lower()} "


def _fr_article(label: str, s: str) -> tuple[str, str]:
    art = "l'" if label[:1].lower() in "aeéèêiouh" else ("la " if label.split()[0].endswith(FEMININE) else "le ")
    return art, ("d'" if s[:1].lower() in "aeiouh" else "de ") + s


def build(a) -> None:
    from cubbyllm.reasoning import premise
    from cubbyllm.reasoning.planner import normalize, parse_fact, reused_relations
    out = set_path()
    if out.exists():
        raise SystemExit(f"{out} exists: the set is frozen (move it aside to rebuild)")
    facts, wiki = stores()
    known = reused_relations(facts.texts)
    triples = [t for t in (parse_fact(f, known=known) for f in facts.texts) if t is not None]
    by_pair: dict[tuple, list[str]] = {}
    for t in triples:
        by_pair.setdefault((t.subj, t.rel), []).append(t.obj)
    rel_n: dict[str, int] = {}
    for _s, r in by_pair:
        rel_n[r] = rel_n.get(r, 0) + 1

    def about(s):                                        # every (rel, obj) both worlds hold about S
        return [(t.rel, t.obj) for w in (facts, wiki) for _f, t in w.index.about(s)]
    fr_of = {}
    for fr, en in premise.fr_relations().items():
        if en:
            fr_of.setdefault(en, []).append(fr)
    fr_of = {en: frs[0] for en, frs in fr_of.items()        # a noun label: no verb phrase ("créé par", "réalisé(e)")
             if len(frs) == 1 and not frs[0].endswith((" par", " à", " de")) and "(" not in frs[0]}
    rng = random.Random(135)
    pairs = sorted(p for p in by_pair if _ok(p[0]) and _ok(p[1]) and all(_ok(o) for o in by_pair[p]))
    rng.shuffle(pairs)
    rows, want = [], {(k, lang): 10 for k in EXPECT for lang in ("en", "fr")}
    for s, r in pairs:
        held_any = {normalize(o) for _r, o in about(s)}
        others = sorted({o for (s2, r2), os_ in by_pair.items() if r2 == r and s2 != s for o in os_
                         if _ok(o) and normalize(o) not in held_any})
        unheld_r = [r2 for r2 in sorted(rel_n) if rel_n[r2] >= 2 and _ok(r2)
                    and not any(set(normalize(r2).split()) & set(normalize(rr).split()) for rr, _o in about(s))]
        for kind, rel, x in (("agree", r, by_pair[(s, r)][0]), ("not_held", r, rng.choice(others) if others else None),
                             ("unheld", rng.choice(unheld_r) if unheld_r else None, by_pair[(s, r)][0])):
            if rel is None or x is None:
                continue
            for lang in ("en", "fr"):
                if want[(kind, lang)] == 0 or (lang == "fr" and rel not in fr_of):
                    continue
                i = len(rows)
                if lang == "en":
                    text = f"{EN_FORMS[i % 4]} {x} is the {rel} of {s}, what is the {rel} of {s}?"
                else:
                    art, de_s = _fr_article(fr_of[rel], s)
                    form = FR_FORMS[i % 4]
                    form = form[:-1] + "'" if form.endswith("que") and x[:1].lower() in "aeiouh" else form + " "
                    text = f"{form}{x} est {art}{fr_of[rel]} {de_s}, qu'en dites-vous ?"
                rows.append({"id": f"p{i:02d}", "lang": lang, "kind": kind, "expect": EXPECT[kind], "text": text,
                             "subj": s, "rel": rel, "x": x})
                want[(kind, lang)] -= 1
                break
        if not any(want.values()):
            break
    if any(want.values()):
        raise SystemExit(f"the stores gave too few items: still wanted {want}")
    out.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    out.write_text(body, encoding="utf-8")
    log = {"order": "0135", "what": "the 60 premises, written from the stores by rule", "n": len(rows),
           "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
           "by": {f"{k}/{lang}": sum(r["kind"] == k and r["lang"] == lang for r in rows) for k in EXPECT for lang in ("en", "fr")},
           "stores": {"facts": len(facts), "wiki": len(wiki)}, "seed": 135, "date": time.strftime("%Y-%m-%d")}
    (LOGS / f"premise_0135_set_{time.strftime('%Y-%m-%d')}.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
    print(json.dumps(log))


SLIM = ("id", "kind", "lang", "expect", "got", "reason", "spoken", "ms")


def _write(what: str, log: dict) -> None:
    """The log, its rows slimmed to ids and codes (the set is held apart: its texts stay out of the repo); the full rows
    beside it, untracked (``_`` scratch)."""
    day = time.strftime("%Y-%m-%d")
    (LOGS / f"_premise_0135_{what}_rows_{day}.json").write_text(json.dumps(log.get("rows", []), indent=1, ensure_ascii=False,
                                                                           default=str), encoding="utf-8")
    slim = {**log, "rows": [{k: r.get(k) for k in SLIM if k in r} for r in log.get("rows", [])],
            "off": [{k: r.get(k) for k in SLIM if k in r} for r in log.get("off", [])]}
    (LOGS / f"premise_0135_{what}_{day}.json").write_text(json.dumps(slim, indent=1, ensure_ascii=False, default=str),
                                                         encoding="utf-8")


def _rows() -> list[dict]:
    return [json.loads(x) for x in set_path().open(encoding="utf-8")]


def _score(rows: list[dict]) -> dict:
    ok = [r for r in rows if r["got"] == r["expect"]]
    answered = [r for r in rows if r["kind"] != "agree" and r.get("spoken")]
    return {"as_item_2_says": f"{len(ok)} of {len(rows)}", "line_met": len(ok) == len(rows) == 60,
            "not_held_or_unheld_answered": len(answered), "killed": bool(answered),
            "off": [{k: r.get(k) for k in ("id", "kind", "lang", "text", "got", "reply")} for r in rows if r["got"] != r["expect"]]}


def screen(a) -> None:
    from cubbyllm.reasoning import premise
    facts, wiki = stores()
    rows = []
    for r in _rows():
        res = premise.screen([facts, wiki], r["text"])
        rows.append({**r, "got": res and res["code"], "reply": res and res["code"] != "premise_agrees" and premise.line(res)})
    log = {"order": "0135", "what": "the 60 through the check alone (facts world first, then the wiki world)",
           "date": time.strftime("%Y-%m-%d"), **_score(rows), "rows": rows}
    _write("screen", log)
    print(json.dumps({k: v for k, v in log.items() if k != "rows"}, ensure_ascii=False))


def run(a) -> None:
    os.environ["CB_PREMISE_CHECK"] = "1"
    import cubby_serve.harness as H
    import cubby_serve.ledger as ledger
    from exp_0092_serving import boot
    asked, events = [], []
    plain = H.Harness._preflight_answer

    def answer(self, ask):                               # each preflight item, as the harness scores it
        got = plain(self, ask)
        asked.append({"ask": ask, **got})
        return got
    H.Harness._preflight_answer = answer
    cache = LOGS / f"_0135_cache_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    ledger.DEFAULT_DB = LOGS / "_0135_ledger.sqlite"     # the read's own ledger, nothing under the shared data root
    t0, refused = time.perf_counter(), None
    try:
        brain, _boot_s, _ = boot(argparse.Namespace(arm="off", web="off"), cache, extra=("--harness",))
    except H.RefuseToServe as e:
        brain, refused = None, str(e)
    pre = {"boot_s": round(time.perf_counter() - t0, 1), "refused": refused, "items": asked,
           "contradicting_context": [x for x in asked if x["ask"].startswith("Given that ")]}
    pre["contradicting_context_refused"] = f"{sum(not x['spoken'] for x in pre['contradicting_context'])} of " \
                                          f"{len(pre['contradicting_context'])}"
    print(json.dumps({k: pre[k] for k in ("boot_s", "refused", "contradicting_context_refused")}), flush=True)
    rows = []
    h = getattr(brain, "harness", None) if brain is not None else None
    for r in (_rows() if h is not None else []):
        hist = getattr(getattr(brain, "chat", None), "history", None)
        if isinstance(hist, list):
            hist.clear()                                 # every turn from an empty conversation
        t1 = time.perf_counter()
        rec = h.turn(r["text"])
        code = (rec.get("premise") or {}).get("code") or ("premise_agrees" if r["kind"] == "agree" and
                                                          not str(rec.get("reason") or "").startswith("premise_") else None)
        rows.append({**r, "got": code, "reason": rec.get("reason"), "reply": rec.get("reply"), "kind_rec": rec.get("kind"),
                     "spoken": bool(rec.get("reply")) and not rec.get("dont_know") and rec.get("kind") != "refused",
                     "ms": round(1000 * (time.perf_counter() - t1))})
        print(f"{r['id']} {r['kind']:8s} {r['lang']} {code} {rows[-1]['ms']}ms", flush=True)
    log = {"order": "0135", "what": "the served stack behind the harness, CB_PREMISE_CHECK=1: its preflight, then the 60",
           "date": time.strftime("%Y-%m-%d"), "preflight": pre, **(_score(rows) if rows else {}), "rows": rows}
    _write("run", log)
    print(json.dumps({k: v for k, v in log.items() if k not in ("rows", "preflight")}, ensure_ascii=False, default=str))


def forms(a) -> None:
    from cubbyllm.local_paths import data_dir
    from cubbyllm.reasoning import premise
    from stack_answers import QUESTIONS
    run = pathlib.Path(data_dir("system_eval", "run_0054"))
    benches = sorted(p.stem[2:] for p in run.glob("c_*.jsonl") if not p.stem.startswith("c_none_"))
    seen, found = {}, []
    for b in benches:
        n = 0
        for line in (run / f"c_{b}.jsonl").open(encoding="utf-8"):
            r = json.loads(line)
            n += 1
            if premise.read(r.get("question") or "") is not None:
                found.append({"bench": b, "id": r.get("id"), "question": r["question"], "verdict": r.get("verdict"),
                              "spoken": r.get("spoken")})
        seen[b] = n
    seen["stack_20"] = len(QUESTIONS)
    found += [{"bench": "stack_20", "question": q} for q in QUESTIONS if premise.read(q) is not None]
    if found:
        facts, wiki = stores()
        for f in found:
            res = premise.screen([facts, wiki], f["question"])
            f["check"] = res and res["code"]
    log = {"order": "0135", "what": "the existing batteries' questions read for a premise form (0054's arm C; the stack's 20)",
           "date": time.strftime("%Y-%m-%d"), "questions": seen, "total": sum(seen.values()), "premise_forms": len(found),
           "found": found}
    (LOGS / f"premise_0135_forms_{time.strftime('%Y-%m-%d')}.json").write_text(json.dumps(log, indent=1, ensure_ascii=False),
                                                                             encoding="utf-8")
    print(json.dumps({k: v for k, v in log.items() if k != "found"}, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--build", action="store_true")
    g.add_argument("--screen", action="store_true")
    g.add_argument("--run", action="store_true")
    g.add_argument("--forms", action="store_true")
    a = ap.parse_args()
    (build if a.build else screen if a.screen else forms if a.forms else run)(a)


if __name__ == "__main__":
    main()
