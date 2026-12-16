"""cubby_serve/client_screen.py -- the firm's text, as client mode screens a lookup (order 0140, step 3).

A lookup carries none of the firm's text. The screen refuses a payload that holds
  - two content words in a row that one of the firm's files holds in a row (stop words dropped first, in both: "the
    lease of the Dupont site" and "lease Dupont" share a pair), or
  - a name the firm's files hold: a capitalised word of 3+ letters that is not a sentence's first.
Conservative by design: a public name the firm's files also use is not looked up; it is answered from the store, or
not at all. The pairs are kept as 64-bit hashes (8 bytes each), the names as words.

Wired: WIRED (``cubby_serve.client_mode``).
"""
from __future__ import annotations

import hashlib
import re

__wiring__ = "WIRED"

WORD = re.compile(r"[^\W_]+")
SENTENCE = re.compile(r"(?<=[.!?:;])\s+|\n+")
STOP = frozenset("""a an and are as at be but by for from has have he her his i in is it its me my no not of on or our
she so that the their them they this to was we were what when where which who whom why will with you your
au aux avec ce ces dans de des du elle en est et il ils je la le les leur lui ma mais me mes mon ne nous on ou par pas
pour qu que qui sa se ses son sur ta te tes ton tu un une vos votre vous y d l s n c j""".split())


def _h(a: str, b: str) -> int:
    return int.from_bytes(hashlib.blake2b(f"{a} {b}".encode("utf-8"), digest_size=8).digest(), "little")


def pairs(text: str) -> list[tuple[str, str]]:
    words = [w for w in WORD.findall(text.lower()) if w not in STOP]
    return list(zip(words, words[1:]))


def names(text: str) -> set[str]:
    out = set()
    for sent in SENTENCE.split(text):
        for i, m in enumerate(WORD.finditer(sent)):
            w = m.group(0)
            if i and len(w) >= 3 and w[0].isupper() and w.lower() not in STOP:
                out.add(w.lower())
    return out


class Screen:
    """Built from the firm's texts; ``hits(sent)`` -> what in ``sent`` is the firm's (empty: nothing)."""

    def __init__(self, texts):
        import numpy as np
        hs, self.names = [], set()
        for t in texts:
            hs.extend(_h(a, b) for a, b in pairs(t))
            self.names |= names(t)
        self.pairs = np.unique(np.array(hs, dtype=np.uint64)) if hs else np.zeros(0, dtype=np.uint64)

    def __len__(self) -> int:
        return int(self.pairs.size) + len(self.names)

    def hits(self, sent: str) -> list[str]:
        import numpy as np
        if not len(self):
            return []
        got = [w for w in WORD.findall(sent.lower()) if w in self.names]
        ps = pairs(sent)
        if ps and self.pairs.size:
            q = np.array([_h(a, b) for a, b in ps], dtype=np.uint64)
            i = np.searchsorted(self.pairs, q)
            found = (i < self.pairs.size) & (self.pairs[np.minimum(i, self.pairs.size - 1)] == q)
            got += [f"{a} {b}" for (a, b), f in zip(ps, found) if f]
        return got
