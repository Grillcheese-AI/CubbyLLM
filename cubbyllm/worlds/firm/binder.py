"""cubbyllm/worlds/firm/binder.py -- the typed binder: a firm question read into a plan (order 0139 step 3).

The proposer, never the decider (Cowork, 2026-12-23): it reads a question into three parts over the typed world
(``typed.TypedFirm``) and hands the VM the loop's own plan format, a ``QuestionPlan`` with the triple it binds; the VM
certifies (``certify``). Its rules, each a refusal when it fails:
- **the kind asked**: who (a person or an organisation), when (a date), how much (an amount), how many (a number), what
  status, which id or number (``KINDS``);
- **the thing**: the row whose own key the question names, over rows that only mention it; else exactly one row
  whose alias it names. Two keys or two aliases of different rows refuse;
- **the attribute**: a header the question names (through the glossary) fixes it, and its type must be the kind asked,
  else it refuses (never another column); with no header named, the kind binds the row's one cell of that type. Never
  the key itself;
- **no word left over**: every content word of the question is used by the thing, the attribute or the kind, but for
  a closed list of framing words that bind to nothing (``FRAMING``).
Rules added after seeing a spent round's rows are counted in 0139's Report (``FITTED``).

Wired: STANDALONE (order 0139 step 3; with ``certify`` behind ``CB_FIRM_TYPED``).
"""
from __future__ import annotations

import re

from . import words as W

__wiring__ = "STANDALONE"

PROPOSER = "the typed binder (rules)"
KINDS = [  # (regex on the folded question, the types it takes); the first that matches is the kind asked
    (r"^(?:who|qui)\b|\bto whom\b|\ba qui\b", {"person", "org"}),
    (r"\bhow many\b|\bcombien de\b", {"number"}),
    (r"\bhow much\b|\bcombien\b|\bwhat (?:was |is )?(?:the )?(?:fee|rate|price|amount|total|cost)\b|"
     r"\bquel(?:le)? (?:est |etait )?(?:le |la )?(?:taux|prix|montant|tarif|cout)\b", {"amount"}),
    (r"^(?:when|quand)\b|\bwhat date\b|\bwhich date\b|\bquelle date\b|\bwhat year\b|\bsince when\b", {"date"}),
    (r"\b(?:status|statut|etat)\b|\bwhere does .* stand\b|\bou en est\b", {"status"}),
]
FRAMING = {"currently", "actuellement", "recorded", "enregistre", "according", "selon", "register", "registre",
           "listed", "file", "files", "fichier", "fichiers", "our", "notre", "nos", "firm", "entreprise"}
FITTED = ("the row whose key is the mention, over rows that mention it", "never the key as the attribute",
          "a named header fixes the attribute (a type mismatch refuses)",
          "one key, several rows: the row whose other cells the question names (r2-045, r3-061)")


def kind_of(question: str) -> set[str] | None:
    f = W.fold(question)
    for rx, types in KINDS:
        if re.search(rx, f):
            return types
    return None


def _named(f: str, name: str) -> bool:
    return len(name) >= 3 and re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", f) is not None


def bind(typed, question: str) -> dict:
    """{"bound": True, "plan", "triple", "row", "cell", "kind", "proposer"} or {"bound": False, "why"}."""
    from cubbyllm.reasoning.planner import QuestionPlan, Triple
    f = W.fold(question)
    want = kind_of(question)
    content = set(W.ask(question)["content"])
    own = [r for r in typed.rows if r["key"] and _named(f, W.fold(r["key"]))]
    if len({(r["file"], r["key"]) for r in own}) > 1 and len({W.fold(r["key"]) for r in own}) > 1:
        return {"bound": False, "why": "two_things"}
    rows = own or [r for r in typed.rows if any(_named(f, a) for a in r["aliases"])]
    if not rows:
        return {"bound": False, "why": "no_thing"}
    if len({W.fold(r["key"]) for r in rows}) > 1:
        return {"bound": False, "why": "two_things"}
    if len(rows) > 1:                                    # one key, several rows (a person's trainings, r2-045): the
        k = W.fold(rows[0]["key"])                       # thing is the row whose other cells the question also names
        named_rows = [r for r in rows if any(_named(f, a) for a in r["aliases"] - {k})]
        if len(named_rows) == 1:
            rows = named_rows
        elif len({r["file"] for r in rows}) == len(rows) and not named_rows:
            pass                                         # one row a file: the same thing in each (a disagreement)
        else:
            return {"bound": False, "why": "two_rows_of_one_key"}
    named = {w for r in rows for a in ({W.fold(r["key"])} | r["aliases"]) if _named(f, a) for w in W.bag(a)}
    named |= {w for r in rows for w in W.bag(r["cells"][0]["header"] if r["cells"] else "")}   # the thing's own table:
    named |= {w for r in rows for w in W.bag(r["file"].replace("/", " ").replace("_", " ").rsplit(".", 1)[0])}  # "project"
    named_words = {w for w in content if W.stem(w) in named or w in named}
    free = content - named_words
    cands = [(r, c) for r in rows for c in r["cells"][1:] if any(W.found(w, W.bag(c["header"])) for w in free)]
    if cands:
        if want is not None:
            cands = [(r, c) for r, c in cands if c["type"] in want]
            if not cands:
                return {"bound": False, "why": "type_of_named_header"}
    elif want is not None:
        cands = [(r, c) for r in rows for c in r["cells"][1:] if c["type"] in want]
    if not cands:
        return {"bound": False, "why": "no_attribute"}
    if len({W.fold(c["header"]) for _r, c in cands}) > 1:
        return {"bound": False, "why": "two_attributes"}
    row, cell = cands[0]
    used = named_words | {w for w in content if W.found(w, W.bag(cell["header"]))}
    left = [w for w in content - used if w not in FRAMING and not _kind_word(w, want)]
    if left:
        return {"bound": False, "why": "word_left_over", "left": sorted(left)}
    header, key = cell["header"], row["key"]
    plan = QuestionPlan(relations=[None], tail=f"{header.lower()} of {key}", n_hop=1)
    return {"bound": True, "plan": plan, "triple": Triple(obj=cell["value"], rel=header.lower(), subj=key),
            "row": row, "rows": rows, "cell": cell, "kind": sorted(want) if want else None, "proposer": PROPOSER}


def _kind_word(word: str, want: set[str] | None) -> bool:
    """A content word that only says the kind asked ("date" in "what date", "status" with no Status column named)."""
    kinds = {"date", "year", "annee", "status", "statut", "etat", "amount", "montant", "number", "numero", "much",
             "many", "combien", "fee", "cost", "price", "rate"}
    return want is not None and W.stem(word) in {W.stem(k) for k in kinds}
