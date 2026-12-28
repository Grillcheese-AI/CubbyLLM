"""cubbyllm/reasoning/web_report_answer.py -- order 0093's answer (``CB_WEB_REPORT=1``): what the web reports, as of
the day of the read, from the claims two independent sites state; and, when none is kept, that it could not confirm.

- ``before(loop, question, t0)``: the route before the plan (``web_route.route``); ``after(loop, question, rec)``:
  after a "tell me about" whose plan was refused with no relation the stores hold. Either returns the report's record,
  or None (today's path). Both need the web on (``loop.web``); off, today's path.
- **The answer:** the kept claims' sentences to the talk seat as its facts block; its reply framed "As of <day>,
  reports say ..." and held by three guards: every name and number in it is in the claims (``grounded_prose``), no
  site or outlet is named, and no run of 8 words comes from any page (``longest_run``). A reply that fails, or no
  seat: the claims said in Cubby's own frame ("at least two independent reports mention SpaceX and the FCC, with
  1,000,000"). Nothing kept: "could not confirm", no claim from a single site.
- **Nothing is learned:** the record carries the read (every page, the kept and held claims, the calls); no fact goes
  to the store (news is read again when asked again, after the cache's day); the sleep cycle skips the record.

Wired: WIRED (``AskLoop._ask``, the flag on).
"""
from __future__ import annotations

import datetime
import os
import re
import time

from . import web_route

__wiring__ = "WIRED"

MAX_RUN = 7                                                   # no run of 8 words from a page
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre",
        "décembre")
SAY = {"en": {"frame": "As of {d}, reports say {r}",
              "own": "As of {d}, at least two independent reports mention {n}",
              "with": ", with {x}", "none": "I looked this up, but I couldn't confirm anything about it from two "
                                            "independent sources, so I won't pass on what only one site says.",
              "nothing": "I looked this up, but I found nothing about it that I can confirm."},
       "fr": {"frame": "Au {d}, les sources rapportent que {r}",
              "own": "Au {d}, au moins deux sources indépendantes mentionnent {n}",
              "with": ", avec {x}", "none": "J'ai cherché, mais je n'ai rien pu confirmer par deux sources "
                                           "indépendantes ; je ne répète pas ce qu'un seul site dit.",
              "nothing": "J'ai cherché, mais je n'ai rien trouvé que je puisse confirmer."}}


def day_said(d: datetime.date, lang: str = "en") -> str:
    return f"{d.day} {MOIS[d.month - 1]}" if lang == "fr" else f"{MONTHS[d.month - 1]} {d.day}"


def _search(ws):
    """The web source's backend, through its cache: one search, recent results asked for on a recency cue."""
    def search(q, recent):
        def make():
            ws.calls["search"] += 1
            try:
                hits = ws.backend.search(q, ws.results, recent=True) if recent else ws.backend.search(q, ws.results)
            except TypeError:                                 # a backend that cannot ask for recent results
                hits = ws.backend.search(q, ws.results)
            if hits is not None:
                ws._archive(q, hits)
            return None if hits is None else [h.__dict__ for h in hits]
        from cubbyllm.sources.web_search import Hit
        got = ws._cached(f"search_{ws.backend.name}", f"{q}|{ws.results}" + ("|recent" if recent else ""), make)
        return [Hit(**h) for h in (got or [])]
    return search


def shown(name: str, sentence: str) -> str:
    """A folded name as the sentence writes it."""
    m = re.search(r"\b" + r"\W+".join(map(re.escape, name.split())) + r"\b", sentence, re.I)
    return m.group(0) if m else name.title()


def number_said(x: str, lang: str = "en") -> str:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", x):
        d = datetime.date.fromisoformat(x)
        return f"{day_said(d, lang)} {d.year}" if lang == "fr" else f"{day_said(d)}, {d.year}"
    if re.fullmatch(r"\d+", x) and len(x) > 4:
        return f"{int(x):,}".replace(",", " " if lang == "fr" else ",")
    return x


def own_words(claim: dict, d: str, lang: str) -> str:
    """A kept claim in Cubby's frame: its names and numbers, no sentence of a page."""
    s = SAY[lang]
    nm = [shown(n, claim["sentence"]) for n in claim["names"]]
    joined = (", ".join(nm[:-1]) + (" et " if lang == "fr" else " and ") + nm[-1]) if len(nm) > 1 else "".join(nm)
    nums = ", ".join(number_said(x, lang) for x in claim["numbers"])
    out = s["own"].format(d=d, n=joined or nums) + (s["with"].format(x=nums) if joined and nums else "")
    return out + "."


def guard(reply: str, kept: list[dict], question: str, subject: str, d: str, outlets: set[str]) -> list[str]:
    """What is wrong with the seat's reply (empty: it may be spoken)."""
    from cubbyllm.speech.grounding import longest_run
    from cubbyllm.sources.web_report import words
    from .ask_words import grounded_prose
    facts = [s for c in kept for s in c["by_site"].values()] + [question, d] + \
        [f"{x} {number_said(x)}" for c in kept for x in c["numbers"]]       # "one million" is 1000000 is 1,000,000
    _, bad = grounded_prose(reply, facts, subject)
    bad += [f"names {w}" for w in sorted(set(words(reply)) & outlets)]
    pages = [s for c in kept for s in c["by_site"].values()]
    if any(longest_run(reply, s) > MAX_RUN for s in pages):
        bad.append("a run of 8 words from a page")
    return bad


def say(loop, question: str, read: dict, today: datetime.date, lang: str) -> tuple[str, dict]:
    """The reply and how it was made."""
    s, d, kept = SAY[lang], day_said(today, lang), read["kept"]
    if not kept:
        return (s["none"] if read["hits"] else s["nothing"]), {"how": "not confirmed"}
    subject = " ".join(read["subject"]["names"] or read["subject"]["words"])
    outlets = set(read.get("outlets") or ())
    lines = [c["sentence"] for c in kept] + [f"These are reports read on {d}."]     # the date read (the frame says it)
    why = "no talk seat"
    try:
        from ..emit.base import clean_reply
        raw = loop.emitter.emit(question, max_new_tokens=160, temperature=0.0,
                                context={"role": "talk", "facts": lines, "question": question})
        body = clean_reply(raw or "").strip()
        bad = guard(body, kept, question, subject, d, outlets) if body else ["empty"]
        if not bad:
            if body.lower().startswith(("as of", "au ")):        # the seat framed it itself
                return body, {"how": "talk seat"}
            if body.split()[0] in ("The", "A", "An", "It", "There", "This", "They", "Le", "La", "Les", "Il", "Elle"):
                body = body[0].lower() + body[1:]
            return s["frame"].format(d=d, r=body), {"how": "talk seat"}
        why = "; ".join(bad)
    except Exception as e:                                   # noqa: BLE001 -- no seat, or it failed: Cubby's frame
        why = f"seat: {type(e).__name__}"
    return own_words(kept[0], d, lang), {"how": "own words", "seat_refused": why}


def record(loop, question: str, how: dict, t0: float, today: datetime.date | None = None) -> dict:
    """The report's record: one search, at most five pages, the reply, everything read kept for the audit."""
    from cubbyllm.sources import web_report as W
    from ..speech.turn_lang import of as guess_lang  # order 0173 (CB_TALK_ROUTE=1): the turn's characters; off, guess_lang
    ws, today = loop.web, today or datetime.date.today()
    calls0 = dict(ws.calls)
    got = W.read(question, _search(ws), ws._page, recent=bool(how.get("recent")))
    if os.environ.get("CB_CASCADE") == "1":                  # order 0134: the kept claims with a kind, as events
        from cubbyllm.cascades.hooks import web_read
        got["cascade_events"] = web_read(got)
    lang = "fr" if guess_lang(question) == "fr" else "en"
    reply, made = say(loop, question, got, today, lang)
    got["calls"] = {k: ws.calls.get(k, 0) - calls0.get(k, 0) for k in ("search", "page")}
    got["kept_n"], got["held_n"] = len(got["kept"]), len(got["held"])
    return {"question": question, "answer": reply, "reply": reply, "verified": False, "kind": "web_report",
            "tier": "reported" if got["kept"] else None, "reason": None if got["kept"] else "not_confirmed",
            "web_route": dict(how, path="web_report"), "web_report": dict(got, as_of=today.isoformat(), **made),
            "plan": None, "seed": None, "learned": [], "entities": [], "aliased": [], "snapped": None, "trace": [],
            "wall_s": round(time.perf_counter() - t0, 3)}


def _known(loop):
    return lambda s: bool(loop.facts_about(s)) if hasattr(loop, "facts_about") else False


def before(loop, question: str, t0: float) -> dict | None:
    if not web_route.on() or getattr(loop, "web", None) is None:
        return None
    how = web_route.route(question, known=_known(loop))
    return record(loop, question, how, t0) if how else None


def after(loop, question: str, rec: dict) -> dict | None:
    """After the loop's own record (kept): the report, kept beside it, when a "tell me about" was refused with no
    relation the stores hold."""
    if not web_route.on() or getattr(loop, "web", None) is None or not isinstance(rec, dict):
        return None
    how = web_route.after_refusal(question, rec)
    if not how:
        return None
    with loop._lock:                                          # the seat and the history: one question at a time
        out = record(loop, question, dict(how, refused_first=rec.get("reason")), time.perf_counter())
        loop._keep(out)
    return out
