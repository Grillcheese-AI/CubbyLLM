"""cubbyllm/reasoning/place_subject.py -- the subject is the whole name: the host places it before the seat seeds
anything (order 0153, `CB_PLACE_SUBJECT=1`; off, nothing here runs and the slot table is as before). H-E15: the
host places every entity.

Order 0150 read the served loop on 240 people's birth questions. The seat already takes its names from the host
(`slots.SlotEmitter` over `slots.NameIndex`). But the index placed the worlds' known names first, and they hold
common words ("elder", "walker", "joseph", even "date of birth"). The question's own capitalised run was then
dropped wherever it overlapped one. So "George Herbert Walker III" was offered to the seat as "Walker", and
"Southgate" was certified for a man born in St. Louis.

Placed here, with no list of epithets, titles or particles:
1. **The question's capitalised runs** (`NameIndex`'s own, frame words trimmed) are names, each kept whole. A run
   widens to the left over lowercase words when the store holds the longer span (a French label may start
   lowercase: "république de Venise"). Two runs joined by the words between them are one name when the store has
   that span as a label or alias ("Bosnia and Herzegovina").
2. **With no capitalised run** (a lowercase question), the spans of up to 8 words that neither start nor end with a
   frame word are looked up in the store, longest first. A hit ends the search inside it. At most `CAP` lookups.
3. **A relation's words are never a name:** a span the property table reads as a relation (its labels and aliases,
   English and French, with their inflections) is not offered; in the scan, a relation where a question puts one
   (before "of" / "de", or at the end) masks its words, so "birth" of "date of birth" is never looked up as a name.
4. **A word inside a placed name is never offered on its own.** When something is placed, only placed names are
   offered. When nothing is, the index's spans are, minus relation wordings and frame words, as before.
5. A placed span that names several items is resolved downstream, as now: the namesake ask-back (0147's ground).

Order 0156 (the same flag; Cowork's rulings on its counts), because 0154's read cut three names the store holds
whole: "Bradford How" lost "How" to the frame-word trim, "A. J. Cole III" lost "A" and became "J. Cole", another
person, and "A. Lee Bentley, III" lost "A" and "III":
6. **A name is tried whole.** Each span placed as above is lengthened to the longest span holding it, up to 8 words,
   that is a store label: one that starts and ends on a capitalised word, or ends the question, whatever its case (a
   question typed without capitals); a span holding the question's relation never counts (`_whole`). Lengthened,
   never replaced: a shorter label tried first would beat 0153's own widening ("Buenos Aires", the city, for "the
   capital of province de Buenos Aires").
7. **A name word left beside a placed span stops the placement.** A capitalised word directly beside it (a space or
   quotes between), other than a frame word that starts the question, or an initial before it (one letter and ". ",
   whatever its case), or another placed span directly beside it (a question typed without capitals: "doug mattis"
   and "ii"), means the name is longer than what was placed: nothing is placed, and the index is not offered either.
   When the asked person isn't in the store, trying the whole name can't help ("Q. Bradford How"); this does.

Order 0158 (the same flag; Cowork's rulings on its counts), because 0157's read left "(I)" of "Jan Lauwryn Krafft
(I)" and ", 13th Bt." after "Sir Hereward Wake", and the store's labels ending in "Jr." or a bracketed part were never
placed whole: **2. nothing is left after the placed name** (a token shaped like a name's: ruling 9), and **3. a label is matched with its own end**. Rules 2,
3, 6 and 7 are `place_span`'s. **3b. a placed name's words are not the question's grammar** (`unnamed`).

Order 0159 (the same flag, with `CB_STATEMENT_TIME=1` too: ruling 11; Cowork's ruling 2c), because 0158's "Où Pierre Karleskind est-il né ?" was placed as "Où
Pierre Karleskind" on all 10 such rows: **a run from the question's first word loses that word** when it is a frame word
the placement already reads (`_frame`) and the store holds no item by the whole run (`_ask_word_out`). Counted on the
eight spent sets before it was built (`validation/span_count_0159.py`): 10 runs, each then on the row's own item.
It runs only with the tier on (ruling 11): it serves the tier's inversion forms, and without them 0158's 430 lost
no "Où" but moved 9 refusals to other reasons (`reg0159_r0158_place_2026-12-25`).

`labels(text) -> bool`: the store's exact label-or-alias lookup, handed in by the server (`cubby_serve.build`: a
pipe to `wdstore serve` of its own). `cubbyllm` opens nothing. Without it (no store on disk), the runs are still
kept whole, and a lowercase name stays unplaced. `LAST` holds the last placement's cost for the bench.

Wired: WIRED (`slots.NameIndex.spans`, with `CB_PLACE_SUBJECT=1`; `cubby_serve.build.slot_index` hands `labels`;
`unnamed` by `question_forms.tense_of`).
"""
from __future__ import annotations

import os
import re
import time

__wiring__ = "WIRED"

CAP, MAX_WORDS = 24, 8
# frame words a name never starts or ends with: slots._CAP_STOP (English) and French question words
FRAME_FR = {"quel", "quelle", "quels", "quelles", "qui", "que", "quoi", "où", "quand", "comment", "combien", "est",
            "sont", "était", "étaient", "a", "ont", "été", "le", "la", "les", "l", "un", "une", "des", "de", "du", "d",
            "au", "aux", "en", "et", "ou", "à", "dans", "sur", "pour", "par", "avec", "ce", "cette", "ces"}
LAST: dict = {}
TOTAL = {"placements": 0, "calls": 0, "ms": 0.0}           # every placement this process made (a bench diffs it per turn)


def on() -> bool:
    return os.environ.get("CB_PLACE_SUBJECT") == "1"


def _frame() -> set:
    from .slots import _CAP_STOP
    return _CAP_STOP | FRAME_FR


_REL = None


def is_relation(text: str) -> bool:
    """The property table reads `text` as a relation's label or alias (English or French)."""
    global _REL
    if _REL is None:
        from cubbyllm.sources.wikidata_aliases import property_aliases
        _REL = property_aliases() or False
    return bool(_REL) and bool(_REL.relations(text))         # its inflections too ("born", "died")


def _toks(question: str) -> list:
    return [(m.group(0), m.start(), m.end()) for m in re.finditer(r"[\w'\-]+", question)]


OF = {"of", "de", "du", "des", "d"}                         # what follows a relation in a question: "the capital of"


def relation_mask(toks: list) -> set:
    """The token positions of the question's relation: the longest spans the property table reads as a relation
    where a question puts one, before "of" / "de" or at its end ("date of birth of ...", "... born?")."""
    out: set = set()
    for n in range(min(4, len(toks)), 0, -1):
        for i in range(len(toks) - n + 1):
            j = i + n
            if out.intersection(range(i, j)) or not (j == len(toks) or toks[j][0].lower() in OF):
                continue
            if is_relation(" ".join(t[0] for t in toks[i:j])):
                out.update(range(i, j))
    return out


def first_relation(toks: list) -> set:
    """The positions of the question's own relation: the leftmost span the property table reads as one, before "of" /
    "de" ("the capital of province de Buenos Aires" asks the capital; "province" is the name's)."""
    m = relation_mask(toks)
    out, k = set(), min(m) if m else None
    while k is not None and k in m:
        out.add(k); k += 1
    return out


def _cap(tok: str) -> bool:
    """A capitalised word: its first letter, or the first after an elided article ("l'Ancien", "d'Aigrefeuille")."""
    return tok[:1].isupper() or (len(tok) > 2 and tok[1] == "'" and tok[2:3].isupper())


def _span(toks: list, s: int, e: int) -> tuple:
    """The positions of the tokens a span runs over (its first and its last)."""
    a = next((k for k, t in enumerate(toks) if t[1] <= s < t[2]), None)
    return a, next((k for k, t in enumerate(toks) if t[1] < e <= t[2]), None)


def _widen(question: str, toks: list, masked: set, run: tuple, label) -> tuple:
    """A run widened over the words around it when the store holds the longer span: a French label may start or
    go on lowercase ("république de Venise", "Guinée équatoriale"), an English one end on one ("Han dynasty"), and
    an accented capital is not read as a run's start ("États-Unis"). Longest first; a frame word never starts or ends
    it, and the question's relation is never in it."""
    text, s, e = run
    a, b = _span(toks, s, e)
    if a is None or b is None:
        return run
    frame = _frame()
    cands = [(k, m) for k in range(max(0, b - MAX_WORDS + 1), a + 1) for m in range(b, min(len(toks), k + MAX_WORDS))
             if ((k, m) != (a, b) or toks[a][1] < s) and toks[k][0].lower() not in frame
             and toks[m][0].lower() not in frame and not masked.intersection(range(k, m + 1))]
    for k, m in sorted(cands, key=lambda c: (c[0] - c[1], c[0])):
        if label(question[toks[k][1]:toks[m][2]]):
            return (question[toks[k][1]:toks[m][2]], toks[k][1], toks[m][2])
    return run


def _ask_word_out(question: str, runs: list, label) -> list:
    """Order 0159's rule: the first run, when it starts the question with a frame word and the store has no item by
    the whole run, without that word ("Où Pierre Karleskind" -> "Pierre Karleskind"; "Le Corbusier" stays whole)."""
    if not runs or runs[0][1] != 0 or len(runs[0][0].split()) < 2:
        return runs
    text = runs[0][0]
    first = text.split()[0]
    if first.lower() not in _frame() or label(text):
        return runs
    rest = text[len(first):].lstrip()
    s = question.index(rest, len(first))
    return [(rest, s, s + len(rest))] + runs[1:]


def place(question: str, index_spans: list, labels=None) -> list:
    """[(text, start, end)] the slot table offers as names (module doc). Records its cost on `LAST`."""
    from .slots import NameIndex
    t0, calls = time.perf_counter(), [0]

    def label(text: str) -> bool:
        if labels is None or calls[0] >= CAP:
            return False
        calls[0] += 1
        return bool(labels(text))

    raw = NameIndex([]); raw.raw = True                  # the runs alone, as NameIndex reads them
    from . import first_ask
    if first_ask.on():                                   # order 0162: a possessive kept only on a label held whole
        raw.labels = label
    from . import statement_time                       # order 0159, ruling 11: rule c only with the tier's forms
    runs = _ask_word_out(question, raw.spans(question), label) if labels is not None and statement_time.on() \
        else raw.spans(question)
    placed: list = []
    how = "runs" if runs else "scan" if labels is not None else "none"
    toks = _toks(question)
    masked = relation_mask(toks)
    if runs:
        own = first_relation(toks)
        i = 0
        while i < len(runs):                                   # longest join first: runs i..j as one label
            for j in range(len(runs) - 1, i, -1):
                s, e = runs[i][1], runs[j][2]
                if len(question[s:e].split()) <= MAX_WORDS and label(question[s:e]):
                    placed.append((question[s:e], s, e)); i = j + 1
                    break
            else:
                placed.append(_widen(question, toks, own, runs[i], label)); i += 1
        placed = [p for p in placed if not is_relation(p[0])]          # a run that is the relation alone ("Capital")
    elif labels is not None:
        frame = _frame()
        cands = [(j - i, i, j) for i in range(len(toks)) for j in range(i + 1, min(len(toks), i + MAX_WORDS) + 1)
                 if toks[i][0].lower() not in frame and toks[j - 1][0].lower() not in frame
                 and not masked.intersection(range(i, j))]
        taken: list = []
        for _n, i, j in sorted(cands, key=lambda c: (-c[0], c[1])):
            s, e = toks[i][1], toks[j - 1][2]
            if any(a < e and s < b for a, b in taken) or is_relation(question[s:e]):
                continue
            if calls[0] >= CAP:
                break
            if label(question[s:e]):
                placed.append((question[s:e], s, e)); taken.append((s, e))
        for k, (text, s, e) in enumerate(placed):              # a name running into a relation read at the end
            tail = [t for t in toks if t[1] >= e]               # ("pieter brueghel le jeune": "jeune" is an alias)
            if tail and all(toks.index(t) in masked for t in tail[1:]) and toks.index(tail[-1]) in masked \
                    and label(question[s:tail[-1][2]]):
                placed[k] = (question[s:tail[-1][2]], s, tail[-1][2])
    from .place_span import _adjacent, _after, _bar, _beside, _whole
    if placed and labels is not None:                          # rules 6 and 3: each placed span lengthened to the whole name
        own, bar = first_relation(toks), _bar(toks, masked)
        longer = [_whole(question, toks, p, own, bar, label) for p in placed]
        how += "+whole" if longer != placed else ""
        placed = [p for p in dict.fromkeys(longer)            # once each (two runs 0153 widened to one span), and
                  if not any(q != p and q[1] <= p[1] and p[2] <= q[2] for q in longer)]   # none held in another
    stop = next(((p[0], w) for p in placed for w in [_beside(question, toks, p)] if w), None)   # rule 7
    stop = stop or _adjacent(question, placed)
    stop = stop or next(((p[0], w) for p in placed for w in [_after(question, toks, p, placed)] if w), None)  # rule 2
    if stop is not None:
        how, placed = f"{how}+stopped", []
    elif not placed:
        how += "+index"
        frame = _frame()
        placed = [x for x in index_spans if not is_relation(x[0]) and not all(w.lower() in frame for w in x[0].split())]
    LAST.clear()
    LAST.update(calls=calls[0], ms=round(1000 * (time.perf_counter() - t0), 1), capped=calls[0] >= CAP,
                placed=[p[0] for p in placed], how=how, question=question,    # the question: order 0157's turn check
                **({"stopped": list(stop)} if stop else {}))
    TOTAL["placements"] += 1
    TOTAL["calls"] += calls[0]
    TOTAL["ms"] += LAST["ms"]
    return sorted(placed, key=lambda p: p[1])


def unnamed(question: str) -> str:
    """Order 0158's 3b: the question with this turn's placed names taken out, for a reader of its form
    (`question_forms.tense_of`): a name's word is not the question's grammar ("Mattie Do" asks no present, "Will Or"
    no future). Only where the host placed the names on this question (`LAST`, its question this one or this one
    without its year phrase); with the flag off, before the placement, or on the index's spans, as asked."""
    if not on() or not question or not LAST.get("placed") or "+index" in LAST.get("how", ""):
        return question
    from .ask_words import strip_as_of
    if LAST.get("question") not in (question, strip_as_of(question)[0]):
        return question
    for name in sorted(LAST["placed"], key=len, reverse=True):
        question = question.replace(name, " ")
    return question


def uncut(tail: str, splits: list) -> list:
    """Order 0155 item 2e (Cowork's ruling 7): hop 0 never serves a split of the tail that cuts inside a name placed
    whole. 0153's rule 4 ("a word inside a placed name is never offered on its own"), carried from the seat to the
    walk. `planner.tail_splits` calls it, so the index's paraphrase tier, the hdc store's and `planner.accepts` (the
    search tier) all read the same splits.

    0152's spent set, with the stage: "Who is the head of state of Republic of Afghanistan?" was placed whole, and
    the tail "head of state of republic of afghanistan" was read as "head of state of republic" of "afghanistan".
    A fact of today's Afghanistan, learned on an earlier turn, was then said: a certified wrong. Here a split whose
    entity is a strict part of a placed name the tail ends with is dropped; the others are kept as they were.

    The names are the latest placement's (``LAST``). A turn that ran none keeps an earlier turn's, which can only
    matter where this tail ends with that same name, placed whole there."""
    from .planner import normalize
    t = normalize(tail)
    whole = [n for n in map(normalize, LAST.get("placed") or []) if " of " in n and t.endswith(" " + n)]
    if not whole:
        return splits
    return [(r, e) for r, e in splits if not any(e != n and n.endswith(" " + e) for n in whole)]


from .place_span import GAP, NEXT, _adjacent, _bar, _beside, _whole  # noqa: E402,F401  rules 6, 7 (moved, order 0158)
