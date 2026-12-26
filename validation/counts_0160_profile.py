"""Order 0160's counts, part e (`counts_0160.py` runs it): the profile question. Its shapes and its guards that are
lists of words; the turns of the reads that took the profile route, the entity against the names the placement places;
what the rule "the entity is a placed span, or the shape does not take the question" would change; and everyday
profile questions, made (no read holds one answered), placed offline.

Wired: STANDALONE (validation; `counts_0160.py`).
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shape_counts_0159 as S  # noqa: E402

__wiring__ = "STANDALONE"

MADE = ["Who is Victor Hugo?", "Who was Marie Curie?", "What is the Eiffel Tower?", "Where is Paris?",
        "What is photosynthesis?", "What is a black hole?", "Where is the Louvre?", "What was Victor Hugo known for?",
        "Qui est Marie Curie ?", "Où est Besançon ?", "Qu'est-ce que la photosynthèse ?", "Où se trouve le Louvre ?"]

def kept(ent: str, placed: list, articles_off: bool = True) -> bool:
    """The rule: the profile's entity is a placed span (both read without a leading article, as the profile reads it)."""
    from cubbyllm.reasoning.ask_forms import _strip_article
    from cubbyllm.reasoning.planner import normalize
    off = (lambda x: _strip_article(_strip_article(x), fr=True)) if articles_off else (lambda x: x)   # noqa: E731
    return normalize(off(ent or "")) in {normalize(off(p)) for p in placed}


def part_e(data: list) -> dict:
    from cubbyllm.reasoning import ask_forms as A
    from cubbyllm.reasoning import place_subject as PS
    from cubbyllm.reasoning.planner import normalize
    from cubby_serve.board.store_client import labels_fn
    shapes = {n: getattr(A, n).pattern for n in ("_PROFILE_ASK", "_KNOWN_FOR_EN", "_WHY_FAMOUS_EN", "_KNOWN_FOR_FR",
                                                  "_FR_PROFILE_ASK", "_WHEN_ASK")}
    guards = {n: sorted(getattr(A, n)) for n in ("_PARTICIPLES", "_TRAIL_PREPS", "_FR_PREDICATE", "_FR_CLAUSE",
                                                 "_PRONOUN_ENTS")}
    labels, turns, twice = labels_fn(), [], 0
    for s, read, on, qs, recs, _ in data:
        by_text, seen = {q["text"]: q for q in qs}, set()
        for d in map(json.loads, open(os.path.join(S.LOGS, read.replace(".jsonl", ".history.jsonl")), encoding="utf-8")):
            if "ask" not in d:
                continue
            if d["question"] in seen:                    # the history holds some turns twice: one per question
                twice += 1
                continue
            seen.add(d["question"])
            q = by_text.get(d.get("question")) or {}
            ent = (d.get("entities") or [d.get("seed")])[0]
            with S.flags(dict(on, CB_PLACE_SUBJECT="1")):
                placed = [p[0] for p in PS.place(d["question"], [], labels)]
            keeps = kept(ent, placed)
            said = d.get("answer")
            right = bool(said) and normalize(str(said)) in {normalize(n) for n in (q.get("truth") or {}).get("names") or []}
            turns.append({"set": s, "id": q.get("id"), "question": d["question"], "ask": d["ask"], "entity": ent,
                          "placed": placed, "the rule keeps it": keeps, "did": S.what(d), "right": right})
    changed = [t for t in turns if not t["the rule keeps it"]]
    with S.flags({"CB_PLACE_SUBJECT": "1"}):                  # none answered on the sets: everyday ones, made
        made = {q: {"profile": (pa := A.profile_ask(q)), "placed": (pl := [p[0] for p in PS.place(q, [], labels)]),
                    "kept, strict": kept(pa[1], pl, False), "kept, articles off": kept(pa[1], pl)} for q in MADE}
    return {"shapes": shapes, "guards that are lists of words": guards, "profile turns": len(turns),
            "history records of them held twice": twice,
            "the rule changes": len(changed), "a right answer lost": sum(t["right"] for t in changed),
            "by what": dict(collections.Counter(f"{t['ask']} | {t['did']} | kept {t['the rule keeps it']}" for t in turns)),
            "made profile questions (placement, no tier)": made, "turns": turns}
