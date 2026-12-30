"""cubbyllm/reasoning/place_span.py -- what lies around a placed span: rules 6 and 7 (order 0156) and rules 2 and 3 (order
0158), read by `place_subject.place` under `CB_PLACE_SUBJECT=1` (off, nothing here runs). H-E15: the host places every
entity.

- **Rule 6, a name is tried whole** (`_whole`): a placed span is lengthened to the longest span holding it, up to 8
  words, that is a store label (module doc of `place_subject`).
- **Rule 3, a label is matched with its own end** (order 0158, Cowork's ruling on its count c): the lengthen step's
  candidate may also end with a period written right after its last word ("John Wolfe Jr.", "William P. Greene,
  Jr."), and with a bracketed part after a space, up to its closing bracket, nothing nested ("Jan Lauwryn Krafft
  (I)", "Tommy Sale (rugby league)"). Each candidate is still asked of the store, longest first; a span held inside a
  longer one is dropped. No list of abbreviations: the store says which ends are a label's. A period that can end
  the sentence (the question's end or a capitalised word follows it) is the label's only where the name without it is
  no label: "Tell me about Victor Hugo." is not "Victor Hugo." (another item's label).
- **Rule 7, a name word left beside a placed span stops the placement** (`_beside`, `_adjacent`): the front of a name.
- **Rule 2, nothing is left after the placed name** (order 0158, `_after`; narrowed by Cowork's ruling 9): a token
  shaped like a name's after a placed span stops the placement: a number or ordinal, a bracketed part, a capitalised
  word, an initial, or a second placed span ("Sir Hereward Wake" with ", 13th Bt." after it). A bracketed part right
  after the span is read first, whatever the relation mask reads in it (the mask reads the "I" of "(I)" as the
  relation at the question's end). The reach is read past a comma and ends at a plain lowercase word ("What did
  Victor Hugo write?", "Quand Victor Hugo est-il né ?" are placed as before), except a joint or an article that a
  capitalised word follows directly ("the Younger", "le Jeune"). The reach also ends at the sentence's end (".", "?"
  or "!" and a space, unless the period follows an initial): "Tell me about Marie Curie. Where was she born?" is placed
  as before. Punctuation is never a token. Known and left: a name's end written in lower case ("fils", "jr").

Wired: WIRED (`place_subject.place`, with `CB_PLACE_SUBJECT=1`).
"""
from __future__ import annotations

import re

from .place_subject import MAX_WORDS, OF, _cap, _frame, _span, is_relation

__wiring__ = "WIRED"

GAP = re.compile(r'[.,]?\s+|\.|\s*["“”«»]+\s*')            # read through between two words of a name (rule 6)
NEXT = re.compile(r'\s+|\s*["“”«»]+\s*')                     # directly beside (rule 7)
BRACKET = re.compile(r"\s+\([^()]*\)")                      # a bracketed part after a space, nothing nested (rules 2, 3)
WORD = re.compile(r"[\w'\-]+")
SENTENCE = re.compile(r"[.?!]\s")
JOINT = {"of", "de", "du", "des", "the", "la", "le", "van", "von", "da", "di", "del", "der"}   # as slots._CAP_RX


def _ends(question: str, y: int) -> list:
    """Rule 3: the ends a candidate whose last word ends at `y` may take, longest first: a period written right after
    it, then a bracketed part after a space; the bare end last."""
    out = [y]
    if question[y:y + 1] == ".":
        out.append(y + 1)
    m = BRACKET.match(question, out[-1])
    if m:
        out.append(m.end())
    return out[::-1]


def _ends_sentence(question: str, y: int) -> bool:
    """A period at `y - 1` that can end the sentence: the question's end or a capitalised word follows it."""
    rest = question[y:]
    return not rest.strip() or bool(re.match(r"\s+\S", rest)) and _cap(rest.split()[0])


def _whole(question: str, toks: list, span: tuple, own: set, bar: set, label) -> tuple:
    """Rules 6 and 3: a placed span lengthened to the longest span holding it that is a store label (none: as placed).
    A longer span starts and ends on a capitalised word and holds no word of the question's own relation (`own`), or
    it ends the question, whatever its case, and holds no word the table reads as a relation (`bar`: a lowercase span
    can't tell a name's first word from a relation's, "gouvernement de lituanie"). It never starts with a joint ("of
    Belgium" is a store label), and only " ", ". ", ", " or a nickname's quotes lie between two of its words. Its end
    may take a period or a bracketed part (rule 3); the placed span itself may too."""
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
            words, placed = set(range(i, j + 1)), (i, j) == (a, b)
            if not (placed or (_cap(toks[i][0]) and _cap(toks[j][0]) and not own & words)
                    or (j == n - 1 and not bar & words)):
                continue
            x, y0 = (toks[i][1] if i < a else s), (toks[j][2] if j > b else e)
            for y in _ends(question, y0):
                if y == y0 + 1 and _ends_sentence(question, y) and label(question[x:y0]):
                    continue                                # the sentence's period: the name without it is a label
                if not (placed and y == y0):
                    cands.append((-(j - i + len(WORD.findall(question[y0:y]))), i, -y, x, y))   # longest first
    for _n, _i, _y, x, y in sorted(cands):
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


def _after(question: str, toks: list, span: tuple, placed: list) -> str | None:
    """Rule 2: the token shaped like a name's left after a placed span, if there is one (module doc)."""
    _text, _s, e = span
    m = BRACKET.match(question, e)
    if m:
        return m.group(0).strip()
    k0 = next((k for k, t in enumerate(toks) if t[1] >= e), None)
    last = WORD.findall(question[:e])[-1:]
    if k0 is None or (SENTENCE.search(question[max(e - 1, 0):toks[k0][1]])          # the sentence's end, the span's
                      and not (last and len(last[0]) == 1 and last[0].isalpha())):  # own period too; not an initial's
        return None
    starts = {p[1] for p in placed if p[1] >= e}
    for k in range(k0, len(toks)):
        w, end = toks[k][0], toks[k][2]
        if (toks[k][1] in starts or w[:1].isdigit() or _cap(w)
                or (len(w) == 1 and w.isalpha() and question[end:end + 1] == ".")):   # an initial, whatever its case
            return w
        if not (w.lower() in JOINT and k + 1 < len(toks) and NEXT.fullmatch(question[end:toks[k + 1][1]])
                and _cap(toks[k + 1][0])):
            return None                                     # a plain lowercase word ends the reach
    return None
