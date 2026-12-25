"""validation/counts_0158e.py -- order 0158's count e, before anything is built: on the six spent sets, offline, the
questions where a reader of the question's form takes a word inside the placed span (the placement as frozen in 0157,
`place_subject.place`, `CB_PLACE_SUBJECT=1`).

A reader takes a word inside the span when its reading changes once the span is replaced by a neutral name ("Zqx
Vbk"): it read the name's words as the question's grammar. Each reader is read as the turn calls it:
- `question_forms.tense_of` (the English auxiliaries; with `CB_STATEMENT_TIME=1` also `statement_time.tense_fr`),
  read twice, with that flag off and on;
- the year phrase: `ask_words.strip_as_of`, `pipeline._AS_OF`, `question_forms.AS_OF`;
- `question_forms.Forms.parse` (the relation and the tense a form reads) and the tense `ask_memory._time_check` uses
  (the form's, else the auxiliary's, else for an event `noun_tense`);
- `everyday.EverydayForms.restate` (the relation it restates, and whether its seed is the placed span).
A match of a tense word inside the span that does not change the reading (an earlier word decided) is counted apart.
The turn is the read's of 2026-12-24 (`counts_0158.READS`). No seat, no walk, no network.

    python validation/counts_0158e.py --out validation/logs/counts_0158e_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
from cubbyllm.local_paths import expand  # noqa: E402

__wiring__ = "STANDALONE"

NEUTRAL = "Zqx Vbk"
REL = {"P19": "place of birth", "P20": "place of death", "P569": "date of birth", "P570": "date of death",
       "P36": "capital", "P38": "currency", "P37": "official language", "P35": "head of state",
       "P6": "head of government"}


def readers(question: str, rel: str | None, forms, every) -> dict:
    """What each reader reads in the question."""
    from cubbyllm.reasoning import pipeline, statement_time
    from cubbyllm.reasoning.ask_words import strip_as_of
    from cubbyllm.reasoning.question_forms import AS_OF, noun_tense, tense_of
    out = {}
    for flag in ("0", "1"):
        os.environ["CB_STATEMENT_TIME"] = flag
        out[f"tense_of (CB_STATEMENT_TIME={flag})"] = tense_of(question)
        p = forms.parse(question)
        t = p[2] if p else tense_of(question)
        if p is None and forms.aspect(rel or "") == "event":
            t = noun_tense(question, rel, t)
        out[f"the time check's tense (CB_STATEMENT_TIME={flag})"] = t
    os.environ.pop("CB_STATEMENT_TIME", None)
    assert statement_time.on() is False
    out["strip_as_of: the year"] = strip_as_of(question)[1]
    out["pipeline._AS_OF"] = (m.group(1) if (m := pipeline._AS_OF.search(question)) else None)
    out["question_forms.AS_OF"] = (m.group(1) if (m := AS_OF.search(question)) else None)
    p = forms.parse(question)
    out["Forms.parse: the relation"] = p[1] if p else None
    out["Forms.parse: the tense"] = p[2] if p else None
    r = every.restate(question) if every is not None else None
    out["everyday restate: the relation"] = r[1] if r else None
    return out, (r[2] if r else None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    os.environ["CB_PLACE_SUBJECT"] = "1"
    import counts_0158 as C
    from counts_0157 import verdict
    from cubby_serve.board.store_client import labels_fn
    from cubbyllm.reasoning import place_subject as P
    from cubbyllm.reasoning.everyday import EverydayForms
    from cubbyllm.reasoning.question_forms import _TENSE_OF, Forms
    from loop_wrongs_0150 import Store
    labels, st, forms, every = labels_fn(), Store(), Forms(), EverydayForms()
    rep = {"sets": {}, "rows": [], "inside_not_deciding": []}
    for name, path in C.SETS.items():
        qs = [json.loads(x) for x in open(expand(path), encoding="utf-8")]
        reads = [(r, C.read_rows(r)) for r in C.READS[name]]
        c = collections.Counter()
        for q in qs:
            text = q["text"]
            spans = P.place(text, [], labels)
            if not spans:
                c["nothing placed (stopped or none)"] += 1
                continue
            masked = text
            for _t, s, e in sorted(spans, key=lambda p: -p[1]):
                masked = masked[:s] + NEUTRAL + masked[e:]
            rel = REL.get(q.get("pid") if isinstance(q.get("pid"), str) else f"P{q.get('pid')}")
            got, seed = readers(text, rel, forms, every)
            base, seed0 = readers(masked, rel, forms, every)
            took = {k: (base[k], v) for k, v in got.items() if v != base[k]}
            if seed is not None and not any(fold_in(seed, sp[0]) for sp in spans):
                took["everyday restate: its seed does not hold the placed span"] = (seed0, seed)
            for rx, tense in _TENSE_OF:
                for m in rx.finditer(text):
                    if any(s <= m.start() and m.end() <= e for _t, s, e in spans) and not any("tense" in k for k in took):
                        rep["inside_not_deciding"].append({"set": name, "id": q["id"], "text": text, "word": m.group(0),
                                                           "would read": tense})
                        c["a tense word inside the span, not deciding"] += 1
            if not took:
                continue
            row = {"set": name, "id": q["id"], "text": text, "placed": [s[0] for s in spans],
                   "took": {k: {"with the name masked": v[0], "as asked": v[1]} for k, v in took.items()}}
            hit = next(((r, rows[q["id"]]) for r, rows in reads if q["id"] in rows), None)
            if hit:
                v, cert, _s = verdict(C.SCORER.get(name, name), q, hit[1]["rec"], st.names)
                rec = hit[1]["rec"]
                row["turn"] = v + (f" | {rec.get('reason')}" if rec.get("answer") is None else "") + \
                    (" (certified)" if cert else "")
            c["a reader took a word inside the span"] += 1
            for k in took:
                c[f"reader: {k}"] += 1
            c[f"the turn: {row.get('turn', 'no read')}"] += 1
            rep["rows"].append(row)
        rep["sets"][name] = dict(sorted(c.items()))
        print(name, json.dumps(rep["sets"][name], ensure_ascii=False), flush=True)
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"e: {len(rep['rows'])} questions; a tense word inside the span not deciding: {len(rep['inside_not_deciding'])}")
    return 0


def fold_in(seed: str, span: str) -> bool:
    return " ".join(span.casefold().split()) in " ".join(seed.casefold().split())


if __name__ == "__main__":
    raise SystemExit(main())
