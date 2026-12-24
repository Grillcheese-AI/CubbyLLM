"""cubbyllm/sources/wikidata_times.py -- a statement's time qualifiers (moved out of ``wikidata.py`` unchanged, to keep it
under 300 lines; no behaviour change).

Wired: WIRED (a base of ``wikidata.WikidataSource``; read by its ``facts``).
"""
from __future__ import annotations

__wiring__ = "WIRED"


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
