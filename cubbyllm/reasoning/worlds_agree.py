"""cubbyllm/reasoning/worlds_agree.py -- when two of the store's worlds disagree on one value, nothing is certified alone
(order 0163, item 1). Behind ``CB_WORLDS_AGREE=1``, off for users; off, nothing here runs and the record is as before.

0162's served arm certified "Cambridge City Indiana" for Clark Wissler's birthplace from the wiki world, whose rows
carry no ids, while the Wikidata store holds Hagerstown. Here, the first of the checks a walked answer passes before it
is said (`AskMemory._checked`):

1. **The value and its property.** The walk's last fact: its subject, its relation, its value. The property is the
   one the walk was placed on (`rec["id_read"]`, order 0157), else the one the relation's wording names in the
   property table (`place_relation.one`). None: the answer stands.
2. **Only a property that takes one value** (item 2): the single-value or the single-best-value constraint, read from
   the property's own entity in the store (`worlds_agree_rules.single`). Any other: the answer stands.
3. **The worlds' values.** The name-keyed worlds the loop walks (a world with a triple index and no item statements:
   the wiki world, and what the loop learned into it): every value they hold for the subject's name on that
   property. The store's: the item the walk was placed on, else the items the store names by the subject's name
   exactly or with its punctuation folded, those that hold the property.
4. **The comparison** (`worlds_agree_rules.kind`): same, a spelling split (2d), unconfirmed more words, nested places
   (2b) and a coarser date are no conflict. Any other kind is. Order 0167 (``CB_WIKI_LOOSE_DATES=1``): a marked loose
   date is met at its precision (`wiki_loose_dates.kind`), is no identity evidence, and is shown with its mark.
5. **No conflict: the answer stands.** A conflict: the turn refuses and shows the values as `ambiguous_hop` shows its
   branches (the record's ``branches`` and ``refused["verified_answers"]``; 0162's ruling on what is shown):
   - ``worlds_disagree``: each world's value, the world's and the store's;
   - ``subject_in_doubt`` (2c): the store item and the world's subject disagree on another identifying property
     (`worlds_agree_rules.doubt`), or a name the store gives several items holding values that conflict with no
     item left once those in doubt are set aside. Only the side placed as the asked subject is shown (2c amended,
     05:02): the name-keyed world's values, or the store's where the walk was placed by id. Never the side in doubt.
   The reply line says so in the question's language (item 1b, `worlds_agree_say.line`).
   Each value's world is kept in ``rec["worlds_agree"]``, a provenance field: the audit view shows it, a user's
   copy of the record drops it (`speech.audience.PROVENANCE_FIELDS`), and no reply names a world.

``STORE`` is the store handle (`cubby_serve.board.store_client.relation_store`), set at boot by `cubby_serve.build`;
None (no store on disk): nothing is checked.

Wired: WIRED (``AskMemory._checked``; ``STORE`` from ``cubby_serve.build``).
"""
from __future__ import annotations

import os

from . import worlds_agree_rules as R

__wiring__ = "WIRED"

FLAG = "CB_WORLDS_AGREE"
STORE = None
STORE_WORLD = "wikidata"
_SINGLE: dict[str, bool] = {}


def on() -> bool:
    return os.environ.get(FLAG) == "1"


def _worlds(world) -> list:
    """The name-keyed worlds: the loop's world and, for a ``Stores``, its first and its others, each once."""
    d = vars(world) if hasattr(world, "__dict__") else {}
    out = []
    for w in [world, d.get("primary"), *d.get("others", [])]:
        if (w is not None and all(w is not x for x in out) and callable(getattr(getattr(w, "index", None), "about", None))
                and not callable(getattr(w, "statements_of", None))):
            out.append(w)
    return out


def held(world, subject: str, table: dict, learned: frozenset = frozenset()) -> dict:
    """{property id: [(value, world name)]} the name-keyed worlds hold for the subject's name. A fact the turn
    learned from the store's own source (`learned`) is no world's claim: it is left out (counts read, 05:52: the live
    source's "Dargaz" beside the dump's "Kabud Gonbad Rural District" read as the store disagreeing with itself)."""
    from .place_relation import one
    out: dict[str, list] = {}
    for w in _worlds(world):
        for fact, t in w.index.about(subject):
            if " ".join(str(fact).split()) in learned:
                continue
            pid = one(t.rel, table)
            pair = (t.obj, getattr(w, "name", "world"))
            if pid and pair not in out.setdefault(pid, []):
                out[pid].append(pair)
    return out


def _single(pid: str) -> bool:
    if pid not in _SINGLE:
        _SINGLE[pid] = R.single(STORE, pid)
    return _SINGLE[pid]


def _label(qid: str) -> str:
    ns = (STORE.entity(qid) or {}).get("names") or []
    return next((t for want in ("en", "mul") for lang, rank, t in ns if lang == want and rank == 0), None) or qid


def _said(v: dict) -> str:
    return v["said"] if "date" in v else _label(v["id"])


def _learned(lr) -> frozenset:
    """This turn's facts learned from the store's own source (Wikidata, live), as the world keys them."""
    out = set()
    for p in getattr(lr, "learned", None) or []:
        get = p.get if isinstance(p, dict) else (lambda k, p=p: getattr(p, k, None))
        if get("status") == "accepted" and str(get("source") or "").lower() == STORE_WORLD and get("fact"):
            out.add(" ".join(str(get("fact")).split()))
    return frozenset(out)


def check(loop, question: str, lr, rec: dict) -> bool:
    """True when the turn was refused here (``rec`` updated); False: the answer stands (the module doc's steps)."""
    from .place_relation import load, one
    trace = getattr(lr.result, "trace", None) or []
    h = trace[-1] if trace else None
    if STORE is None or h is None or h.triple is None:
        return False
    table, placed = load(), rec.get("id_read") or {}
    pid = placed.get("pid") or one(h.triple.rel, table)
    if not pid or not _single(pid):
        return False
    subject = h.triple.subj
    learned = _learned(lr)
    theirs = held(loop.world, subject, table, learned)
    mine = theirs.get(pid) or []
    items = [placed["qid"]] if placed.get("qid") else sorted(STORE.items(subject))
    cands = [(q, vals) for q in items if (vals := R.store_values(STORE, q, pid))]
    note = {"pid": pid, "subject": subject, "items": [q for q, _ in cands], "outcome": "nothing to compare",
            "learned from the store's source, set aside": sorted(learned)}
    rec["worlds_agree"] = note
    if not mine or not cands:
        return False
    what = "date" if "date" in cands[0][1][0] else "item"
    from ..worlds import wiki_loose_dates as LD           # order 0167: a marked loose date, met at its precision
    lm = LD.of_subject(_worlds(loop.world), subject) if LD.on() else {}
    kinds = {q: {v: LD.kind(lm[(pid, v)], vals) if (pid, v) in lm else R.kind(STORE, v, vals) for v, _w in mine}
             for q, vals in cands}
    bad = {q for q, ks in kinds.items() if any(k not in R.AGREE for k in ks.values())}
    note.update(kinds={q: ks for q, ks in kinds.items()}, outcome="agree")
    from . import worlds_agree_precision as P            # order 0169 (CB_DATE_PRECISION=1): never finer than the store
    if not bad:
        if P.on() and what == "date":
            P.say_at_store(rec, lr.result.answer, [s for _q, vals in cands for s in vals], note)
        return False
    facts = {p: [v for v, _w in theirs.get(p) or [] if (p, v) not in lm] for p in R.IDENT[what]}   # 0167 Q2: no
    # marked loose date is identity evidence
    doubts = {q: R.doubt(STORE, q, facts, what) for q, _ in cands}
    kept = [(q, vals) for q, vals in cands if doubts[q] != "in doubt"]
    note["doubt"] = doubts
    if len(cands) > 1 and kept and not bad & {q for q, _ in kept}:
        note["outcome"] = "agree once the namesakes in doubt are set aside"
        if P.on() and what == "date":
            P.say_at_store(rec, lr.result.answer, [s for _q, vals in kept for s in vals], note)
        return False
    one_item = kept[0] if len(kept) == 1 else None          # one item, not in doubt, whose values conflict
    if one_item:
        q, vals = one_item
        shown = [(v, w, kinds[q][v]) for v, w in mine if kinds[q][v] not in R.AGREE]
        shown += [(_said(s), STORE_WORLD, "the store's") for s in vals]
        reason, other = "worlds_disagree", []
    elif placed.get("qid"):                                  # 2c amended: placed by id, the store's side only
        shown, reason = [(_said(s), STORE_WORLD, "the store's") for s in cands[0][1]], "subject_in_doubt"
        other = sorted({w for _v, w in mine if w != STORE_WORLD})
    else:                                                    # 2c: the name-keyed world's values only
        shown, reason, other = [(v, w, None) for v, w in mine], "subject_in_doubt", [STORE_WORLD]
    note.update(outcome=reason, shown=[{"value": v, "world": w, "kind": k} for v, w, k in shown])
    hop, values = len(trace) - 1, [v for v, _w, _k in shown]
    why = "the worlds disagree on it" if one_item else "the name may not place the subject"
    refused = {"answer": lr.result.answer, "pid": pid, "verified_answers": values, "why": why}
    from cubbyllm.speech.turn_lang import of as guess_lang  # order 0173 (CB_TALK_ROUTE=1): the turn's characters; off, guess_lang
    from cubbyllm.speech.reply_lang import of                # order 0166 (CB_REPLY_LANG=1): the record's one `lang`
    from .worlds_agree_say import line                       # item 1b: the person sees it
    lang = of(rec, question) or guess_lang(question or "")
    if lm:                                                   # 0167: the wiki's loose value said with its mark
        note["loose"] = [lm[(pid, v)] for v, w, _k in shown if w != STORE_WORLD and (pid, v) in lm]
    rec.update(answer=None, verified=False, reason=reason, refused=refused,
               branches=[{"via": [{"hop": hop, "object": v}], "status": "verified", "answer": v} for v in values],
               reply=line(reason, [(LD.phrase(lm[(pid, v)], lang) if w != STORE_WORLD and (pid, v) in lm else v, w)
                                   for v, w, _k in shown], other, lang))
    return True


__all__ = ["FLAG", "STORE", "check", "held", "on"]
