"""cubbyllm/speech/turn_lang.py -- order 0173, item 2 (``CB_TALK_ROUTE=1``, off by default): the turn's language, read by
its characters, so a refusal and a talk reply are said in the language the turn was said in.

`guess_lang` reads French function words and a lower-case accent. It reads "À plus !", "Bonne nuit", "Bon matin" and
"Re-bonjour" as English: 67 of the 75 French small-talk turns that item 0's count found refused got the line in English
(`validation/logs/count_0173_2026-12-28.json`). Under the flag, `of` reads instead:
- the turn with its names taken out (a capitalised word that does not begin it, and "Cubby"), lower-cased, so "À"
  counts as "à";
- each word's character 1- to 4-grams, scored against the table `turn_lang.json` (built by
  `validation/builders/turn_lang_0173.py` from text the repo holds in both languages; no greeting list), with add-0.5
  smoothing: French when the log-odds are above 0, English below, `guess_lang` on a tie (a turn with no letters).

Read where the turn's language is set: the brain's turn (its refusal line), the chat (the talk reply, its history's
frame, its spoken-safe check), the claim path's refusal, and the ask loop's refusal on the board door
(`reply_lang.keep`). **Off:** `of` is `guess_lang`, every line as it was.

Wired: WIRED (`cubbyllm/brain.py`, `speech/chat.py`, `speech/chat_state.py`, `reasoning/claim_say.py`,
`speech/reply_lang.py`, `reasoning/talk_route.py`).
"""
from __future__ import annotations

import functools
import json
import math
import os
import pathlib
import re

__wiring__ = "WIRED"

TABLE = pathlib.Path(__file__).with_name("turn_lang.json")
_CAP = re.compile(r"\S+")


def on() -> bool:
    return os.environ.get("CB_TALK_ROUTE") == "1"


@functools.lru_cache(maxsize=1)
def _table() -> dict:
    t = json.loads(TABLE.read_text(encoding="utf-8"))
    g = t["grams"]
    v = len(set(g["en"]) | set(g["fr"]))
    t["_den"] = {k: sum(c.values()) + t["smoothing"] * v for k, c in g.items()}
    return t


def grams(text: str, n: int = 4):
    """The builder's grams (`turn_lang_0173.grams`): each word's 1- to n-grams, lower-cased, digits out, padded."""
    t = re.sub(r"\d+", " ", re.sub(r"[^\w'’ -]+", " ", str(text or "").lower()))
    for w in t.split():
        w = f" {w} "
        for k in range(1, n + 1):
            for i in range(len(w) - k + 1):
                if w[i:i + k] != " ":
                    yield w[i:i + k]


def names_out(text: str) -> str:
    """The turn without its names: a capitalised word that does not begin it, and "Cubby"; the whole turn when that
    leaves nothing."""
    ws = _CAP.findall(str(text or ""))
    kept = [w for i, w in enumerate(ws) if not (i and w[:1].isupper()) and w.strip("!?.,;:«»\"'’") != "Cubby"]
    return " ".join(kept) or str(text or "")


def score(text: str) -> float:
    """The log-odds of French over English of `text` as given (its names not taken out)."""
    t = _table()
    g, den, a = t["grams"], t["_den"], t["smoothing"]
    return sum(math.log((g["fr"].get(x, 0) + a) / den["fr"]) - math.log((g["en"].get(x, 0) + a) / den["en"])
               for x in grams(text, t["n"]))


def read(text: str) -> str:
    """The turn's language by its characters, its names taken out: "fr" or "en"."""
    s = score(names_out(text))
    if s == 0.0:
        from .identity import guess_lang
        return guess_lang(text or "")
    return "fr" if s > 0 else "en"


def of(text: str) -> str:
    """The turn's language: `read` under the flag; `guess_lang`, as before, off."""
    if on():
        return read(text)
    from .identity import guess_lang
    return guess_lang(text)


__all__ = ["TABLE", "grams", "names_out", "of", "on", "read", "score"]
