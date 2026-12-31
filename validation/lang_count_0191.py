"""validation/lang_count_0191.py -- order 0191's language reader: a text's English, French and other parts, by the
function words of each line, for the token estimates of item 1 and the French share of item 2.

- **A line's language** is the language whose function words it holds most, counted over English, French and three
  neighbours (Spanish, German, Italian), so that a Spanish line full of "de", "la" and "que" is not read as French.
  It needs at least two such words and at least half again as many as the next language.
- **A line it can't tell** (fewer than three words, too few function words, or two languages level) takes the
  language of the text it is in: it is shared out over English and French as the text's told lines are; with none
  told, it is "other". **A line that is mostly not letters** (code, tables, numbers) is "other".
- **A text's parts** are its lines' characters by language: `parts(text)` -> {"en": c, "fr": c, "other": c}.
  A window of tokens is shared out by those characters (`share`).
- Nothing here prints or keeps a text: the callers keep counts only.

Wired: STANDALONE (read by `inventory_0191.py` and `lang_share_0191.py`; never by `cubbyllm/`).
"""
from __future__ import annotations

import re

__wiring__ = "STANDALONE"

WORDS = {
    "en": set("""the of and to is that for it with was be by this are from at or not have has were which but they
their his her you we there can all been would will more also its into than other when who what about these some
only after over such most then them out up so if any may should could""".split()),
    "fr": set("""le la les de des du un une et est que qui dans pour pas sur au aux avec ce cette ces il elle ils
elles nous vous je ne se sa son ses leur leurs mais où donc par plus été être sont était fait comme tout tous
aussi très bien entre sans sous après avant même lui y ont avait sont cela peut""".split()),
    "es": set("el los las y del por con para es una lo como más pero sus fue muy hay también entre".split()),
    "de": set("der die das und ist nicht mit sich auf dem den des ein eine zu von für auch wird sind".split()),
    "it": set("di che il non per sono della delle gli una alla anche questo nel degli più".split()),
}
_WORD = re.compile(r"[a-zàâçéèêëîïôûùüÿœäöß]+")


def _lang(line: str) -> str:
    """'en', 'fr', 'other' (a neighbour, or mostly not letters) or '?' (can't tell)."""
    letters = sum(ch.isalpha() or ch.isspace() for ch in line)
    if not line.strip() or letters < 0.75 * len(line):
        return "other"
    words = _WORD.findall(line.lower())
    if len(words) < 3:
        return "?"
    hits = sorted(((sum(w in ws for w in words), k) for k, ws in WORDS.items()), reverse=True)
    (top, k), (second, _) = hits[0], hits[1]
    if top < 2 or top < 1.5 * second:
        return "?"
    return k if k in ("en", "fr") else "other"


def lang_of(line: str) -> str:
    """'en', 'fr' or 'other' for a line alone (a line it can't tell is 'other')."""
    k = _lang(line)
    return "other" if k == "?" else k


def parts(text: str) -> dict:
    """The text's characters by language, line by line (an empty line counts nowhere; see the module's points)."""
    out = {"en": 0, "fr": 0, "other": 0}
    unsure = 0
    for line in (text or "").splitlines():
        if line.strip():
            k = _lang(line)
            if k == "?":
                unsure += len(line)
            else:
                out[k] += len(line)
    told = out["en"] + out["fr"]
    if unsure and told:
        en = round(unsure * out["en"] / told)
        out["en"] += en
        out["fr"] += unsure - en
    else:
        out["other"] += unsure
    return out


def share(tokens: int, text: str) -> dict:
    """`tokens` shared out by the text's characters by language (all "other" when the text has no character)."""
    p = parts(text)
    n = sum(p.values())
    if not n:
        return {"en": 0.0, "fr": 0.0, "other": float(tokens)}
    return {k: tokens * v / n for k, v in p.items()}
