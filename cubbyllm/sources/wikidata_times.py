"""cubbyllm/sources/wikidata_times.py -- a statement's time qualifiers (moved out of ``wikidata.py`` unchanged, to keep it
under 300 lines; no behaviour change).

Wired: WIRED (a base of ``wikidata.WikidataSource``; read by its ``facts``; ``time_obj`` also by
``reasoning.id_read``; with ``CB_DATE_PRECISION=1``, ``time_obj`` says ``date_precision.said``, order 0169).
"""
from __future__ import annotations

__wiring__ = "WIRED"


def time_obj(ts: str, prec: int, rdf: bool = False) -> str:
    """A time value as a fact says it: the day ("1895-06-12"), the year at year precision or coarser, and a negative
    year BEFORE the era -- "2560 BC", not "2560" (day precision on a BCE date is noise; the year is the claim). Moved
    out of ``WikidataSource.facts`` unchanged, so a statement read by id from the store (order 0157) says its date
    the way the live source does. Order 0169 (``CB_DATE_PRECISION=1``): said at the precision the source holds
    (`date_precision.said`: a decade, a century, a millennium, a month as such; coarser than a millennium, None and
    the statement is not said; `rdf`: the store's literal, in the RDF dump's BC numbering); off, as it was, `rdf`
    unread."""
    from . import date_precision
    if date_precision.on():
        return date_precision.said(ts, int(prec if prec is not None else 11), rdf)
    if ts.startswith("-"):
        return (ts[1:5].lstrip("0") or "0") + " BC"
    return ts[1:5] if prec <= 9 else ts[1:11]


class WikiTimes:
    # a statement's TIME qualifiers, dropped until 2026-09-14. 9-18% of statements carry one, and they
    # are the ones that matter: `position held` 2011-2019, `spouse` 1895-1906, `educated at` 1891-1893.
    # Without them the store cannot say WHEN a fact was true, so "who was governor in 2015" has two true
    # answers and no way to choose (the 'as of' residue of exp_r11 and the hdc emitter arm), and no fact
    # is datable, so "what happened in <year>" has nothing to read. The fact TEXT is untouched -- the
    # template, the gate, the walk and the VM see exactly what they saw -- and the time rides beside it
    # in `self.times`, the way provenance does.
    TIME_QUALIFIERS = {"P580": "start", "P582": "end", "P585": "point"}

    @staticmethod
    def _qual_times(st: dict) -> dict:
        out = {}
        for pid, slot in WikiTimes.TIME_QUALIFIERS.items():
            for q in (st.get("qualifiers") or {}).get(pid, []):
                v = (q.get("datavalue") or {}).get("value") or {}
                t = str(v.get("time") or "")
                if t[:1] in "+-" and len(t) >= 5:
                    # the SIGN is the era. Dropping it turns 2560 BC into 2560 AD -- 4,586 years of
                    # silent error (Nick, 2026-09-14, on the Great Pyramid). A BCE time keeps its minus.
                    out[slot] = ("-" if t.startswith("-") else "") + t[1:11]
        return out
