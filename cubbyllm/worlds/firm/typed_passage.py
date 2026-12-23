"""cubbyllm/worlds/firm/typed_passage.py -- round 5's configuration (b): a passage under the typed check (order 0139).

Cowork, 2026-12-23 16:39: where the typed binder finds no thing, a passage may answer, under the five passage
conditions (``passages.py``: every content word of the question in the sentence, one new span of the asked type, the
places agree, the place read again, the sentence quoted with its place) and the typed path's own checks:
- **the guards** of today's reader (repeats, superseded, a note named by its day), and facts first: when a
  "Label: value" line stands among the candidates, no passage answers (the typed path reads those);
- **one passage place only:** never a cell (cells are the typed path's), never two places;
- **the kind, on the VM's side:** the binder's kind must be asked (``binder.kind_of``) and agree with the passage
  tier's asked type, and the span must be of it: a person or an organisation the firm's own tables name for "who", a
  date for "when", a number for "how much" or "how many"; any other kind refuses;
- **a date is a date:** ISO, a day, month and year, or a day and a month by its name ("for 2026" refuses);
- **the VM certifies** the span as said at its place, at the one-hop threshold, and the place is read again.
Every outcome names its proposer: "the passage tier under the typed check (rules)".

Wired: STANDALONE (order 0139 round 5, configuration (b); read by ``validation/typed_read_0139.py --passages``).
"""
from __future__ import annotations

from . import binder, check, guard, passages
from . import words as W

__wiring__ = "STANDALONE"

PROPOSER = "the passage tier under the typed check (rules)"
_WANT = {"who": {"person", "org"}, "date": {"date"}, "number": {"amount", "number"}, "measure": {"amount", "number"}}


def _a_date(span: str) -> bool:
    """A date as the typed path writes one, or a day and a month by its name ("12 May", "le 3 mars")."""
    from .typed import DATE
    t = W.fold(span).strip()
    if DATE.match(t):
        return True
    parts = t.split()
    return len(parts) == 2 and parts[0].rstrip("er").isdigit() and parts[1] in W.MONTHS


def answer(idx, typed, question: str, run_fn) -> dict:
    """``answer`` with the passage, its place and the span; else ``dont_know`` with why."""
    import os
    from cubbyllm.reasoning.planner import Triple, normalize
    from cubbyllm.reasoning.programs import build_chain_program
    from .answer import _Ctx, _lexicon, _known, _passages
    out = {"kind": "dont_know", "proposer": PROPOSER, "places": [], "why": None}
    a = W.ask(question)
    kind = binder.kind_of(question)
    if kind is None or a["want"] not in _WANT or not (_WANT[a["want"]] & kind):
        return {**out, "why": "kind_not_a_span"}
    vocab = _lexicon(idx)
    if not a["content"] or not all(_known(w, vocab) for w in a["content"]):
        return {**out, "why": "unknown_word"}
    cands = idx.search(a["content"] + a["types"] + sorted({x for w in a["content"] for x in W.alts(w)}))
    qwords = {W.stem(p) for t in W.tokens(question) for p in W.parts(t)}
    prev, os.environ[passages.FLAG] = os.environ.get(passages.FLAG), "1"
    try:
        psg = [p for p in _passages(cands, a, _Ctx(idx), qwords)
               if (p["kind"] == "fact" or passages.keep(p, a, qwords))
               and not guard.repeats(p["text"], qwords) and not guard.superseded(idx, p, question)]
    finally:
        if prev is None:
            os.environ.pop(passages.FLAG, None)
        else:
            os.environ[passages.FLAG] = prev
    psg = passages.agree(guard.named_note(psg, question))
    if any(p["kind"] == "fact" for p in psg):
        return {**out, "why": "a_fact_stands"}
    psg = [p for p in psg if p["kind"] == "passage"]
    if len({(p["path"], p["page"]) for p in psg}) != 1:
        return {**out, "why": "no_one_passage" if not psg else "two_places"}
    p = psg[0]
    span = p["span"]
    if a["want"] == "who" and W.fold(span) not in typed.people | typed.orgs:
        return {**out, "why": "kind_not_held"}
    if a["want"] in ("number", "measure") and not any(ch.isdigit() for ch in span):
        return {**out, "why": "kind_not_held"}
    if a["want"] == "date" and not _a_date(span):        # "for 2026" is no date
        return {**out, "why": "kind_not_held"}
    t = Triple(obj=span, rel="said", subj=f"{p['path']} {p['page'] or ''}".strip())
    source, fns = build_chain_program([t], [t.rel])
    got = run_fn(source, fns[0]) or {}
    sim = got.get("similarity")
    if sim is None or sim < 1.0 or normalize(str(got.get("result") or "")) != normalize(span):
        return {**out, "why": "vm_not_certified"}
    if not check.holds(idx, p):
        return {**out, "why": "place_not_held"}
    place = {"file": p["path"], **({"page": p["page"]} if p["page"] else {})}
    return {**out, "kind": "answer", "why": None, "value": span, "text": p["text"], "places": [place]}
