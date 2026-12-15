"""cubbyllm/cascades/causes.py -- causes as reporters state them (order 0134, step 4; ``CB_CASCADE_CAUSES=1``).

A sentence states a cause only through a fixed list of cue phrases, in English and French, and the cue says which side
is the cause. Each side gets its kind from ``kinds.web_kind``; a side with no kind gives no cause. No model reads the
sentences: a cue list, a few word lists and the kinds' words, all fixed here.

- **The cues** (``CUES``): the order's list, each with the side its cause is on. Forms of the same cue read as it:
  French agreement and contraction (« provoquées par », « en réponse aux », « à cause des », « ont entraîné »,
  « a conduit au »), and "caused by", where the cause follows.
- **Not causes:** words of time alone ("after", "following", « après », « à la suite de ») are not cues. A cue with a
  negation among the four words before it ("not", "never", "n't", « pas », « jamais », « ne », « n'… ») gives no
  cause, and a sentence that denies ("denied", "dismissed claims", « dément », « nie ») gives none at all.
- **A party's claim** ("the ministry said ...", "according to the army, ...", "..., the minister said", « selon
  l'armée, ... », « la police a indiqué que ... ») keeps its claimant (folded), and the claimant's own words are no
  side's kind. A cause with no claimant is the site's own statement.
- **The sides:** around each cue, as far as the cue before or after it in the sentence. French elision is split
  for the kinds (« l'attaque » reads as « attaque »).

``read(sentence) -> [Cause]``. Off (the default), nothing in Cubby reads causes: only the validation script does.

Wired: STANDALONE (``validation/exp_cascades_0134_causes.py``); nothing in a turn reads causes yet.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

from .kinds import web_kind
from .places import fold

__wiring__ = "STANDALONE"

RIGHT, LEFT = "right", "left"                # the side of the cue the cause is on

# (the cue as the order writes it, its folded pattern, the side its cause is on); the longest form first where two
# share a start ("caused by" before "caused").
CUES = [
    ("in response to", r"in response to", RIGHT),
    ("in retaliation for", r"in retaliation for", RIGHT),
    ("because of", r"because of", RIGHT),
    ("due to", r"due to", RIGHT),
    ("sparked by", r"sparked by", RIGHT),
    ("triggered by", r"triggered by", RIGHT),
    ("prompted by", r"prompted by", RIGHT),
    ("caused", r"caused by", RIGHT),
    ("led to", r"led to", LEFT),
    ("resulted in", r"resulted in", LEFT),
    ("caused", r"caused(?! by)", LEFT),
    ("en réponse à", r"en reponse (?:a|au|aux)", RIGHT),
    ("en représailles à", r"en represailles (?:a|au|aux)", RIGHT),
    ("en raison de", r"en raison (?:de|du|des|d')", RIGHT),
    ("à cause de", r"a cause (?:de|du|des|d')", RIGHT),
    ("provoqué par", r"provoque(?:e|s|es)? par", RIGHT),
    ("déclenché par", r"declenche(?:e|s|es)? par", RIGHT),
    ("a entraîné", r"(?:a|ont) entraine(?:e|s|es)?", LEFT),
    ("a conduit à", r"(?:a|ont) conduit (?:a|au|aux)", LEFT),
]
_CUE = re.compile("|".join(rf"(?P<c{i}>\b{p}(?:\b|(?<=')))" for i, (_, p, _) in enumerate(CUES)))
NEGATIONS = frozenset("not never no pas jamais ne ni".split())
DENY = re.compile(r"\b(?:denied|denies|deny|denying|refuted|refutes|refute|dismissed (?:claims|reports|suggestions)|"
                  r"rejected (?:claims|reports|suggestions|accusations)|dementi|dementent|dement|dementir|nient|nie|"
                  r"nier|refute)\b")
_SAY_EN = r"(?:said|says|claimed|claims|stated|states|announced|alleged|alleges|insisted|insists|added)"
_SAY_FR = r"(?:declare|affirme|indique|annonce|assure|estime|dit)"
_SAY_FR_NOW = r"(?:affirme|affirment|declare|declarent|assure|assurent|estime|estiment|indique|indiquent)"
CLAIM_START = [re.compile(r"^according to ([^,]{1,60}),\s*"), re.compile(r"^selon ([^,]{1,60}),\s*"),
               re.compile(rf"^(.{{1,60}}?)\s+{_SAY_EN}\s+(?:that\s+)?"),
               re.compile(rf"^(.{{1,60}}?)\s+(?:a|ont)\s+{_SAY_FR}\s+qu(?:e\s+|')"),
               re.compile(rf"^(.{{1,60}}?)\s+{_SAY_FR_NOW}\s+qu(?:e\s+|')")]
CLAIM_END = [re.compile(rf",\s*([^,]{{1,60}}?)\s+{_SAY_EN}$"), re.compile(r",\s*according to ([^,]{1,60})$"),
             re.compile(r",\s*selon ([^,]{1,60})$"), re.compile(rf",\s*(?:a|ont)\s+{_SAY_FR}\s+([^,]{{1,60}})$"),
             re.compile(rf",\s*{_SAY_FR_NOW}\s+([^,]{{1,60}})$")]
_ELISION = re.compile(r"\b(l|d|j|m|n|s|t|c|qu|jusqu|lorsqu|puisqu)'")
MAX_CLAIMANT_WORDS = 6


def enabled() -> bool:
    """``CB_CASCADE_CAUSES=1``: a link's B episodes get the causes their reports state. Off, nothing reads causes."""
    return os.environ.get("CB_CASCADE_CAUSES") == "1"


@dataclass(frozen=True)
class Cause:
    cause: str                               # CAMEO root of the side the cue names as the cause
    effect: str                              # CAMEO root of the other side
    cue: str                                 # the cue as the order writes it
    claimant: str | None                     # the party whose claim it is (folded); None: the site's own statement
    sentence: str


def _norm(sentence: str) -> str:
    return fold((sentence or "").replace("’", "'").replace("«", " ").replace("»", " ")).strip(" ,;:!?\"'")


def _claim(s: str) -> tuple[str | None, str]:
    """(the claimant, the claim's body); (None, s) when the sentence is no party's claim."""
    for rx in CLAIM_START:
        m = rx.match(s)
        if m and len(m.group(1).split()) <= MAX_CLAIMANT_WORDS:
            return m.group(1).strip(), s[m.end():]
    for rx in CLAIM_END:
        m = rx.search(s)
        if m and len(m.group(1).split()) <= MAX_CLAIMANT_WORDS:
            return m.group(1).strip(), s[:m.start()]
    return None, s


def _negated(before: str) -> bool:
    words = re.findall(r"[\w']+", before)[-4:]
    return any(w in NEGATIONS or w.endswith("n't") or w.startswith("n'") for w in words)


def _kind(side: str) -> str | None:
    return web_kind(_ELISION.sub(r"\1' ", side))


def read(sentence: str) -> list[Cause]:
    """The causes the sentence states, by its cues; none when it denies one."""
    s = _norm(sentence)
    if not s or DENY.search(s):
        return []
    claimant, body = _claim(s)
    found = [(m, CUES[int(m.lastgroup[1:])]) for m in _CUE.finditer(body)]
    out = []
    for i, (m, (cue, _, side)) in enumerate(found):
        if _negated(body[:m.start()]):
            continue
        left = body[found[i - 1][0].end() if i else 0:m.start()]
        right = body[m.end():found[i + 1][0].start() if i + 1 < len(found) else len(body)]
        before, after = _kind(left), _kind(right)
        if before is None or after is None:
            continue
        c, e = (after, before) if side == RIGHT else (before, after)
        out.append(Cause(cause=c, effect=e, cue=cue, claimant=claimant, sentence=sentence.strip()))
    return out
