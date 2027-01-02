"""cubbyllm/reasoning/whole_seed.py -- the whole name, and a seed cut from it (order 0186, item 1).

Order 0186's count (`validation/logs/count0186_item0_2026-12-31.md`) found, in 18,437 asks of the committed read
logs, 184 seeds that were a shorter run of the subject's words, 4 of them certified: another item's date, under a
cut name. On the served arm the cut is made by `slots.NameIndex.spans`: its capitalised runs (`_CAP_RX`) end at an
initial's period, at a lowercase part before a hyphen, at a comma and at an accented capital, and the index's
shorter names inside the rest win. The stage arm doesn't cut: there `CB_PLACE_SUBJECT=1` places the name whole.

**The whole name** (`RX`, `names`), one reading for both flags: capitalised words, joined across
- an initial or several ("Ann Q. Marlow", "R. T. Venholt", "J.A. Venholt"),
- a lowercase part before a hyphen ("Omar al-Farid Nasreth") and an elided particle ("Aram d'Orvic"),
- an accented capital ("Jacques Étienne"), and a run of particles ("Lise de la Varenhol"),
- a comma before an ordinal title or a suffix ("Sir Tom Halbrook, 4th Baronet", "Bob Halbrook, Sr.", ", III"),
- a bracketed qualifier right after it ("Paul Varenhol (sculpteur)").
A frame word is taken off either end, as `NameIndex` and the placement do (English and French; never an initial),
and a word that only opens the question ("Has", "Pourquoi") off the front; then a possessive's "'s".

1. **`CB_WHOLE_SEED=1`: the seed keeps the whole name.** `NameIndex.spans`, on the served road only (the subject
   placement off), reads its runs with `RX` (`rx`), and a run wins over the index's shorter names inside it
   (`run_over`: 0162's rule 3, which `CB_FIRST_ASK=1` already applies, here without that flag). The placement's own
   runs (`CB_PLACE_SUBJECT=1`) are read as before: the two roads stay apart, for the read to weigh.
2. **`CB_CUT_SEED_REFUSES=1`: a cut seed certifies nothing.** Before the walk (`refuse`, read by
   `ask.AskLoop.ask`), a plan whose seed, folded, is a shorter run of a whole name's words in the question is
   refused, `seed_cut_from_name`, whatever made the cut (Cowork, 2026-12-31 11:29: one rule, not a rule by kind; a
   plain two-word name kept as one word is cut too). Nothing is walked or fetched; the record keeps the seed and the
   whole name (`seed_whole`), and the reply says neither. A question with no capitalised name, or a seed inside no
   name, is not compared.

**The fold** (`fold`): NFKD, combining marks dropped, casefold, every run of characters that aren't letters or
digits one space, trimmed (0186 item 0's).

Wired: WIRED (`slots.NameIndex.spans` reads `rx` and `run_over`; `ask.AskLoop.ask` reads `refuse`).
"""
from __future__ import annotations

import os
import re
import unicodedata

__wiring__ = "WIRED"

FLAG, REFUSE_FLAG, REASON = "CB_WHOLE_SEED", "CB_CUT_SEED_REFUSES", "seed_cut_from_name"


def on() -> bool:
    return os.environ.get(FLAG) == "1"


def refuses() -> bool:
    return os.environ.get(REFUSE_FLAG) == "1"


CAP = "[" + "".join(re.escape(c) for c in map(chr, range(0x41, 0x250)) if c.isupper()) + "]"   # accented too
WORD = rf"{CAP}[\w'’\-]*"
INIT = rf"{CAP}\.(?:\s?{CAP}\.)*"
PART = rf"(?:{INIT}|{WORD}|[a-z]{{1,3}}-{CAP}[\w'’\-]*|[dl]['’]{CAP}[\w'’\-]*)"
PARTICLES = "of|de|du|des|the|la|le|van|von|da|di|del|der|den|ten|ter|zu|bin|ibn|ben|al|el"
GAP = rf"(?:\s+(?:{PARTICLES}))*\s+"
COMMA = rf",\s+(?:\d+(?:st|nd|rd|th|e|er|re|ème|eme)\s+[^\W\d_][\w'’\-]*(?:{GAP}{WORD})*|(?:Jr|Sr|Jnr|Snr)\b\.?" \
        rf"|(?!I\b)[IVX]{{1,5}}\b\.?)"
RX = re.compile(rf"(?<![\w'’.\-]){PART}(?:{GAP}{PART})*(?:{COMMA})?(?:\s+\([^()\n]{{1,40}}\))?")
OPENERS = {"has", "had", "have", "can", "could", "will", "would", "should", "may", "might", "must", "shall",
           "pourquoi", "depuis", "lequel", "laquelle"}          # a word that only opens a question, at its start
_POSS = re.compile(r"(?:['’][sS]|(?<=[sS])['’])$")
_INIT = re.compile(INIT)


def fold(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).casefold()
    return re.sub(r"[\W_]+", " ", s).strip()


def rx(default):
    """The runs' pattern `NameIndex.spans` reads on the served road: `RX` with the flag on, else its own."""
    return RX if on() else default


def run_over(spans: list, s: int, e: int, kept):
    """The spans a run [s, e) leaves, when it holds every span it meets and is longer than each: 0162's rule 3's
    answer (`kept`) when it gave one, else the same rule with the flag on; else None (the run is dropped)."""
    if kept is not None or not on():
        return kept
    met = [t for t in spans if t[1] < e and s < t[2]]
    if not met or any(not (s <= a and b <= e) or (a, b) == (s, e) for _, a, b in met):
        return None
    return [t for t in spans if t not in met]


def _frame() -> set:
    from .place_subject import _frame as f
    return {fold(w) for w in f()}


def names(question: str) -> list:
    """The question's whole names, as read here (module doc)."""
    frame, out = _frame(), []
    for m in RX.finditer(question):
        words = m.group(0).split()
        drop = (lambda w, first=False: not _INIT.fullmatch(w) and (fold(w) in frame or (first and fold(w) in OPENERS)))
        k = 0
        while k < len(words) and drop(words[k], first=(k == 0 and not question[:m.start()].strip())):
            k += 1
        words = words[k:]
        while words and drop(words[-1]):
            words = words[:-1]
        if words:
            text = " ".join(words)
            out.append(_POSS.sub("", text).rstrip() or text)
    return out


def cut(question: str, seed: str) -> str | None:
    """The whole name `seed` is a shorter run of, in `question`; None when it is whole, or inside no name."""
    sw = fold(_POSS.sub("", seed or "")).split()
    if not sw:
        return None
    ns = [(n, fold(n).split()) for n in names(question)]
    if any(w == sw for _, w in ns):
        return None
    n = len(sw)
    return next((name for name, w in ns if len(w) > n and any(w[i:i + n] == sw for i in range(len(w) - n + 1))), None)


def refuse(question: str, ep, rec: dict):
    """The plan `ep` = (rels, seed), or None when its seed is cut from a whole name (flag on): the record then holds
    the reason, the seed and the whole name. Off: `ep` as given."""
    if not refuses() or not ep or not ep[1]:
        return ep
    whole = cut(question, ep[1])
    if whole is None:
        return ep
    rec.update(reason=REASON, seed=ep[1], seed_whole=whole)
    return None


__all__ = ["FLAG", "REASON", "REFUSE_FLAG", "RX", "cut", "fold", "names", "on", "refuse", "refuses", "run_over", "rx"]
