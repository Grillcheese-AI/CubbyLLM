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

`labels(text) -> bool`: the store's exact label-or-alias lookup, handed in by the server (`cubby_serve.build`: a
pipe to `wdstore serve` of its own). `cubbyllm` opens nothing. Without it (no store on disk), the runs are still
kept whole, and a lowercase name stays unplaced. `LAST` holds the last placement's cost for the bench.

Wired: WIRED (`slots.NameIndex.spans`, with `CB_PLACE_SUBJECT=1`; `cubby_serve.build.slot_index` hands `labels`).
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


GAP = re.compile(r'[.,]?\s+|\.|\s*["“”«»]+\s*')            # read through between two words of a name (rule 6)
NEXT = re.compile(r'\s+|\s*["“”«»]+\s*')                     # directly beside (rule 7)


def _cap(tok: str) -> bool:
    """A capitalised word: its first letter, or the first after an elided article ("l'Ancien", "d'Aigrefeuille")."""
    return tok[:1].isupper() or (len(tok) > 2 and tok[1] == "'" and tok[2:3].isupper())


def _span(toks: list, s: int, e: int) -> tuple:
    """The positions of the tokens a span runs over (its first and its last)."""
    a = next((k for k, t in enumerate(toks) if t[1] <= s < t[2]), None)
    return a, next((k for k, t in enumerate(toks) if t[1] < e <= t[2]), None)


def _whole(question: str, toks: list, span: tuple, own: set, bar: set, label) -> tuple:
    """Rule 6: a placed span lengthened to the longest span holding it that is a store label (none: as placed). A
    longer span starts and ends on a capitalised word and holds no word of the question's own relation (`own`), or it
    ends the question, whatever its case, and holds no word the table reads as a relation (`bar`: a lowercase span
    can't tell a name's first word from a relation's, "gouvernement de lituanie"). It never starts with a joint
    ("of Belgium" is a store label), and only " ", ". ", ", " or a nickname's quotes lie between two of its words."""
    text, s, e = span
    a, b = _span(toks, s, e)
    if a is None or b is None:
        return span
    n, cands = len(toks), []
    for i in range(max(0, b - MAX_WORDS + 1), a + 1):
        gaps = (question[toks[k - 1][2]:toks[k][1]] for k in range(i + 1, a + 1))
        if toks[i][0].lower() in OF or not all(GAP.fullmatch(g) for g in gaps):
            continue
        for j in range(b, min(n, i + MAX_WORDS)):
            if j > b and not GAP.fullmatch(question[toks[j - 1][2]:toks[j][1]]):
                break
            if (i, j) == (a, b):
                continue
            words = set(range(i, j + 1))
            if (_cap(toks[i][0]) and _cap(toks[j][0]) and not own & words) or (j == n - 1 and not bar & words):
                cands.append((j - i, i, j))
    for _n, i, j in sorted(cands, key=lambda c: (-c[0], c[1])):
        x, y = (toks[i][1] if i < a else s), (toks[j][2] if j > b else e)
        if not is_relation(question[x:y]) and label(question[x:y]):
            return (question[x:y], x, y)
    return span


def _bar(toks: list, masked: set) -> set:
    """The relation mask, less a masked run that ends the question: the mask reads a name's last word as a relation
    there ("i" of "charles i", "jeune" of "le jeune")."""
    out, k = set(masked), len(toks) - 1
    while k in out:
        out.discard(k); k -= 1
    return out


def _beside(question: str, toks: list, span: tuple) -> str | None:
    """Rule 7: the name word directly beside a placed span, if there is one."""
    _text, s, e = span
    a, b = _span(toks, s, e)
    if a is None or b is None:
        return None
    frame = _frame()
    if a > 0 and s == toks[a][1]:                           # (a span that starts inside a word, after "d'", has none)
        w, gap = toks[a - 1][0], question[toks[a - 1][2]:s]
        if len(w) == 1 and w.isalpha() and GAP.fullmatch(gap) and gap.startswith("."):
            return w                                        # an initial, whatever its case ("n. alice hirose")
        if NEXT.fullmatch(gap) and _cap(w) and not (a - 1 == 0 and w.lower() in frame):
            return w
    if b + 1 < len(toks) and NEXT.fullmatch(question[e:toks[b + 1][1]]) and _cap(toks[b + 1][0]):
        return toks[b + 1][0]
    return None


def _adjacent(question: str, placed: list) -> tuple | None:
    """Rule 7 in a question typed without capitals: two placed spans with only a space (or quotes) between."""
    ps = sorted(placed, key=lambda p: p[1])
    return next(((p[0], q[0]) for p, q in zip(ps, ps[1:]) if NEXT.fullmatch(question[p[2]:q[1]])), None)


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
    runs = raw.spans(question)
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
    if placed and labels is not None:                          # rule 6: each placed span lengthened to the whole name
        own, bar = first_relation(toks), _bar(toks, masked)
        longer = [_whole(question, toks, p, own, bar, label) for p in placed]
        how += "+whole" if longer != placed else ""
        placed = [p for p in dict.fromkeys(longer)            # once each (two runs 0153 widened to one span), and
                  if not any(q != p and q[1] <= p[1] and p[2] <= q[2] for q in longer)]   # none held in another
    stop = next(((p[0], w) for p in placed for w in [_beside(question, toks, p)] if w), None)   # rule 7
    stop = stop or _adjacent(question, placed)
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
