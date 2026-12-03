"""cubbyllm/reasoning/user_link_answer.py -- order 0093's addendum (``CB_WEB_REPORT=1``): what Cubby says about a
page the user sent. Every sentence is the page's, attributed to it ("The page you sent says ..."), never a checked
fact and never "reports say" (one source); where the page states the record's relation otherwise, the record wins
and both are said ("The page you sent gives Lyon for the capital; my record says Paris."). A page that did not load,
or says nothing about the subject, is said so plainly. Nothing is learned: the record is marked ``user_link``.

Wired: WIRED (``cubby_serve/link_turn.py``).
"""
from __future__ import annotations

import time

__wiring__ = "WIRED"

SAY = {"en": {"refused": "I didn't open that link: {why}.",
              "nothing": "The page you sent doesn't say anything I could read about {s}.",
              "says": "The page you sent says {r}",
              "own": "The page you sent mentions {n}",
              "with": ", with {x}",
              "contra": "The page you sent gives {p} for the {rel}; my record says {y}."},
       "fr": {"refused": "Je n'ai pas ouvert ce lien : {why}.",
              "nothing": "La page que tu m'as envoyée ne dit rien que j'aie pu lire sur {s}.",
              "says": "La page que tu m'as envoyée dit que {r}",
              "own": "La page que tu m'as envoyée mentionne {n}",
              "with": ", avec {x}",
              "contra": "La page que tu m'as envoyée donne {p} pour {rel} ; mon dossier dit {y}."}}


def record_facts(loop, subject: dict) -> list:
    """The store's facts about the subject's names (its words when it has none)."""
    if not hasattr(loop, "facts_about"):
        return []
    out = []
    for n in subject["names"] or subject["words"][:3]:
        out += list(loop.facts_about(n) or [])
    return out


def say(loop, subject_text: str, got: dict, contra: list[dict], lang: str = "en") -> tuple[str, dict]:
    """The reply and how it was made."""
    from .web_report_answer import guard, number_said, shown
    s = SAY[lang]
    subj = " ".join(got["subject"]["names"] or got["subject"]["words"][:4]) or "it"
    if contra:
        c = contra[0]
        page = shown(c["page"], c["sentence"]) if not c["page"][:1].isdigit() else number_said(c["page"], lang)
        y = c["record"] if c["record"] != c["record"].lower() else c["record"].title()   # a store keeps "paris"
        return s["contra"].format(p=page, rel=c["relation"], y=y), {"how": "the record first"}
    claims = got["claims"][:5]
    if not claims:
        return s["nothing"].format(s=subj), {"how": "nothing about the subject"}
    kept = [dict(c, by_site={got["site"]: c["sentence"]}) for c in claims]
    why = "no talk seat"
    try:
        from ..emit.base import clean_reply
        raw = loop.emitter.emit(subject_text, max_new_tokens=160, temperature=0.0,
                                context={"role": "talk", "facts": [c["sentence"] for c in claims], "question": subject_text})
        body = clean_reply(raw or "").strip()
        bad = guard(body, kept, subject_text, subj, "", set()) if body else ["empty"]
        if not bad:
            if body.split()[0] in ("The", "A", "An", "It", "There", "This", "They"):
                body = body[0].lower() + body[1:]
            return s["says"].format(r=body), {"how": "talk seat"}
        why = "; ".join(bad)
    except Exception as e:                                   # noqa: BLE001 -- no seat, or it failed: Cubby's frame
        why = f"seat: {type(e).__name__}"
    c = claims[0]
    nm = [shown(n, c["sentence"]) for n in c["names"]]
    joined = (", ".join(nm[:-1]) + (" et " if lang == "fr" else " and ") + nm[-1]) if len(nm) > 1 else "".join(nm)
    nums = ", ".join(number_said(x, lang) for x in c["numbers"])
    out = s["own"].format(n=joined or nums) + (s["with"].format(x=nums) if joined and nums else "") + "."
    return out, {"how": "own words", "seat_refused": why}


def record(question: str, url: str, reply: str, link: dict, t0: float) -> dict:
    """The turn's record: marked ``user_link`` (the sleep cycle skips it, nothing is learned), the URL, the page's
    hash and the claims read from it (the audit view's)."""
    return {"question": question, "answer": reply, "reply": reply, "verified": False, "kind": "user_link",
            "user_link": True, "reason": link.get("refused") or None, "link": dict(link, url=url),
            "plan": None, "seed": None, "learned": [], "entities": [], "aliased": [], "snapped": None, "trace": [],
            "wall_s": round(time.perf_counter() - t0, 3)}
