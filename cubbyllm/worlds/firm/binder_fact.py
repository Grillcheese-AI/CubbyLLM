"""cubbyllm/worlds/firm/binder_fact.py -- the typed binder's documents: a "Label: value" fact as the thing (order 0139).

Split from ``binder`` (it reached 300 lines); the same rules, read over a document's facts.

Wired: STANDALONE (with ``binder``, behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

from . import words as W

__wiring__ = "STANDALONE"


_DOC_STOP = {"the", "and", "of", "de", "la", "le", "du", "des", "et", "en", "md", "txt", "pdf", "docx", "2025", "2026",
             "fr", "en"}


def bind_fact(typed, question: str, f: str | None = None, want=None, content: set[str] | None = None) -> dict:
    """Coverage step 1 (Cowork, 2026-12-23): a document's "Label: value" facts as the thing. The thing: the one
    document whose name's words (its file name, dates and file kinds aside) the question names, at least two of them;
    the attribute: one of its labels, through the glossary, of the kind asked; no word left over, as for rows."""
    from cubbyllm.reasoning.planner import QuestionPlan, Triple
    from .binder import FRAMING, PROPOSER, _kind_word, kind_of
    from .binder import hits as names_column
    if f is None:
        f, want, a = W.fold(question), kind_of(question), W.ask(question)
        content = set(a["content"]) | set(a["types"])
    docs: dict[str, set[str]] = {}
    for x in typed.facts:
        docs.setdefault(x["file"], {w for w in x["doc"] if w not in _DOC_STOP and not w.isdigit()})
    hits = {d: {w for w in words if W.found(w, W.bag(f))} for d, words in docs.items()}
    hits = {d: ws for d, ws in hits.items() if len(ws) >= 2 and len(ws) >= len(docs[d]) - 1}
    if not hits:
        return {"bound": False, "why": "no_thing"}
    best = max(len(ws) for ws in hits.values())
    top = [d for d, ws in hits.items() if len(ws) == best]
    if len(top) != 1:
        return {"bound": False, "why": "two_things"}
    doc = top[0]
    named = {w for w in content if any(W.found(w, {x}) for x in hits[doc])}
    free = content - named
    facts = [x for x in typed.facts if x["file"] == doc and any(names_column(w, x, "label") for w in free)]
    if not facts and want is None:                       # the document's name matched first; its words may then ask
        free = content
        facts = [x for x in typed.facts if x["file"] == doc and any(names_column(w, x, "label") for w in free)]
    if want is not None:
        facts = [x for x in facts if x["type"] in want]
    labels = {W.fold(x["label"]) for x in facts}
    if not facts:
        return {"bound": False, "why": "no_attribute"}
    if len(labels) > 1:
        return {"bound": False, "why": "two_attributes"}
    fact = facts[0]
    used = named | {w for w in content if names_column(w, fact, "label")}
    left = [w for w in content - used if w not in FRAMING and not _kind_word(w, want)]
    if left:
        return {"bound": False, "why": "word_left_over", "left": sorted(left)}
    name = doc.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " ")
    cell = {"header": fact["label"], "value": fact["value"], "type": fact["type"], "place": fact["place"]}
    row = {"file": doc, "key": name, "aliases": set(), "cells": [cell]}
    plan = QuestionPlan(relations=[None], tail=f"{fact['label'].lower()} of {name}", n_hop=1)
    return {"bound": True, "plan": plan, "triple": Triple(obj=fact["value"], rel=fact["label"].lower(), subj=name),
            "row": row, "rows": [row], "cell": cell, "kind": sorted(want) if want else None, "proposer": PROPOSER,
            "question": question,
            "thing": "document"}


def _source_words(typed, content: set[str]) -> set[str]:
    """The words naming a source ("according to the fee schedule"): one file's name, two or more of its words named."""
    files = {r["file"] for r in typed.rows} | {f["file"] for f in typed.facts}
    hits = []
    for p in files:
        name = {w for w in W.bag(p.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " ")) if not w.isdigit()}
        got = {w for w in content if W.stem(w) in name or w in name}
        if len(got) >= 2:
            hits.append(got)
    return hits[0] if len(hits) == 1 else set()
