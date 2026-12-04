"""chat_held_0079 -- the checks the API run of 460 added (order 0079, Cowork's notes of 2026-12-03): each holds a
reply, never cuts its conversation. `chat_gate_0079` re-exports them (`G.promises`, `G.offer_unnamed`, `G.too_long`):
- **a promised lookup** (`promises`, a LATE check): "Give me a few seconds to look it up" (Nick's row 0005): the host
  runs the lookup before the reply, so a reply offers it or says what it found;
- **an offer that names nothing** (`offer_unnamed`, at the step tool and at the merge): the router keeps no subject
  from "look it up" (00545 looked up "Ryukyuan" for "how the Ryukyuan kings were buried");
- **too long** (`too_long`, at the step tool with the driver's `--words` / `--ceiling`): over 30 words, or over 90 when
  the user asks for an explanation (Nick's rule after the run).

Wired: STANDALONE (`chat_gate_0079`, `chat_conv_0079.check`, `chat_rows_0079._today`).
"""
from __future__ import annotations

import collections
import re

__wiring__ = "STANDALONE"

# a lookup promised, not run (Nick's row 0005, "Give me a few seconds to look it up"; 11 of 10,041 drafted replies): the
# host runs the lookup before the reply, so a reply offers it (a question) or says what it found
_PROMISE = re.compile(r"\b(?:let me|give me (?:a|one|just a) (?:sec(?:ond)?|moment|minute|few (?:seconds|minutes))(?: to)?|"
                      r"I['’]ll|I will|je vais|laisse[- ]moi)\s+(?:quickly\s+|go\s+|just\s+|now\s+)?(?:look(?:ing)? (?:\w+ )?up|"
                      r"look into|search|check (?:on )?(?:it|that)|chercher|regarder|vérifier)", re.I)
_IF_YOU = re.compile(r"\bif you(?:['’]d)? (?:want|like)|\bsi tu (?:veux|le souhaites)|\?")
_QUOTED = re.compile(r"[\"“«][^\"“”«»\n]*[\"”»]")
_MORE = re.compile(r"\b(?:tell me (?:more|everything|all)|more about|in (?:more )?detail|explain|walk me through|step by "
                   r"step|elaborate|go on|the whole|long version|dis[- ]m['’]en plus|explique|en détail|raconte)\b|"
                   r"\b(?:how|why|comment|pourquoi)\b[^.!?\n]*\?", re.I)


def promises(reply: str) -> str | None:
    """A lookup promised and not run ("Give me a few seconds to look it up"), outside quotes and outside an offer."""
    for s in re.findall(r"[^.!?\n]+[.!?]*", _QUOTED.sub(" ", reply or "")):
        m = _PROMISE.search(s)
        if m and not _IF_YOU.search(s):
            return f"a promised lookup: '{m.group(0)}' (the lookup runs before the reply: offer it, or say what it found)"
    return None


def offer_unnamed(reply: str, user_text: str) -> str | None:
    """An offer to look it up whose subject the router cannot keep (run460, 00545: "look it up" after "how the
    Ryukyuan kings were buried" looked up "Ryukyuan"): the offer names what it would look up."""
    from cubbyllm.reasoning import ask_commands as A
    if A._OFFER.search(reply or "") and A.pending(reply, user_text) is None:
        return "an offer that names nothing to look up: name it ('Do you want me to look up X and see what I can find?')"
    return None


def too_long(reply: str, user_text: str, words: int | None, ceiling: int | None = None) -> str | None:
    """Over `words` words, or over `ceiling` when the user's turn asks to explain, to tell more, how or why (Nick,
    2026-12-03: "usually under 30 words, longer only when the user asks for an explanation"; the explanation's ceiling,
    90, is Cowork's until Nick sets another). No `words`: no limit (the run of 460 had a median of 48)."""
    n = len(_WORD.findall(reply or ""))
    asked = bool(_MORE.search(user_text or ""))
    limit = (ceiling or 0) if asked else (words or 0)
    if words and limit and n > limit:
        return (f"too long: {n} words (at most {limit} for an explanation)" if asked else
                f"too long: {n} words (at most {limit} unless the user asks for an explanation)")
    return None


def lengths(kept: list[dict]) -> dict:
    """The rows by length in words, by writer (the API run of 460: a median of 48 words, against 24 in the agent
    sessions' rows and 13 in Nick's); a weighted row counts once."""
    by = collections.defaultdict(list)
    for r in kept:
        if not r.get("copy"):
            by["nick" if r.get("writer") == "nick" else r.get("backend") or "claude-code"].append(words(r["answer"]))
    edges = ((1, 15), (16, 30), (31, 35), (36, 45), (46, 60), (61, 90), (91, 10 ** 6))
    return {k: {"rows": len(ns), "median": sorted(ns)[len(ns) // 2], "over_60": round(sum(n > 60 for n in ns) / len(ns), 3),
                "words": {(f"{a}-{b}" if b < 10 ** 6 else f"{a}+"): sum(a <= n <= b for n in ns) for a, b in edges}}
            for k, ns in sorted(by.items())}


_WORD = re.compile(r"[\w'’-]+")


def words(text: str) -> int:
    return len(_WORD.findall(text or ""))
