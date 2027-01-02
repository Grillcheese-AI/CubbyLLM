"""validation/overlap_0190.py -- order 0190's word-overlap baseline, fixed before any set is written (Cowork,
2027-01-02 06:46: "better than word overlap" as a fixed scorer written before the sets: which overlap, which
threshold). The 450M's three-way judgments are tested against this one by the order's paired sign test.

The judgment of a precursor claim against a row's snippets, with no model:
- **The words** (`words`): the text folded (NFKD, combining marks dropped, casefold, every run of characters that
  aren't letters or digits a space), then the stop words and the negation words taken out (`STOP`, `NEG`: closed
  lists, English and French). No stemming.
- **The overlap** of a claim with a snippet: the share of the claim's distinct words found in the snippet (the
  claim's recall). The snippet named is the one with the highest overlap, the first on a tie.
- **The threshold:** `THRESHOLD` = 0.6. Under it: "unknown", and no snippet is named.
- **At or over it:** "contradicted" when exactly one of the claim and the snippet holds a negation word, else
  "seen". That is all the baseline knows of contradiction.

Nothing here is tuned on a set: the lists and the threshold are frozen by this commit, and a change after the sets
exist is a new baseline, named as such.

Wired: STANDALONE (validation; `bench_0190.py` will read it).
"""
from __future__ import annotations

import re
import unicodedata

__wiring__ = "STANDALONE"

THRESHOLD = 0.6
NEG = {"not", "no", "never", "n't", "nt", "without", "denies", "denied", "deny",
       "ne", "n", "pas", "jamais", "aucun", "aucune", "sans", "dement", "nie"}
STOP = {"the", "a", "an", "of", "to", "in", "on", "at", "for", "by", "with", "from", "and", "or", "as", "that", "this",
        "is", "are", "was", "were", "be", "been", "has", "have", "had", "did", "does", "do", "will", "would", "its",
        "it", "their", "his", "her", "after", "before", "all", "new", "s",
        "le", "la", "les", "l", "un", "une", "des", "de", "du", "d", "au", "aux", "en", "et", "ou", "a", "ont", "est",
        "sont", "ete", "etait", "dans", "sur", "pour", "par", "avec", "vers", "ses", "son", "sa", "leur", "leurs",
        "ce", "cette", "ces", "qui", "que", "qu", "apres", "avant"}


def _fold(text: str) -> list:
    s = "".join(c for c in unicodedata.normalize("NFKD", text or "") if not unicodedata.combining(c)).casefold()
    return re.sub(r"[\W_]+", " ", s.replace("n't", " nt ")).split()


def words(text: str) -> list:
    """The text's content words, folded, in order (module doc)."""
    return [w for w in _fold(text) if w not in STOP and w not in NEG]


def negated(text: str) -> bool:
    return any(w in NEG for w in _fold(text))


def judge(claim: str, snippets: list) -> dict:
    """``{"label": seen | contradicted | unknown, "snippet": its index or None, "overlap": the best overlap}``."""
    cw = set(words(claim))
    if not cw or not snippets:
        return {"label": "unknown", "snippet": None, "overlap": 0.0}
    over = [len(cw & set(words(s))) / len(cw) for s in snippets]
    best = max(range(len(over)), key=lambda i: (over[i], -i))
    if over[best] < THRESHOLD:
        return {"label": "unknown", "snippet": None, "overlap": over[best]}
    label = "contradicted" if negated(claim) != negated(snippets[best]) else "seen"
    return {"label": label, "snippet": best, "overlap": over[best]}


__all__ = ["NEG", "STOP", "THRESHOLD", "judge", "negated", "words"]
