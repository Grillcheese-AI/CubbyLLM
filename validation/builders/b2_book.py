"""b2_book -- order 0095: a B2 grammar-and-vocabulary book's exercises and its answer key, read line by line from the
text a PDF conversion left (ligatures and spacing normalized). No item text is kept in the repository: this module
reads a file the caller names and returns structures; ``build_b2_test.py`` writes them beside the source.

``lines(text)``: the normalized non-empty lines. ``book(lines)``: ``{section: {letter: {"task", "box", "body", "items":
{n: text}}}}`` -- a section is "Unit N", "Review N" or "Progress Test N"; an exercise starts at the next letter in order
whose task opens with an instruction verb; its items are numbered on from the first (1, or a review's 31) in order (a
line that does not continue the count is part of the item before); a word box is the "•"-separated lines between the task and item 1; the body
is the other lines before item 1 (a passage whose gaps are numbered "(1) ___": its items, when any, are the options).
``key(lines)``: ``{section: {letter: {n: answer}}}`` from the answer key's pages (one answer a line, or "1. B, 2. C,
..." lists wrapped over lines). ``area(lines)``: each unit's heading (its grammar or vocabulary area).

Wired: STANDALONE (order 0095's builder: ``build_b2_test.py``).
"""
from __future__ import annotations

import re

__wiring__ = "STANDALONE"

LIGATURES = (("ﬁ", "fi"), ("ﬀ", "ff"), ("ﬂ", "fl"), ("ﬃ", "ffi"), ("ﬄ", "ffl"),
             ("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'))
HEAD = re.compile(r"^(?:Unit (\d+)\. (Grammar|Vocabulary)|Units \d+ and \d+\. (Review \d+)|Units [\d-]+\. (Progress Test \d+))$")
TASK = re.compile(r"^(Circle|Complete|Write|Choose|Match|Rewrite|Find|Use|Each|Underline|Fill|Put|Read|Decide|If|"
                  r"The word|One|Some|Tick|Answer|Look|Correct|Cross|Replace|Make|Water|For|Form|Think|Say|Add|Join|Order)\b")
EX = re.compile(r"^([A-N])\. (.+)")
ITEM = re.compile(r"^(\d{1,2})(\.)?(?: (.*)|$)")       # "12. text"; "12 text" (no point) only when it continues the count
KEY_SEC = re.compile(r"^(Unit \d+|Review \d+|Progress Test \d+)$")


def lines(text: str) -> list[str]:
    for a, b in LIGATURES:
        text = text.replace(a, b)
    return [x for x in (re.sub(r"\s+", " ", l).strip() for l in text.splitlines()) if x]


def _span(L: list[str]) -> tuple[int, int, int]:
    """(the first unit's line, the end of the exercises, the answer key's first line)."""
    start = next(i for i, l in enumerate(L) if l == "Unit 1. Grammar")
    ak = max(i for i, l in enumerate(L) if l == "ANSWER KEY")
    end = next((i for i, l in enumerate(L) if l == "Irregular verbs" and i > start), ak)
    return start, min(end, ak), ak


def book(L: list[str]) -> dict:
    start, end, _ak = _span(L)
    out: dict = {}
    sec = ex = None
    item = None
    open_box = False
    for l in L[start:end]:
        was_open, open_box = open_box, l.endswith("•")
        h = HEAD.match(l)
        if h:
            sec = f"Unit {h.group(1)}" if h.group(1) else (h.group(3) or h.group(4))
            out.setdefault(sec, {})
            ex = item = None
            continue
        if sec is None:
            continue
        m = EX.match(l)
        want = chr(ord(ex) + 1) if ex else "A"
        if m and m.group(1) == want and TASK.match(m.group(2)):
            ex, item = want, None
            out[sec][ex] = {"task": m.group(2), "box": [], "body": [], "items": {}}
            continue
        if ex is None:
            continue
        d = out[sec][ex]
        m = ITEM.match(l)
        k = int(m.group(1)) if m else None
        if m and (k == (item or 0) + 1 or (item is None and m.group(2) and m.group(3))):   # a review counts on
            item = k
            d["items"][item] = m.group(3) or ""
        elif item is not None:
            d["items"][item] += " " + l
        elif "•" in l or was_open:              # the word box (a line ending in "•" goes on), before item 1
            d["box"] += [w for w in (re.sub(r"[»«]", "", x).strip() for x in l.split("•")) if w]
        elif not d["box"] and not d["body"] and l[:1].islower():   # the task's own second line
            d["task"] += " " + l
        else:                                        # a passage, before its options (if any)
            d["body"].append(l)
    return out


def _answers(text: str) -> dict:
    """{n: answer} from an exercise's key, joined: numbers 1, 2, 3 ... in order, each up to the next."""
    out = {}
    pos = [m for m in re.finditer(r"(?:^|(?<=[\s,]))(\d{1,2})\.(?:\s|$)", text)]
    n = int(pos[0].group(1)) if pos else 1           # a review's numbers go on from the one before (31, 32, ...)
    seq = []
    for m in pos:                                    # keep only the numbers that continue the count
        if int(m.group(1)) == n:
            seq.append(m)
            n += 1
    for a, b in zip(seq, seq[1:] + [None]):
        ans = text[a.end():b.start() if b else len(text)].strip().rstrip(",").strip()
        out[int(a.group(1))] = ans
    return out


def key(L: list[str]) -> dict:
    _s, _e, ak = _span(L)
    out: dict = {}
    sec = ex = None
    buf: dict = {}
    toc = True
    for i in range(ak + 1, len(L)):
        l = L[i]
        if KEY_SEC.match(l):
            if toc and i + 1 < len(L) and re.match(r"^[A-N]$", L[i + 1]):
                toc = False                          # the key's own contents (letters in a list) are over
            if not toc:
                sec, ex = l, None
                out.setdefault(sec, {})
            continue
        if toc or sec is None:
            continue
        if re.match(r"^[A-N]$", l) and not re.search(r"\d\.$", buf.get((sec, ex), "")):   # "10." then "A": an answer
            ex = l
            buf[(sec, ex)] = ""
            continue
        if ex is not None:
            buf[(sec, ex)] += " " + l
    for (s, e), text in buf.items():
        out[s][e] = _answers(text.strip())
    return out


def area(L: list[str]) -> dict:
    """{"Unit N": its heading} from the contents ("Unit 1. Grammar Present time: ...")."""
    out = {}
    for l in L[:_span(L)[0]]:
        m = re.match(r"^Unit (\d+)\. (Grammar|Vocabulary) (.+)$", l)
        if m:
            out.setdefault(f"Unit {m.group(1)}", f"{m.group(2)}: {m.group(3)}")
    return out
