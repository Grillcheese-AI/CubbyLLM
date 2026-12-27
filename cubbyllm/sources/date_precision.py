"""cubbyllm/sources/date_precision.py -- order 0169 (``CB_DATE_PRECISION=1``): a Wikidata time is said at the
precision its source holds, never finer. Wikidata writes a century, a decade or a year as a full literal ("+1101-01-01"
at ``timePrecision`` 7 is the 12th century); `wikidata_times.time_obj` said every precision of 9 or coarser as the
literal's year, and a month as the literal's day digits.

- **`said(ts, prec)`**, what `time_obj` returns with the flag on:
  - day (11 and finer) "1895-06-12"; month (10) "1341-12"; year (9) "1101" -- the answers' ISO forms, as they are;
  - decade (8) "the 680s"; century (7) "the 12th century"; millennium (6) "the 2nd millennium";
  - BC: "272 BC" (a year, a month or a day: the year, as `time_obj` says one), "the 270s BC", "the 3rd century BC",
    "the 1st millennium BC";
  - coarser than a millennium (5 and below), or no literal: None, so the statement is not said (both callers
    skip it);
  - ``rdf=True`` (the store's literal, read by id: order 0157): at year precision or finer the RDF dump's numbering,
    where year 0 is 1 BC and ``-0271`` is 272 BC (Cowork's ruling C, 2026-12-27 07:16); coarser, the store's digits
    are the live JSON's (`signed`). The live source's JSON writes 272 BC ``-0272``.
  The century and the millennium are counted as Wikidata counts them: the year 1101 is in the 12th century, 1800 in
  the 18th, 2000 in the 2nd millennium.
- **`fr(value)`**: the French of a said value -- « les années 680 », « le XIIe siècle », « le Ier siècle », « le IIe
  millénaire », « 272 av. J.-C. », « le IIIe siècle av. J.-C. »; a day, a month and a year as they are (ISO).
- **`read(value)`**: a said value in either language as ``(year, precision)``, the year signed (BC negative) and the
  first year of the span for a decade, a century or a millennium; None when it is not one of these forms. Then
  **`within(value, ts, prec)`**: how a said value stands to the store's literal at its precision -- ``"at"`` (the
  same span, at the store's precision), ``"coarser"`` (a wider span that holds it), ``"finer"`` (a narrower span
  than the store holds) or ``"outside"``; ``rdf=True`` reads the store's literal as `signed` does (the RDF dump's BC
  numbering at year precision or finer).

The literal is read as `time_obj` reads it (a leading minus is BC, the year as written). Off: nothing here is read,
and `time_obj` is as it was.

- **`in_french(rec)`**: a French record's answer in French (with 0166's ``CB_REPLY_LANG``, at its keep).
- **`json_literal(literal)`**: the store's literal with its BC year in the JSON's numbering, as the boot store's
  `say_time` reads it under the flag (Cowork, Q2, 07:34: ``-0271`` is 272 BC, and no year "0" is said).

Wired: WIRED (``wikidata_times.time_obj``, ``reply_lang.keep`` and ``wd_store_values.say_time`` with the flag on; ``read`` and ``within`` by order
0169's scorer and ``worlds_agree_precision``).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

ROMAN = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"),
         (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
DECADE = re.compile(r"^the (\d+)0s( BC)?$")
SPAN = re.compile(r"^the (\d+)(?:st|nd|rd|th) (century|millennium)( BC)?$")
FR_DECADE = re.compile(r"^les années (\d+)0( av\. J\.-C\.)?$")
FR_SPAN = re.compile(r"^le ([IVXLCDM]+)(?:er|e) (siècle|millénaire)( av\. J\.-C\.)?$")
YEAR = re.compile(r"^(\d{1,4})( BC| av\. J\.-C\.)?$")
ISO = re.compile(r"^(\d{4})-(\d{2})(?:-(\d{2}))?$")
LITERAL = re.compile(r"^([+-]?)(\d{1,12})-(\d{2})-(\d{2})")


def on() -> bool:
    return os.environ.get("CB_DATE_PRECISION") == "1"


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def roman(n: int) -> str:
    out = ""
    for v, s in ROMAN:
        while n >= v:
            out, n = out + s, n - v
    return out


def signed(m: re.Match, rdf: bool = False, prec: int = 11) -> int:
    """A parsed literal's year, BC negative. `rdf`: the store's literal, which at year precision or finer follows the
    RDF dump's numbering (XSD 1.1: year 0 is 1 BC, ``-0271`` is 272 BC); coarser, its digits are the JSON's (checked
    against the live items, 2026-12-27: one higher at 9, 10 and 11 in 25 of 25, the same digits at 6, 7 and 8 in 33 of
    33). Else the JSON's numbering, where ``-0272`` is 272 BC."""
    y = -int(m[2]) if m[1] == "-" else int(m[2])
    return y - 1 if rdf and prec >= 9 and y <= 0 else y


def json_literal(literal: str) -> str:
    """The store's literal at year precision or finer with its BC year in the JSON's numbering (``-0271`` ->
    ``-0272``, year 0 -> ``-0001``), signed as the JSON writes it; an AD literal as it is. (`say_time` says nothing
    coarser than a year, so it reads no coarser literal through this.)"""
    m = LITERAL.match(str(literal or ""))
    if m is None:
        return literal
    y = signed(m, rdf=True)
    return literal if y > 0 else f"-{-y:04d}" + literal[m.end(2):]


def said(ts: str, prec: int, rdf: bool = False) -> str | None:
    m = LITERAL.match(str(ts or ""))
    if m is None or prec < 6:                            # no literal, or coarser than a millennium: not said
        return None
    y = signed(m, rdf, prec)
    bc, year = (m[1] == "-", int(m[2])) if not rdf else (y < 0, abs(y))
    era = " BC" if bc else ""
    if prec >= 9:
        if bc:
            return f"{year} BC"
        return f"{year:04d}" if prec == 9 else f"{year:04d}-{m[3]}" if prec == 10 else f"{year:04d}-{m[3]}-{m[4]}"
    if prec == 8:
        return f"the {year // 10 * 10}s{era}"
    n = (year - 1) // (100 if prec == 7 else 1000) + 1
    return f"the {ordinal(n)} {'century' if prec == 7 else 'millennium'}{era}"


def fr(value: str) -> str:
    v = str(value)
    m = DECADE.match(v)
    if m:
        return f"les années {m[1]}0" + (" av. J.-C." if m[2] else "")
    m = SPAN.match(v)
    if m:
        n = int(m[1])
        return f"le {roman(n)}{'er' if n == 1 else 'e'} {'siècle' if m[2] == 'century' else 'millénaire'}" + \
            (" av. J.-C." if m[3] else "")
    m = YEAR.match(v)
    if m and m[2]:
        return f"{int(m[1])} av. J.-C."
    return v


def in_french(rec: dict) -> None:
    """A French record's certified answer said in French (Cowork's ruling A, 07:16: the record's language, 0166's
    ``CB_REPLY_LANG``): its reply when it has none, or the answer inside its reply. The answer field keeps the English
    form, the one the walk and the checks read. Off, or an answer with no French form of its own: nothing."""
    a = rec.get("answer")
    if not on() or not rec.get("verified") or not isinstance(a, str) or fr(a) == a:
        return
    r = rec.get("reply")
    if not r:
        rec["reply"] = fr(a)
    elif a in str(r):                                    # "av. J.-C." ends on its own dot: a line's is not doubled
        rec["reply"] = str(r).replace(a, fr(a)).replace("J.-C..", "J.-C.")


def _arabic(r: str) -> int:
    n, i = 0, 0
    for v, s in ROMAN:
        while r[i:i + len(s)] == s:
            n, i = n + v, i + len(s)
    return n if i == len(r) else 0


def read(value: str) -> tuple | None:
    v = " ".join(str(value or "").split())
    m = ISO.match(v)
    if m:
        return int(m[1]), 11 if m[3] else 10
    m = YEAR.match(v)
    if m:
        return (-int(m[1]) if m[2] else int(m[1])), 9
    m = DECADE.match(v) or FR_DECADE.match(v)
    if m:
        y = int(m[1]) * 10
        return (-y if m[2] else y), 8
    m = SPAN.match(v)
    n, unit, bc = (int(m[1]), m[2], m[3]) if m else (None, None, None)
    if not m and (m := FR_SPAN.match(v)):
        n, unit, bc = _arabic(m[1]), ("century" if m[2] == "siècle" else "millennium"), m[3]
    if n:
        size = 100 if unit == "century" else 1000
        first = (n - 1) * size + 1
        return (-first if bc else first), (7 if unit == "century" else 6)
    return None


def _span(year: int, prec: int) -> tuple:
    """The years a (year, precision) holds, BC as negative, a span counted on the year's absolute value."""
    a, sign = abs(year), (-1 if year < 0 else 1)
    if prec >= 9:
        lo = hi = a
    elif prec == 8:
        lo = a // 10 * 10
        hi = lo + 9
    else:
        size = 100 if prec == 7 else 1000
        lo = (a - 1) // size * size + 1
        hi = lo + size - 1
    return (sign * lo, sign * hi) if sign > 0 else (sign * hi, sign * lo)


def within(value: str, ts: str, prec: int, rdf: bool = False) -> str | None:
    """How the said `value` stands to the store's literal `ts` at precision `prec`; None when `value` is no date.
    `rdf`: the literal is the RDF dump's, which numbers BC years from 0 (``-0271`` is 272 BC); else the JSON's."""
    got = read(value)
    if got is None:
        return None
    y, p = got
    m = LITERAL.match(str(ts or ""))
    if m is None:
        return None
    sy = signed(m, rdf, prec)
    lo, hi = _span(sy, min(prec, 9))
    vlo, vhi = _span(y, min(p, 9))
    if p >= 10 and prec >= 10:                           # a month or a day against a month or a day: the digits
        body, sbody = value[:7 if p == 10 else 10], f"{m[2]:0>4}-{m[3]}-{m[4]}"[:7 if min(p, prec) == 10 else 10]
        if body[:len(sbody)] != sbody[:len(body)]:
            return "outside"
    if not (lo <= vlo and vhi <= hi) and not (vlo <= lo and hi <= vhi):
        return "outside"
    if p == min(prec, 11):
        return "at"
    return "finer" if p > prec else "coarser"
