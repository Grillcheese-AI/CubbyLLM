"""cubby_serve/link_turn.py -- order 0093's addendum (``CB_WEB_REPORT=1``; off: a link is chat as before): a board
turn that carries a link the user trusts (0079: after a lookup found nothing, Cubby may ask for one).

The subject is what the turn says beside the link ("what does this say about the satellites? <url>"), else the last
question the loop could not answer. The page is fetched by ``safe_fetch`` (no local or private address, no
shortener, the denylist, every redirect re-checked, text only, the size cap), read by ``cubbyllm.sources.user_link``
(only what a reader sees; an instruction in it never followed), and said as the page's
(``cubbyllm.reasoning.user_link_answer``). The record is kept marked ``user_link``: the sleep cycle skips it, the
store never takes a claim from it.

Wired: WIRED (``cubby_serve/post.py``'s board turn).
"""
from __future__ import annotations

import os
import re
import time

__wiring__ = "WIRED"

URL = re.compile(r"https?://[^\s<>\"'()]+", re.I)
LINK_WORDS = frozenset("""here this that it link url page site source article read check look at please can could you
what does do say says said about on trust trusted try instead the a an is my me from""".split())


def on() -> bool:
    return os.environ.get("CB_WEB_REPORT", "") == "1"


def wants(text: str) -> bool:
    return on() and bool(URL.search(text or ""))


def subject_for(text: str, loop) -> str | None:
    """The subject the user names beside the link, else the last question the loop left unanswered."""
    from cubbyllm.sources.web_report import content_words
    rest = URL.sub(" ", text or "")
    if [w for w in content_words(rest) if w not in LINK_WORDS]:
        return " ".join(rest.split())
    for rec in reversed(getattr(loop, "history", []) or []):
        if rec.get("kind") in ("user_link",):
            continue
        return None if rec.get("verified") else rec.get("question")
    return None


def turn(loop, text: str, fetch=None) -> dict:
    """The link's turn: fetched, read, said as the page's; the record kept (``user_link``)."""
    from cubby_serve.sources import safe_fetch
    from cubbyllm.reasoning import user_link_answer as A
    from cubbyllm.sources import user_link
    from cubbyllm.speech.turn_lang import of as guess_lang  # order 0173 (CB_TALK_ROUTE=1): the turn's characters; off, guess_lang
    t0, url = time.perf_counter(), URL.search(text).group(0).rstrip(".,;:!?")
    lang = "fr" if guess_lang(URL.sub(" ", text)) == "fr" else "en"
    subject = subject_for(text, loop)
    try:
        page = (fetch or safe_fetch.fetch)(url)
    except safe_fetch.Refused as e:
        reply = A.SAY[lang]["refused"].format(why=re.sub(r"\s*\([A-Z]\w+\)$", "", e.reason))   # no exception names
        rec = A.record(text, url, reply, {"refused": e.reason, "subject": subject}, t0)
    else:
        got = user_link.read(page, subject or URL.sub(" ", text))
        contra = user_link.contradictions(got["claims"], A.record_facts(loop, got["subject"]), got["subject"])
        with loop._lock:                                      # the talk seat: one question at a time
            reply, made = A.say(loop, subject or text, got, contra, lang)
        rec = A.record(text, url, reply, {"final_url": got["final_url"], "sha256": got["sha256"], "subject": subject,
                                          "claims": got["claims"], "contradictions": contra,
                                          "dropped_instructions": got["dropped_instructions"], **made}, t0)
    with loop._lock:
        loop._keep(rec)
    return rec
