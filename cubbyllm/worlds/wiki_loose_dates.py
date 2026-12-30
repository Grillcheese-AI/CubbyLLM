"""cubbyllm/worlds/wiki_loose_dates.py -- order 0167 (``CB_WIKI_LOOSE_DATES=1``): a time value that 0164's rule rejects
is read once more, by a few loose forms only, at the precision it holds and with its mark; the reply says the mark.

- **It acts only where 0164's and 0163's flags are both on** (Cowork, 21:14, Q3): ``CB_WIKI_DATES`` and
  ``CB_WORLDS_AGREE=1``, so a loose date always meets the store before it is said.
- **The forms** (item 1). Anything else stays rejected, as in 0164; no list of values or subjects is written here.
  - A word glued to a full day: eight digits, or year, month and day joined by ``_`` ("Date18130119",
    "Date1213_1_18"). That day, if the calendar has it, at day precision. Four glued digits alone are not read.
  - A month's name glued to digits ("June111939"). Read only if exactly one split, into a day (1-2 digits) and a year
    (3-4 digits), is a calendar day. "May12004" splits two ways, so it is not read (Cowork, 21:14, Q4).
  - "c.", "ca." or "circa" with a year, or with a month and a year, with or without BC or BCE. That year or month,
    marked ``approximate``.
  - Alternatives (" or ") and ranges ("/"). The part every alternative shares (its month, or its year), marked
    ``uncertain``. An alternative written short takes the first one's leading parts ("1740-04-08/09", "1692/93"). If no
    year is shared, it is not read.
  - An uncertain last digit ("12 January 191?"). The decade, marked ``uncertain``.
- **What is loaded:** the triple, with the read date as its value ("1220", "-0320", "0892-07", "1813-01-19"; a
  decade as its first year, "1910"), so the walk and the checks read it as a date. The world keeps each read in
  ``loose``, ``{fact: {"written", "value", "precision", "mark", "pid"}}``; its ``hygiene`` counts them (``read_loose``).
- **Said** (item 2, `sentence`): with its mark, at its precision only. "Around 1220." / « Vers 1220. ». For an
  uncertain date, the shared part: "In April 1527." / « En avril 1527. », "In the 1910s." / « Dans les années 1910. ».
  The date itself is said as 0163's lines say a date (`worlds_agree_say.said`). A glued day has no mark and is said as
  any date.
- **Met with the store** (item 3, `kind`, from `worlds_agree.check`). A marked value agrees where a store date falls
  inside it at its precision; where the store is coarser, it agrees if the two match at the store's precision, as 0163
  reads a coarser date. Otherwise it is a disagreement, and both are shown, the wiki's with its mark. It is not
  identity evidence for the doubt test (Cowork, 21:14, Q2): the test treats it as not held.
- **Off** (the flag unset or not ``1``, or either other flag off): nothing is read, and the world is as 0164 left it.

Wired: WIRED (`wiki_dates.split_loose` and `wikikg.wiki_world` load it; `worlds_agree.check`, `AskMemory._checked`
and `claim_turn.verdict` read it).
"""
from __future__ import annotations

import calendar
import os
import re

__wiring__ = "WIRED"

FLAG = "CB_WIKI_LOOSE_DATES"
MONTHS = tuple(calendar.month_name[i] for i in range(1, 13))
_M = "|".join(MONTHS)
_GLUED_DAY = re.compile(r"^[A-Za-z]+(?:(\d{4})(\d{2})(\d{2})|(\d{1,4})_(\d{1,2})_(\d{1,2}))$")
_GLUED_MONTH = re.compile(rf"^({_M})(\d+)$")
_APPROX = re.compile(rf"^(?i:c\.|ca\.|circa)\s*(?:({_M}) )?(\d{{1,4}})\s*(BCE|BC)?$")
_UNCERTAIN = re.compile(rf"^(?:\d{{1,2}} )?(?:(?:{_M}) )?(\d{{1,3}})\?$")
_ALT_SAID = re.compile(rf"^({_M}) (\d{{1,2}}) or (\d{{1,2}}), (\d{{3,4}})$")
_PREFIX = re.compile(r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?$")
SAY = {"approximate": ("around {}", "vers {}"), "uncertain": ("in {}", "en {}")}


def on() -> bool:
    from ..reasoning import worlds_agree
    from . import wiki_dates
    return os.environ.get(FLAG) == "1" and wiki_dates.on() and worlds_agree.on()


def _iso(y: int, m: int | None = None, d: int | None = None) -> str:
    return ("-" if y < 0 else "") + f"{abs(y):04d}" + (f"-{m:02d}" if m else "") + (f"-{d:02d}" if m and d else "")


def _day(y: int, m: int, d: int) -> bool:
    return y >= 1 and 1 <= m <= 12 and 1 <= d <= calendar.monthrange(y, m)[1]


def _valid(prefix: str) -> bool:
    m = _PREFIX.match(prefix)
    if not m:
        return False
    y, mo, d = (int(x) if x else None for x in m.groups())
    return y >= 1 and (mo is None or 1 <= mo <= 12) and (d is None or _day(y, mo, d))


def _alternatives(s: str) -> list | None:
    m = _ALT_SAID.match(s)
    if m:
        mo = MONTHS.index(m.group(1)) + 1
        return [_iso(int(m.group(4)), mo, int(d)) for d in (m.group(2), m.group(3))]
    bits = [b.strip() for b in re.split(r" or |/", s)]
    if len(bits) < 2 or not _valid(bits[0]):
        return None
    first, out = bits[0], [bits[0]]
    for b in bits[1:]:
        if re.fullmatch(r"\d{2}", b):                    # written short: the first one's leading parts
            b = first[:len(first) - 2] + b if "-" in first else first[:2] + b
        if not _valid(b):
            return None
        out.append(b)
    return out


def _shared(parts: list) -> str | None:
    common = parts[0].split("-")
    for p in parts[1:]:
        q, n = p.split("-"), 0
        while n < min(len(common), len(q)) and common[n] == q[n]:
            n += 1
        common = common[:n]
    return "-".join(common) or None


def read(value) -> dict | None:
    """The loose read of a value 0164's reader rejects: {"value", "precision", "mark"}, or None (the module doc)."""
    s = " ".join(str(value or "").split())
    m = _GLUED_DAY.match(s)
    if m:
        y, mo, d = (int(x) for x in (m.groups()[:3] if m.group(1) else m.groups()[3:]))
        return {"value": _iso(y, mo, d), "precision": "day", "mark": None} if _day(y, mo, d) else None
    m = _GLUED_MONTH.match(s)
    if m:
        mo, digits = MONTHS.index(m.group(1)) + 1, m.group(2)
        ok = [(int(digits[i:]), int(digits[:i])) for i in (1, 2) if len(digits) - i in (3, 4)]
        ok = [(y, d) for y, d in ok if _day(y, mo, d)]
        return {"value": _iso(ok[0][0], mo, ok[0][1]), "precision": "day", "mark": None} if len(ok) == 1 else None
    m = _APPROX.match(s)
    if m:
        y = int(m.group(2)) * (-1 if m.group(3) else 1)
        mo = MONTHS.index(m.group(1)) + 1 if m.group(1) else None
        return {"value": _iso(y, mo), "precision": "month" if mo else "year", "mark": "approximate"} if y else None
    m = _UNCERTAIN.match(s)
    if m:
        y = int(m.group(1)) * 10
        return {"value": _iso(y), "precision": "decade", "mark": "uncertain"} if y else None
    parts = _alternatives(s) if (" or " in s or "/" in s) else None
    shared = _shared(parts) if parts else None
    if not shared:
        return None
    precision = ("year", "month", "day")[shared.count("-")]
    return {"value": shared, "precision": precision, "mark": None if precision == "day" else "uncertain"}


def table(reads: list) -> dict:
    """The world's ``loose``: each read keyed by the fact its triple is loaded as (its forward reading)."""
    from .wikikg_relations import facts_for
    out = {}
    for x in reads:
        facts = facts_for(*x["triple"], inverse=False)
        if facts:
            out[" ".join(facts[0].split())] = {k: x[k] for k in ("written", "value", "precision", "mark", "pid")}
    return out


def entry(world, fact) -> dict | None:
    """The read behind `fact` in the world, or in a ``Stores``'s first world or others; None: no loose date."""
    key, d = " ".join(str(fact).split()), (vars(world) if hasattr(world, "__dict__") else {})
    for w in (world, d.get("primary"), *d.get("others", ())):
        t = getattr(w, "loose", None)
        if isinstance(t, dict) and key in t:
            return t[key]
    return None


def of_subject(worlds, subject: str) -> dict:
    """{(pid, value): read} of the marked loose dates the name-keyed worlds hold about `subject` (`worlds_agree`)."""
    out = {}
    for w in worlds:
        t = getattr(w, "loose", None)
        for fact, _t in (w.index.about(subject) if isinstance(t, dict) and t else ()):
            e = t.get(" ".join(str(fact).split()))
            if e and e.get("mark"):
                out[(e["pid"], e["value"])] = e
    return out


def kind(e: dict, vals: list) -> str:
    """Item 3: "same" where a store date ({"date": (y, m, d)}) falls inside the read at its precision, or, the store
    coarser, matches at the store's; else "differ"."""
    from ..reasoning.worlds_agree_rules import AGREE, as_date
    from ..reasoning import worlds_agree_precision as P  # order 0169 (CB_DATE_PRECISION=1): met at the coarser
    if P.on():                                           # precision, a decade as such, the store's at its own
        y = as_date(e["value"])[0]
        v = (f"the {abs(y) // 10 * 10}s" + (" BC" if y < 0 else "")) if e["precision"] == "decade" else e["value"]
        return "same" if P.meet(v, vals) in AGREE else "differ"
    y, m, d = as_date(e["value"])
    mine = (y // 10,) if e["precision"] == "decade" else tuple(x for x in (y, m, d) if x is not None)
    for v in vals:
        sy, sm, sd = v["date"]
        theirs = (sy // 10,) if e["precision"] == "decade" else tuple(x for x in (sy, sm, sd) if x is not None)
        n = min(len(mine), len(theirs))
        if mine[:n] == theirs[:n]:
            return "same"
    return "differ"


def phrase(e: dict, lang: str | None) -> str:
    """The read said with its mark, in the line's language ("around 1220", « en avril 1527 »)."""
    from ..reasoning.worlds_agree_say import said
    fr = lang == "fr"
    date = said(e["value"], "fr" if fr else "en")
    if e["precision"] == "decade":
        return f"dans les années {date}" if fr else (date.replace(" BC", "s BC") if " BC" in date else f"in the {date}s")
    return SAY[e["mark"]][fr].format(date)


def sentence(e: dict, lang: str | None) -> str:
    p = phrase(e, lang)
    p = p[:1].upper() + p[1:]
    return p if p.endswith(".") else p + "."


def say(world, h, rec: dict, lang: str | None, question: str | None = None) -> bool:
    """`AskMemory._checked`: a walked answer whose last fact is a loose date carries its read on the record; a marked
    one is said with its mark (True: the reply is set), in the record's `lang` (0166), else the question's own, as
    0163's lines fall back (with 0166's flag off a French question had its mark said in English)."""
    e = entry(world, h.fact) if h is not None and on() else None
    if e is None:
        return False
    rec["loose_date"] = dict(e)
    if not e.get("mark"):
        return False
    if lang is None:
        from ..speech.turn_lang import of as guess_lang  # order 0173 (CB_TALK_ROUTE=1): the turn's characters; off, guess_lang
        lang = guess_lang(question or "")
    rec.update(tier="loose_date", reply=sentence(e, lang))
    return True


__all__ = ["FLAG", "entry", "kind", "of_subject", "on", "phrase", "read", "say", "sentence", "table"]
