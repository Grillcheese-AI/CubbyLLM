"""cubbyllm/reasoning/ask_opinion.py -- an opinion asked about a named subject also fetches the subject's facts (order
0079, Nick, 2026-12-03: "yes i want that"; ``CB_OPINION_FACTS=1``, off by default; on for 0079's drafting, the served
preset is Nick's call).

"Do you like the Hobbit?", "Do you like Hugh Laurie?" went to Cubby "about Cubby himself" with no facts, and Nick
wrote the facts from memory. With the flag, the turn still goes to Cubby for its view, and the host also asks the
lookup about the subject ("What is the Hobbit?", "C'est quoi X ?") and hands what it walked (a verified answer or a
profile) in the turn's Facts lines: Cubby gives its view and may say something true about the subject from them; with
no facts it gives its view alone.

A subject is named when it holds a capital, or a word that is not an everyday word (`opener_view.common_words`: the
chat corpus's lowercase-dominant words), so "do you like the hobbit?" looks up the Hobbit and "do you like pizza?"
looks up nothing; "do you like it / your job / my idea?" never.

At serving (`CubbyBrain.turn`, a chat turn, with ``CB_TALK_FORMAT=2``, whose prompt shape has the Facts lines) the
lookup is the brain's own ask loop, as the server set it up: the store and Wikidata with ``--web off``; a per-call web
gate is order 0092's ("the web only after a yes").

Wired: WIRED (`brain.CubbyBrain.turn` under the flag; 0079's step tool, `chat_step_0079.resolve`).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

_ASK = re.compile(r"\b(?:do you (?:like|love|enjoy|prefer)|what do you think (?:of|about)|how do you feel about|"
                  r"are you (?:a )?fan of|(?:your|ton) (?:opinion|thoughts|take|avis) (?:on|of|about|sur|de)|"
                  r"(?:est[- ]ce que )?tu aimes|aimes[- ]tu|que penses[- ]tu d[eu']|(?:tu|t['’]en) penses quoi d[eu']|"
                  r"tu es fan d[eu']|qu['’]est[- ]ce que tu penses d[eu'])\s*(?P<s>[^?.!,;:\n]+)", re.I)
_TAIL = re.compile(r"\s+(?:too|at all|much|a lot|then|aussi|beaucoup|alors|du tout)\s*$", re.I)
_NOT = re.compile(r"^(?:it|that|this|them|those|these|me|you|my|your|our|ça|cela|ce|toi|moi|mon|ma|mes|ton|ta|tes|nous|"
                  r"vous|doing|being|to)\b", re.I)
_ARTICLE = frozenset("the a an le la les l un une des du de".split())


def on() -> bool:
    return os.environ.get("CB_OPINION_FACTS") == "1"


def subject(text: str) -> str | None:
    """The named subject an opinion is asked about ("Do you like the hobbit?" -> "the hobbit"), or None."""
    from .opener_view import common_words
    m = _ASK.search(text or "")
    if not m:
        return None
    s = _TAIL.sub("", m.group("s").strip(" \"“”«»'’")).strip(" \"“”«»")
    s = re.sub(r"^(.+?)['’]s\s.*$", r"\1", s)            # "Tolkien's books": the lookup knows Tolkien
    words = [w for w in re.findall(r"[\w'’\-]+", s) if w.lower() not in _ARTICLE]
    if not words or _NOT.match(s) or len(words) > 6:
        return None
    common = common_words()
    named = any(w[:1].isupper() for w in words) or any(len(w) >= 3 and w.lower() not in common for w in words)
    return s if named else None


def lang_of(text: str) -> str:
    """The language the opinion was asked in, by its verb ("tu aimes", "que penses-tu de": French)."""
    m = _ASK.search(text or "")
    return "fr" if m and re.search(r"\b(?:tu|aimes|penses|ton|avis)\b", m.group(0)[:-len(m.group("s"))], re.I) else "en"


def question(subj: str, lang: str = "en") -> str:
    """The lookup's question about the subject ("What is the hobbit?", "C'est quoi Hugh Laurie ?")."""
    from .ask_commands import restate
    return restate(f"cherche {subj}" if lang == "fr" else f"look up {subj}")


def facts(rec: dict) -> list[str]:
    """What the lookup walked: a verified answer's or a profile's facts; nothing for no record, two values or a
    namesake (`fact_kinds.record_kind`); worded as lines (`ask_words.fact_said`: one "of" where the store doubles it)."""
    from ..speech import fact_kinds
    from .ask_words import fact_said
    kind = "clarify" if rec.get("clarify") else fact_kinds.record_kind(rec)
    return [fact_said(f) for f in rec.get("trace") or []] if kind in ("verified", "profile") else []


__all__ = ["facts", "lang_of", "on", "question", "subject"]
