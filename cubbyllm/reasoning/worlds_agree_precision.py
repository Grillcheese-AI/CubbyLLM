"""cubbyllm/reasoning/worlds_agree_precision.py -- order 0169 (``CB_DATE_PRECISION=1``), Cowork's ruling B (2026-12-27,
07:16): the worlds check (order 0163) meets two dates at the coarser of their precisions, and the answer is never said
finer than the store holds it.

- **The store's date** (`store_value`), at its own precision: a day, a month or a year as `say_time` says it (a Julian
  date as its year), with the literal's BC year read in the RDF dump's numbering (``-0271`` is 272 BC, year 0 is 1 BC:
  ruling C); a decade, a century or a millennium as `date_precision.said` says it ("the 12th century"), where
  `say_time` says nothing. Each with its literal, the precision of what is said, and ``answer``, the form an answer
  takes, as the fetch path says one under the flag ("1341-12", "272 BC", "the 12th century").
- **A date read with its precision** (`parts`), as a world writes it or as one is said, in either language: ``(year,
  precision, month, day)``, BC negative ("1108", "-0320", "16 April 1635", "272 av. J.-C.", "le XIIe siècle").
- **Two dates met** (`meet`): at the coarser of the two precisions, the same day, month, year, decade, century or
  millennium. Then ``same`` (the same precision), ``coarser`` (the world's is the coarser, as order 0163 reads one),
  ``finer`` (the world's lies inside the store's: they agree at the store's), else ``differ``. 1108 and "the 12th
  century" agree at the century. It ranks no source: both sides must agree.
- **What is said** (`say_at_store`): when the worlds agree and the walked answer is finer than every store date it
  meets, the answer becomes the store's ``answer``, the finest one it meets ("1108" is said "the 12th century"); the record
  keeps both in ``worlds_agree["said at the store's precision"]``. An answer at a store date's precision or coarser
  stands.

Off: nothing here runs, and the check is as order 0163 left it.

Wired: WIRED (``worlds_agree_rules.store_values`` and ``date_kind``, ``wiki_loose_dates.kind``, ``worlds_agree.check``
with the flag on).
"""
from __future__ import annotations

from ..sources import date_precision as D

__wiring__ = "WIRED"


def on() -> bool:
    return D.on()


def json_literal(literal: str) -> str:
    """The RDF dump's literal with its BC year in the JSON's numbering, the one `say_time` reads (``-0271`` ->
    ``-0272``, year 0 -> ``-0001``); an AD literal as it is."""
    m = D.LITERAL.match(str(literal or ""))
    if m is None:
        return literal
    y = D.signed(m, rdf=True)
    return literal if y > 0 else f"-{-y:04d}" + literal[m.end(2):]


def store_value(literal: str, node: dict | None) -> dict | None:
    from ..worlds.wd_store_values import say_time
    from .worlds_agree_rules import as_date
    try:
        p = int((node or {}).get("wikibase:timePrecision", ""))
    except ValueError:
        return None
    if p >= 9:
        said = say_time(json_literal(literal), node)
        got = as_date(said) if said else None
        if not got:
            return None
        y, mo, d = got
        iso = f"{-y} BC" if y < 0 else f"{y:04d}" + (f"-{mo:02d}" if mo else "") + (f"-{d:02d}" if mo and d else "")
        return {"date": got, "said": said, "answer": iso, "time": literal,
                "precision": 9 if mo is None else 10 if d is None else 11}
    said = D.said(literal, p, rdf=True)
    return {"date": None, "said": said, "answer": said, "time": literal, "precision": p} if said else None


def parts(value) -> tuple | None:
    from .worlds_agree_rules import as_date
    t = " ".join(str(value or "").split())
    got = as_date(t)
    if got:
        y, mo, d = got
        return y, 9 if mo is None else 10 if d is None else 11, mo, d
    r = D.read(t)
    return (r[0], r[1], None, None) if r and r[1] <= 9 else None


def key(pt: tuple, c: int) -> tuple:
    """A date at precision `c`: its day, month or year, else its decade, century or millennium, BC apart."""
    y, _p, mo, d = pt
    if c >= 9:
        return (y,) + ((mo,) if c >= 10 else ()) + ((d,) if c >= 11 else ())
    a = abs(y)
    return (y < 0, a // 10) if c == 8 else (y < 0, (a - 1) // (100 if c == 7 else 1000))


def meets(a: tuple, b: tuple) -> bool:
    c = min(a[1], b[1])
    return key(a, c) == key(b, c)


def meet(value, store: list) -> str:
    w = parts(value)
    out = []
    for s in store if w is not None else []:
        sp = parts(s.get("said"))
        if sp is not None:
            out.append("differ" if not meets(w, sp) else "same" if w[1] == sp[1] else "coarser" if w[1] < sp[1]
                       else "finer")
    return next((k for k in ("same", "coarser", "finer") if k in out), "differ")


def say_at_store(rec: dict, answer, vals: list, note: dict) -> None:
    """`vals`: the store dates of the items the answer was met with (those not set aside)."""
    a = parts(answer)
    best = None
    for s in vals if a is not None else []:
        sp = parts(s.get("said"))
        if sp is None or not meets(a, sp):
            continue
        if a[1] <= sp[1]:
            return                                       # at a store date's precision or coarser: the answer stands
        if best is None or sp[1] > best[0]:
            best = (sp[1], s.get("answer") or s["said"])
    if best is not None:
        note["said at the store's precision"] = {"walked": answer, "said": best[1]}
        rec["answer"] = best[1]


__all__ = ["json_literal", "meet", "meets", "on", "parts", "say_at_store", "store_value"]
