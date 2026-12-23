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
    (r"^(?:has|have|is|are|was|were|does|did)\b|^est-ce\b", {"status", "text"}),   # a yes or no (YESNO)
]
YESNO = {"status", "text"}
FRAMING = {"show", "shows", "say", "says", "give", "gives", "indicate", "indicates", "indique", "indiquent", "prevu",
           "prevus", "prevue", "prevues",                # how a file is asked about (fitted rule 17)
           "currently", "actuellement", "recorded", "enregistre", "according", "selon", "register", "registre",
           "listed", "file", "files", "fichier", "fichiers", "our", "notre", "nos", "firm", "entreprise"}
FITTED = ("the row whose key is the mention, over rows that mention it", "never the key as the attribute",
          "a named header fixes the attribute (a type mismatch refuses)",
          "one key, several rows: the row whose other cells the question names (r2-045, r3-061)",
          "a name inside a longer name named is no mention (r2-002)",
          "the codes inside a name, and the name without them, are aliases (r2-015, r2-020)",
          "a year under a header that is not money is a date (r2-003)",
          "one key's rows in different files are one thing in several tables (r2-013, r3-064)",
          "a column word the kind list holds counts for the attribute (r2-025)",
          "a yes or no asks the row's status (r2-024)",
          "a join: the named id followed to its one row, its name the answer (r3-076)",
          "the kind's own words are never left over; a yes or no names its value (r2-015, r2-024)",
          "a document fact of the same thing, kind and unit is a second value (across.py; Cowork 16:19)",
          "a row named by its words: every word and number of its name, the longest name, none left over (Cowork 16:26)",
          "the glossary: running and runs with lead, due and echeance with deadline (r4-183, r4-185, r4-186)",
          "a closed list of framing words: show, say, give, indicate, prevu (r4-181, r4-184)",
          # written after seeing a spent round's rows, but not listed here until Cowork's count of 17:04:
          "a yes or no binds the one cell whose value it names, else a status or text cell (A068)",
          "a key inside a longer named key is no mention (rule 14's read)",
          "the question's unit agrees with the row's, or it refuses (rule 14's read)",
          "the table's own words name a column only when no other word does (rule 14's read)",
          "typed_passage: a date span must be a date (round 5's configuration (b))",
          # after round 6 (Cowork 17:04):
          "excused means enforced: a kind word is used only when the answer's cell must have that kind (r6-010)",
          "no echo: a value the question itself names is refused, a yes or no aside (certify, r6-010)",
          "the key can be asked when the row is named another way; the header covering most words wins (r6-010)",
          "the glossary: number with no, num, numero (r6-010)")


def _own_names(r: dict) -> set[str]:
    """The names of the thing itself (its key and the aliases of its key cell), which every row of it shares."""
    first = r["cells"][0]["value"] if r["cells"] else r["key"]
    from .typed import _aliases
    return _aliases(first) | {W.fold(r["key"])}


_NUM = __import__("re").compile(r"\d+(?:[.,]\d+)?")


def _numbers(text: str) -> set[str]:
    return {n.replace(",", ".") for n in _NUM.findall(text or "")}


def _name_words(name: str) -> set[str]:
    return {w for w in W.bag(name) if not any(ch.isdigit() for ch in w) and len(w) >= 2} - W.STOP


def _by_words(typed, question: str) -> list[dict]:
    """Fitted rule 15 (Cowork 16:26): rows whose name's every content word (through the glossary) and every number is
    in the question; the longest fully named name wins; one name left, or none. The leftover rule still applies."""
    qb, qn = W.bag(question), _numbers(question)
    hits = []
    for r in typed.rows:
        words = _name_words(r["key"])
        if len(words) >= 2 and all(W.found(w, qb) for w in words) and _numbers(r["key"]) <= qn:
            hits.append((r, words))
    longest = [(r, w) for r, w in hits if not any(w < w2 for _r2, w2 in hits)]
    names = {W.fold(r["key"]) for r, _w in longest}
    return [r for r, _w in longest] if len(names) == 1 else []


def _by_alias(typed, f: str) -> list[dict]:
    """Rows named by an alias; a name inside a longer one named ("Saint-Rémi" in "Saint-Rémi Hydro") is no mention."""
    hits = [(r, a) for r in typed.rows for a in r["aliases"] if _named(f, a)]
    names = {a for _r, a in hits}
    longest = {a for a in names if not any(a != b and _named(b, a) for b in names)}
    return [r for r in {id(r): r for r, a in hits if a in longest}.values()]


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
    asked = W.ask(question)
    content = set(asked["content"]) | set(asked["types"])  # "paid" in "when was it paid": a column word
    own = [r for r in typed.rows if r["key"] and _named(f, W.fold(r["key"]))]
    keys = {W.fold(r["key"]) for r in own}               # a key inside a longer key named is no mention ("Surveyor")
    own = [r for r in own if not any(k != W.fold(r["key"]) and _named(k, W.fold(r["key"])) for k in keys)]
    if len({(r["file"], r["key"]) for r in own}) > 1 and len({W.fold(r["key"]) for r in own}) > 1:
        return {"bound": False, "why": "two_things"}
    rows = own or _by_alias(typed, f)
    by_words = False
    if not rows:
        rows = _by_words(typed, question)
        by_words = bool(rows)
        if rows and _numbers(question) - set().union(*(_numbers(r["key"]) for r in rows)):
            return {"bound": False, "why": "number_left_over"}
    if not rows:
        return bind_fact(typed, question, f, want, content)
    if len({W.fold(r["key"]) for r in rows}) > 1:
        return {"bound": False, "why": "two_things"}
    if len(rows) > 1:                                    # one key, several rows of one file (a person's trainings,
        k = W.fold(rows[0]["key"])                       # r2-045): the row whose other cells the question also names;
        keep = []                                        # rows in different files are one thing in several tables
        for file in dict.fromkeys(r["file"] for r in rows):
            mine = [r for r in rows if r["file"] == file]
            if len(mine) > 1:
                mine = [r for r in mine if any(_named(f, a) for a in r["aliases"] - {k} - _own_names(r))]
                if len(mine) != 1:
                    return {"bound": False, "why": "two_rows_of_one_key"}
            keep += mine
        rows = keep
    named = {w for r in rows for a in ({W.fold(r["key"])} | r["aliases"]) if _named(f, a) for w in W.bag(a)}
    named |= {w for r in rows for w in W.bag(r["key"])}  # the thing's own name ("level" in "the level L-1")
    table = {w for r in rows for w in W.bag(r["cells"][0]["header"] if r["cells"] else "")}   # the thing's own table:
    table |= {w for r in rows for w in W.bag(r["file"].replace("/", " ").replace("_", " ").rsplit(".", 1)[0])}  # "project"
    thing_words = {w for w in content if W.found(w, named)}    # through the glossary too ("facture", "projet")
    table_words = {w for w in content if W.found(w, table)}    # used, but still free to name a column ("rate card")
    named_words = thing_words | table_words
    start = 1 if own else 0                              # the key can be asked when the row is named another way
    free = content - named_words                         # the table's own words name a column only when no other
    cands = _by_header(rows, free, start)
    if not cands:                                        # word does ("rate" in rate_card and "Rate (CAD)")
        free = content - thing_words
        cands = _by_header(rows, free, start)
    if want == YESNO:                                    # a yes or no: the one cell whose value it names, if one
        said = [(r, c) for r in rows for c in r["cells"][1:] if any(W.found(w, W.bag(c["value"])) for w in free)]
        if len({W.fold(c["header"]) for _r, c in said}) == 1:
            cands = said
    hop = None
    if cands:
        if want is not None:
            typed_ok = [(r, c) for r, c in cands if c["type"] in want]
            if not typed_ok:
                hop = _join(typed, cands, want)
                if hop is None:
                    return {"bound": False, "why": "type_of_named_header"}
                typed_ok = [hop["via"]]
            cands = typed_ok
    elif want is not None:
        cands = [(r, c) for r in rows for c in r["cells"][1:] if c["type"] in want]
    if not cands:
        return {"bound": False, "why": "no_attribute"}
    if len({W.fold(c["header"]) for _r, c in cands}) > 1:
        return {"bound": False, "why": "two_attributes"}
    row, cell = cands[0]
    used = named_words | {w for w in content if W.found(w, W.bag(cell["header"]))}
    if want is not None:                                 # excused means enforced: a kind word is used only when the
        used |= set(asked["types"])                      # answer's cell must have that kind (r6-010)
    if want == YESNO:                                    # a yes or no names the value it asks about ("complete")
        used |= {w for w in content if W.found(w, W.bag(cell["value"]))}
    used |= _source_words(typed, content)
    if cell["type"] == "amount":                         # the question's unit agrees with the row's, or it refuses
        from . import across
        q_unit = across.unit_of(question)
        if q_unit != "fixed" and q_unit != across._row_unit(row, cell):
            return {"bound": False, "why": "unit_differs"}
        used |= {w for w in content if W.fold(w) in across.UNIT_WORDS}
    left = [w for w in content - used if w not in FRAMING and not _kind_word(w, want)]
    if left:
        return {"bound": False, "why": "word_left_over", "left": sorted(left)}
    header, key = cell["header"], row["key"]
    first = Triple(obj=cell["value"], rel=header.lower(), subj=key)
    if hop is not None:                                  # a join: the id, then its own row's name; each hop certified
        far, name = hop["row"], hop["cell"]
        second = Triple(obj=name["value"], rel=name["header"].lower(), subj=far["key"])
        plan = QuestionPlan(relations=[None, None], tail=f"{name['header'].lower()} of {header.lower()} of {key}", n_hop=2)
        return {"bound": True, "plan": plan, "triple": second, "chain": [(first, row, cell), (second, far, name)],
                "row": far, "rows": [far], "cell": name, "kind": sorted(want), "proposer": PROPOSER, "question": question}
    plan = QuestionPlan(relations=[None], tail=f"{header.lower()} of {key}", n_hop=1)
    return {"bound": True, "plan": plan, "triple": first, "question": question,
            "row": row, "rows": rows, "cell": cell, "kind": sorted(want) if want else None, "proposer": PROPOSER}


def _by_header(rows, free: set[str], start: int) -> list:
    """The cells whose header the free words name; the header covering the most of them wins ("client number":
    "Client no" over "Client"); a tie stays a tie (two attributes)."""
    scored = [(sum(W.found(w, W.bag(c["header"])) for w in free), r, c) for r in rows for c in r["cells"][start:]]
    best = max((s for s, _r, _c in scored), default=0)
    return [(r, c) for s, r, c in scored if s and s == best]


def _join(typed, cands, want) -> dict | None:
    """The one named cell that is an id, followed to the one row it keys, whose name (its second cell) is the kind."""
    ids = [(r, c) for r, c in cands if c["type"] == "id"]
    if len(ids) != 1:
        return None
    r, c = ids[0]
    far = [x for x in typed.row_of(c["value"]) if x["file"] != r["file"] and len(x["cells"]) > 1]
    if len(far) != 1 or far[0]["cells"][1]["type"] not in want:
        return None
    return {"via": (r, c), "row": far[0], "cell": far[0]["cells"][1]}


def _kind_word(word: str, want: set[str] | None) -> bool:
    """A content word that only says the kind asked ("date" in "what date", "status" with no Status column named)."""
    kinds = {"date", "year", "annee", "status", "statut", "etat", "amount", "montant", "number", "numero", "much",
             "many", "combien", "fee", "cost", "price", "rate"}
    return want is not None and W.stem(word) in {W.stem(k) for k in kinds}


_DOC_STOP = {"the", "and", "of", "de", "la", "le", "du", "des", "et", "en", "md", "txt", "pdf", "docx", "2025", "2026",
             "fr", "en"}


def bind_fact(typed, question: str, f: str, want, content: set[str]) -> dict:
    """Coverage step 1 (Cowork, 2026-12-23): a document's "Label: value" facts as the thing. The thing: the one
    document whose name's words (its file name, dates and file kinds aside) the question names, at least two of them;
    the attribute: one of its labels, through the glossary, of the kind asked; no word left over, as for rows."""
    from cubbyllm.reasoning.planner import QuestionPlan, Triple
    docs: dict[str, set[str]] = {}
    for x in typed.facts:
        docs.setdefault(x["file"], {w for w in x["doc"] if w not in _DOC_STOP and not w.isdigit()})
    hits = {d: {w for w in words if W.found(w, W.bag(f))} for d, words in docs.items()}
    hits = {d: ws for d, ws in hits.items() if len(ws) >= 2 and len(ws) >= len(docs[d]) - 1}
    if not hits:
        return {"bound": False, "why": "no_thing"}
    best = max(len(ws) for ws in hits.values())
    top = [d for d, ws in hits.items() if len(ws) == best]
    if len(top) != 1:
        return {"bound": False, "why": "two_things"}
    doc = top[0]
    named = {w for w in content if any(W.found(w, {x}) for x in hits[doc])}
    free = content - named
    facts = [x for x in typed.facts if x["file"] == doc and any(W.found(w, W.bag(x["label"])) for w in free)]
    if want is not None:
        facts = [x for x in facts if x["type"] in want]
    labels = {W.fold(x["label"]) for x in facts}
    if not facts:
        return {"bound": False, "why": "no_attribute"}
    if len(labels) > 1:
        return {"bound": False, "why": "two_attributes"}
    fact = facts[0]
    used = named | {w for w in content if W.found(w, W.bag(fact["label"]))}
    left = [w for w in content - used if w not in FRAMING and not _kind_word(w, want)]
    if left:
        return {"bound": False, "why": "word_left_over", "left": sorted(left)}
    name = doc.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " ")
    cell = {"header": fact["label"], "value": fact["value"], "type": fact["type"], "place": fact["place"]}
    row = {"file": doc, "key": name, "aliases": set(), "cells": [cell]}
    plan = QuestionPlan(relations=[None], tail=f"{fact['label'].lower()} of {name}", n_hop=1)
    return {"bound": True, "plan": plan, "triple": Triple(obj=fact["value"], rel=fact["label"].lower(), subj=name),
            "row": row, "rows": [row], "cell": cell, "kind": sorted(want) if want else None, "proposer": PROPOSER,
            "question": question,
            "thing": "document"}


def _source_words(typed, content: set[str]) -> set[str]:
    """The words naming a source ("according to the fee schedule"): one file's name, two or more of its words named."""
    files = {r["file"] for r in typed.rows} | {f["file"] for f in typed.facts}
    hits = []
    for p in files:
        name = {w for w in W.bag(p.rsplit("/", 1)[-1].rsplit(".", 1)[0].replace("_", " ")) if not w.isdigit()}
        got = {w for w in content if W.stem(w) in name or w in name}
        if len(got) >= 2:
            hits.append(got)
    return hits[0] if len(hits) == 1 else set()
