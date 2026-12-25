"""Order 0146, item 3: an entity line's mentions whose QID is known, as character spans of 0109's own line.

``spans(ent, lang)`` builds the line exactly as ``entity_lines_0109.line`` does (the caller checks the two are equal)
and records every mention in it:

- **head**: the label that opens the line; the entity itself.
- **alias**: each name after ``aka``; the entity itself.
- **fact**: each value of a fact (``occupation: physicist, philosopher; ...``); the value's own item.
  ``entity_facts_0109.say_facts``'s rules: at most three a property, a name said once (its first item), a value
  with no label in the line's language (nor a ``mul`` one) left out, and ``instance of: human`` left out.

Kinds (``KINDS``): 0 head_en, 1 head_fr, 2 alias_en, 3 alias_fr, 4 fact_en, 5 fact_fr. ``doc_spans`` joins the two
lines as 0109's ``doc`` does (English, a newline, French), the French spans moved by the English line and its newline.

Wired: STANDALONE (``validation/builders/qfhrr_targets_0146.py``).
"""
from __future__ import annotations

import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[2]), str(pathlib.Path(__file__).resolve().parent)]
from cubbyllm.model.heads.qfhrr_codes import KINDS  # noqa: E402
import entity_facts_0109 as F  # noqa: E402
import entity_lines_0109 as L  # noqa: E402

__wiring__ = "STANDALONE"


def _facts(facts: list, lab: dict, lang: str) -> tuple[str, list[tuple[int, int, str]]]:
    i = 0 if lang == "en" else 1
    by: dict[int, list] = {}
    for pid, q in facts:
        if pid not in F.PROPS or (pid == 31 and q == F.HUMAN):
            continue
        t = lab.get(q)
        name = t and (t[i] or t[2])
        if name and name not in [n for n, _ in by.setdefault(pid, [])] and len(by[pid]) < F.PER_PROP:   # 0109's test
            by[pid].append((name.replace("\n", " "), q))
    text, out = "", []
    for p in F.ORDER:
        if not by.get(p):
            continue
        text += ("; " if text else "") + f"{F.PROPS[p][i]}: "
        for j, (name, q) in enumerate(by[p]):
            text += ", " if j else ""
            out.append((len(text), len(text) + len(name), q))
            text += name
    return text, out


def spans(ent: dict, lang: str) -> tuple[str | None, list[tuple[int, int, str, int]]]:
    """(the line, [(start, end, QID, kind)]) in ``lang``; (None, []) when the entity has no line there."""
    names = ent.get("names") or []
    lab = next((t for l, k, t in names if l == lang and k == 0), None) or \
        next((t for l, k, t in names if l == "mul" and k == 0), None)
    if not lab:
        return None, []
    side = 0 if lang == "en" else 1
    desc = next((t for l, k, t in names if l == lang and k == 2), None)
    aka = []
    for src in (lang, "mul"):
        for l, k, t in names:
            if l == src and k == 1 and t != lab and t not in aka:
                aka.append(t)
    qid = ent["id"]
    out = [(0, len(lab), qid, 0 + side)]
    text = f"{lab} — {desc}" if desc else lab
    if aka:
        text += " · aka "
        for j, a in enumerate(aka[:5]):
            text += ", " if j else ""
            out.append((len(text), len(text) + len(a), qid, 2 + side))
            text += a
    w = L.when(ent.get("times") or [])
    if w:
        text += " · " + w
    fx, fs = _facts(ent.get("facts") or [], L.LABELS, lang)
    if fx:
        text += " · "
        out += [(s + len(text), e + len(text), q, 4 + side) for s, e, q in fs]
        text += fx
    return text.replace("\n", " "), out


def doc_spans(ent: dict) -> tuple[str, list[tuple[int, int, str, int]]]:
    """0109's ``doc`` (the English line, a newline, the French line) and every mention in it."""
    en, se = spans(ent, "en")
    fr, sf = spans(ent, "fr")
    if en is None:
        return fr or "", sf
    if fr is None:
        return en, se
    return en + "\n" + fr, se + [(s + len(en) + 1, e + len(en) + 1, q, k) for s, e, q, k in sf]


__all__ = ["KINDS", "doc_spans", "spans"]
