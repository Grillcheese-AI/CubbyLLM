"""cubbyllm/reasoning/statement_time.py -- what is current and what has ended, on the statements' own dates (order
0152, `CB_STATEMENT_TIME=1`; off, nothing here runs and every output is unchanged).

Order 0150 read the served loop on states' capitals, currencies and official languages. Three faults:
- **A current capital was said "at one point"** (23 of 34): the time rule hedges an undated value of a relation that
  changes, and a Wikidata statement still standing carries no date at all ("Brussels is the capital of Belgium").
- **An ended value was said in the present** (5 of 25): every one asked in French. The tense reader knew English
  auxiliaries only, so "Quelle est la monnaie de ..." asked no tense and the end date was never checked.
- **A dissolved state's values were said in the present** (9 of 25): the item's own end (its dissolution) was read by
  nothing, and its statements carry none.

The mechanism, with no list of relations, states or wordings:
1. **Read from a statement:** the source records each fact's rank beside its dates (`read`). The rank's presence
   says the statement was read with its qualifiers, so an absent end means the statement still stands (`standing`).
2. **Ended:** a statement with an end time has ended, and so has every statement of a subject that itself ended
   (`item_end`: a dissolution or an end time on the item). An end the source states as unknown is kept as "?".
3. **Current:** asked now, the walk keeps the standing values at the best rank (`pick`). When every value has ended,
   it keeps the one that ended last; a tie, or one value not read from a statement, orders nothing.
4. **An ended value is never said in the present** (`say_ended`): asked now, it is given in the past with its end
   ("Venetian lira was the currency of Republic of Venice until 1797."). An end the source does not date is not
   said: Cubby says that it ended and asks which time is meant.

Two same-worded statements (Belarus's three "Belarusian ruble"s, 1992-2000, 2000-2016 and since 2016) share one fact
text. The standing one keeps the text's dates (`merge`): the last-read one won before, and the present ruble was
refused as ended in 2000.

Order 0159 (the same flag; Cowork's rulings 2a and 2b), because "Où est né X ?" was refused as asked in the present
(0155's ten French births: the time check parsed the question with English forms and fell to "est"):
- **a question the restate took is read in its form's tense** (`form_tense`): "Où est né {S} ?" is filed under the
  past. The auxiliary is read only where no everyday form matched;
- **an event named as a noun asks no tense in French** (`noun_fr`), as "the <relation> of" in English: the article,
  one of the relation's own French wordings in the property table, and "de" ("la date de naissance de"). A state
  keeps its auxiliary ("Quelle est la monnaie de X ?" asks the present).

Wired: WIRED (`sources.wikidata.WikidataSource.facts`, `pipeline._walk`, `pipeline._latest_dated`,
`ask_memory.AskMemory._checked` and `_time_check`, `question_forms.tense_of` and `noun_tense`).
"""
from __future__ import annotations

import contextvars
import json
import os
import re
import time

__wiring__ = "WIRED"

# Asked now, set by `pipeline.answer` for the walk it runs: the tie-break reads it (the walk is not handed the question)
ASKED_NOW: contextvars.ContextVar[bool] = contextvars.ContextVar("statement_time_asked_now", default=False)
END_QUALIFIER, ITEM_ENDS = "P582", ("P576", "P582")       # end time; dissolved / abolished, and an end time on the item
# French auxiliaries, read after English ones. Order matters: "a été" (the past) before "est" (the present)
TENSE_FR = [(re.compile(r"\b(sera|seront)\b", re.I), "future"),
            (re.compile(r"\b(était|étaient|fut|furent|avait|avaient|a été|ont été)\b", re.I), "past"),
            (re.compile(r"\b(est|sont)\b", re.I), "present")]


def on() -> bool:
    return os.environ.get("CB_STATEMENT_TIME") == "1"


def tense_fr(question: str) -> str | None:
    for rx, tense in TENSE_FR:
        if rx.search(question or ""):
            return tense
    return None


def form_tense(loop, question: str) -> str | None:
    """Order 0159's 2a: the tense the everyday form the question matches is filed under (the restate's own match), for
    the time check; None off, with no everyday table, or where no form matched (the auxiliary is read then). Order
    0160: with CB_EVENT_WORDINGS=1 too, the tier off (a noun's filing, `event_wordings.NOUN`, asks no tense)."""
    from . import event_wordings
    ev = getattr(loop, "_everyday", None)
    if not (on() or event_wordings.on()) or ev is None:
        return None
    m = ev.parse(question or "")
    return m[2] if m else None


_FR_WORDS: dict | None = None


def noun_fr(question: str, relation: str) -> bool:
    """Order 0159's 2b: the question names the event as a noun in French, "<article> <wording> de", the wording one of
    the relation's own French ones in the property table (its label and aliases, normalized as the relation's
    placement reads them): "Quelle est la date de naissance de X ?". No wording is written here."""
    from .planner import normalize
    global _FR_WORDS
    if _FR_WORDS is None:
        from ..sources.wikidata_aliases import PROPERTY_TABLE
        d = json.loads(PROPERTY_TABLE.read_text(encoding="utf-8")) if PROPERTY_TABLE.exists() else {"properties": {}}
        out: dict = {}
        for prop in d["properties"].values():
            lab = prop.get("label") or {}
            fr = [lab.get("fr")] + list((prop.get("aliases") or {}).get("fr") or [])
            if lab.get("en"):
                out.setdefault(normalize(lab["en"]), set()).update(normalize(w) for w in fr if w)
        _FR_WORDS = out
    q = normalize(question or "")
    return any(w and re.search(rf"\b(?:le|la|les|l)\s+{re.escape(w)}\s+(?:de|du|des|d)\b", q)
               for w in _FR_WORDS.get(normalize(relation or ""), ()))


def _signed(ts: str, precision=None) -> str:
    """A Wikidata time ("+1797-05-12T00:00:00Z") as the source keeps it: a BCE time keeps its minus. Given its
    precision, written at it (order 0155's ruling 4): a year as "1797-00-00", a month as "1797-05-00", whatever digits
    the source wrote below it (it writes some year-only times as 1 January)."""
    return ("-" if ts.startswith("-") else "") + at_precision(ts[1:11], precision)


def at_precision(day: str, precision) -> str:
    """A "YYYY-MM-DD" end written at its precision: 9 (a year) or coarser "YYYY-00-00", 10 (a month) "YYYY-MM-00"."""
    if precision is None or not day[:4].isdigit():
        return day
    p = int(precision)
    return day[:4] + "-00-00" if p <= 9 else day[:7] + "-00" if p == 10 else day


def _end_precision(st: dict):
    """The precision of the statement's own end time (its end qualifier's), None when it gives none."""
    for q in (st.get("qualifiers") or {}).get(END_QUALIFIER, []):
        v = (q.get("datavalue") or {}).get("value") or {}
        if v.get("time"):
            return v.get("precision")
    return None


def item_end(claims: dict) -> str | None:
    """The item's own end, from its best statement on a dissolution or an end time: the date, "?" when the source
    says it ended at a time it does not know, None when the item holds no end."""
    for pid in ITEM_ENDS:
        sts = [s for s in claims.get(pid, []) if s.get("rank") != "deprecated"]
        sts = [s for s in sts if s.get("rank") == "preferred"] or sts
        for st in sts:
            snak = st.get("mainsnak") or {}
            if snak.get("snaktype") == "somevalue":
                return "?"
            v = (snak.get("datavalue") or {}).get("value") or {}
            t = str(v.get("time") or "")
            if t[:1] in "+-" and len(t) >= 5:
                return _signed(t, v.get("precision"))
    return None


def read(st: dict, when: dict, end_of_item: str | None) -> dict:
    """The statement's dates (`when`, its time qualifiers) with its rank, and the item's end when it has none of its
    own. An end qualifier stated as unknown is "?"."""
    out = dict(when, rank=st.get("rank") or "normal")
    if out.get("end") and out["end"] != "?":             # the end at its own precision (ruling 4)
        sign, day = ("-", out["end"][1:]) if out["end"].startswith("-") else ("", out["end"])
        out["end"] = sign + at_precision(day, _end_precision(st))
    if "end" not in out and any(q.get("snaktype") == "somevalue" for q in (st.get("qualifiers") or {}).get(END_QUALIFIER, [])):
        out["end"] = "?"
    if "end" not in out and end_of_item:
        out["end"], out["ended_with"] = end_of_item, "item"
    return out


def merge(old: dict | None, new: dict) -> dict:
    """Two statements behind one fact text: a standing one keeps the text (the later start between two); else the
    one that ended last."""
    if not old:
        return new
    if standing(old) != standing(new):
        return old if standing(old) else new
    key = (lambda w: str(w.get("start") or "")) if standing(new) else (lambda w: str(w.get("end") or ""))
    return new if key(new) > key(old) else old


def standing(when: dict | None) -> bool:
    """A fact read from a statement that has no end (step 1)."""
    return bool(when) and "rank" in when and not when.get("end")


def today() -> str:
    return time.strftime("%Y-%m-%d")


def ended(when: dict | None) -> bool:
    """A fact whose statement, or whose subject, has ended: its end is not after today, read at its own precision
    (order 0155's ruling 4): a year has ended in its own year, a month in its own month, a day on that day. So the
    end's first day is today or earlier ("2026-00-00": 1 January). An end stated as unknown ("?") has ended. Also the
    hop's tie-break's (`pipeline._latest_dated`): a value whose source gave only an end has ended, it is not undated
    (order 0147 (b), c018: Koror as Palau's capital carries an end and no start; folded in from `end_dates`, 0155)."""
    end = str((when or {}).get("end") or "")
    if not end:
        return False
    if end == "?" or end.startswith("-"):
        return True
    y, m, d = end[:4], end[5:7] or "00", end[8:10] or "00"
    return f"{y}-{m if m != '00' else '01'}-{d if d != '00' else '01'}" <= globals()["today"]()


def asked_now(question: str, tense: str | None, year) -> bool:
    """A question about now: the present, or no tense at all, and no year named."""
    return year is None and tense in (None, "present")


def _when(times, fact) -> dict:
    from cubbyllm.reasoning.planner import normalize
    return times.get(" ".join(str(fact).split())) or times.get(normalize(str(fact))) or {}


def pick(cands, times):
    """Step 3, for a hop with several values, asked now: the one current value at the best rank, else the one that
    ended last; None when that is not one value, or when a value was not read from a statement."""
    from cubbyllm.reasoning.planner import normalize
    if not (on() and ASKED_NOW.get() and times):
        return None
    ws = [(f, t, _when(times, f)) for f, t in cands]
    if not ws or not all("rank" in w for _f, _t, w in ws):
        return None
    now = [x for x in ws if standing(x[2])]
    if now:
        now = [x for x in now if x[2]["rank"] == "preferred"] or now
        return (now[0][0], now[0][1]) if len({normalize(t.obj) for _f, t, _w in now}) == 1 else None
    dated = [x for x in ws if x[2].get("end") not in (None, "", "?")]
    if len(dated) != len(ws):
        return None
    dated.sort(key=lambda x: str(x[2]["end"]), reverse=True)
    if len(dated) > 1 and dated[0][2]["end"] == dated[1][2]["end"]:
        return None
    return (dated[0][0], dated[0][1])


def year_said(end: str) -> str:
    y = end.lstrip("-")[:4].lstrip("0") or "0"
    return f"{y} BC" if end.startswith("-") else y


def past_reply(answer: str, rel: str, subj: str, end: str, lang: str = "en") -> str:
    if lang.startswith("fr"):
        return f"{answer} a été {rel} de {subj} jusqu'en {year_said(end)}."
    return f"{answer} was the {rel} of {subj} until {year_said(end)}."


def say_ended(loop, question: str, lr, rec: dict) -> bool:
    """Step 4, on the record: True when the answer's last fact has ended and the question asks about now (the
    record then says it in the past with its end, or asks which time is meant); False to leave the checks as they
    were. A contested value is left to them."""
    from cubbyllm.reasoning.planner import normalize
    from .ask_words import strip_as_of
    from .question_forms import tense_of
    h = lr.result.trace[-1] if lr.result.trace else None
    if not on() or h is None or h.triple is None:
        return False
    w = _when(getattr(loop.world, "times", None) or {}, h.fact)
    if not ended(w) or (normalize(h.triple.subj), normalize(h.triple.rel)) in getattr(loop, "contested", ()):
        return False
    if not asked_now(question, tense_of(question), strip_as_of(question)[1]):
        return False
    i = question.lower().find(h.triple.subj.lower())                # the subject as the asker wrote it
    subj = question[i:i + len(h.triple.subj)] if i >= 0 else h.triple.subj
    from ..speech.reply_lang import of                  # order 0166 (CB_REPLY_LANG=1): the record's one `lang`
    lang = of(rec, question) or ("fr" if tense_fr(question) and not re.search(r"\b(is|are|was|were|what|who|which)\b",
                                                                          question, re.I) else "en")
    rec["ended"] = {"end": w["end"], "with": w.get("ended_with", "statement")}
    if w["end"] == "?":
        ask = "Cela a pris fin. De quelle époque parlez-vous ?" if lang == "fr" else "That has ended. Which time do you mean?"
        rec.update(answer=None, verified=False, reason="ended_undated", reply=ask, clarify={"question": ask, "choices": []},
                   refused={"answer": lr.result.answer, "why": "asked now, it ended at a time the source does not give"})
        return True
    rec.update(tier="ended", reply=past_reply(str(rec["answer"]), h.triple.rel, subj, w["end"], lang))
    return True
