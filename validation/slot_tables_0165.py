"""validation/slot_tables_0165.py -- 0165 probe (a): the host's slot table for each question that ended in a slot.

CPU only, no model, no read. The slot index is built as the server builds it (``cubby_serve.build.slot_index`` over
the fact store of 2,000 sampled questions and the wikikg world: 373,453 names), and each question is annotated by
``slots.extract`` as the seat would see it: with the reads' span flags off, and with ``CB_FIRST_ASK=1`` (0162's
possessive). ``CB_PLACE_SUBJECT`` needs the store's labels (the store mounted) and is not probed here.

For each question: its kind (a digit or a roman ordinal in it, or plain), its spans (``$E``/``$N``, the text each
covers), the annotated prompt, and whether a number of the question sits inside an entity span (extract gives a
number inside a name no ``$N``). ``--questions``: the local file of ``slot_rows_0165.py --texts`` (its
``by_question``); the output holds the questions, so it is a local file; ``--summary`` writes the counts alone.

    python validation/slot_tables_0165.py --questions <slot_rows.local.json> --out <tables.local.json> --summary <log>
        [--code <a clean worktree>]

``--code``: the checkout whose ``cubbyllm`` and ``cubby_serve`` are probed (the reads ran on agent-c's code, which
master lacks: ``first_ask``, ``place_subject``); default, this file's own.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
__wiring__ = "STANDALONE"
NUMBERED = re.compile(r"\d|\b[IVX]{2,4}\b")
FLAGS = {"off": {}, "first_ask": {"CB_FIRST_ASK": "1"}}


def kind(question: str) -> str:
    return "numbered" if NUMBERED.search(question) else "plain"


_FRAME = {"quel", "quelle", "quand", "où", "dans", "what", "where", "when", "who", "do", "did", "is", "was", "est"}
_NEXT = re.compile(r"^[ \-]*(?:[A-Z][\w'\-]*\.?|[IVX]{2,4}\b)")
_PREV = re.compile(r"(?:[A-Z][\w'\-]*\.?|[IVX]{2,4})[ \-]*$")


def shape(question: str, spans: list) -> str:
    """How the table holds the subject (a heuristic on the text): ``none`` (no $E), ``split`` (two or more $E),
    ``possessive`` (one $E ending in 's), ``fragment`` (one $E with a capitalised word or an initial right beside
    it, not a frame word), else ``whole``."""
    ents = [x for x in spans if x[0].startswith("$E")]
    if not ents:
        return "none"
    if len({x[0] for x in ents}) > 1:
        return "split"
    text = ents[0][1]
    if text.endswith("'s"):
        return "possessive"
    at = question.find(text)
    before, after = question[:at], question[at + len(text):]
    nxt, prv = _NEXT.match(after), _PREV.search(before)
    near = [m.group(0).strip(" -.").lower() for m in (nxt, prv) if m]
    return "fragment" if any(w and w not in _FRAME for w in near) else "whole"


def table(question: str, index, env: dict) -> dict:
    """The slot table under ``env``'s flags (set for the call, then restored)."""
    from cubbyllm.reasoning.slots import NUM_IN_TEXT_RX, extract
    keep = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        t = extract(question, index)
    finally:
        for k, v in keep.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    ents = [s for s in t.spans if s.kind == "E"]
    inside = [m.group(0) for m in NUM_IN_TEXT_RX.finditer(question)
              if any(s.start <= m.start() < s.end for s in ents)]
    spans = [[s.id, s.text] for s in t.spans]
    return {"spans": spans, "shape": shape(question, spans), "annotated": t.annotate(),
            "has_N": any(s.kind == "N" for s in t.spans), "numbers_inside_E": inside}


def index_as_served():
    from cubby_serve.build import slot_index
    from cubbyllm.worlds.fact_pool import V4_TABLE, load_sample
    from cubbyllm.worlds.fast_words import FastWordEncoder
    from cubbyllm.worlds.wikikg import wiki_world
    from cubbyllm.worlds.base import FactStore
    _q, _a, _h, _c, store = load_sample(2000, seed=0)
    facts = FactStore(store, enc=FastWordEncoder.from_npz(str(V4_TABLE)), name="facts")
    return slot_index(facts, wiki_world(path=None))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    ap.add_argument("--code")
    a = ap.parse_args(argv)
    if a.code:
        sys.path.insert(0, os.path.abspath(a.code))
    qs = sorted(json.load(open(a.questions, encoding="utf-8"))["by_question"])
    index = index_as_served()
    print(f"slot index: {len(index):,} names", flush=True)
    rows = [{"question": q, "kind": kind(q), **{f: table(q, index, env) for f, env in FLAGS.items()}} for q in qs]
    pathlib.Path(a.out).write_text(json.dumps({"index_names": len(index), "rows": rows}, ensure_ascii=False, indent=1),
                                   encoding="utf-8")
    import cubbyllm
    summ = {"what": "order 0165 probe (a): the host's slot table for the questions that ended in 'unknown slot'",
            "code": os.path.basename(os.path.dirname(os.path.dirname(cubbyllm.__file__))),
            "index_names": len(index), "questions": len(rows)}
    for k in ("numbered", "plain"):
        rs = [r for r in rows if r["kind"] == k]
        summ[k] = {"questions": len(rs), **{f: {"with_an_N_slot": sum(r[f]["has_N"] for r in rs),
                                                "a_number_inside_an_E_slot": sum(bool(r[f]["numbers_inside_E"]) for r in rs),
                                                "no_E_slot": sum(not any(s[0].startswith("$E") for s in r[f]["spans"]) for r in rs),
                                                "two_or_more_E_slots": sum(sum(s[0].startswith("$E") for s in r[f]["spans"]) > 1 for r in rs),
                                                "shape": dict(sorted(__import__("collections").Counter(r[f]["shape"] for r in rs).items()))}
                                            for f in FLAGS}}
    pathlib.Path(a.summary).write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summ, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
