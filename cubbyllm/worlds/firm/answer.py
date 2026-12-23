"""Order 0139: a question answered from a firm's world, with the file and its place, or "I don't know".

1. **A word the files never use** (after stems; the files' paths count) means they cannot answer: "I don't know".
2. **A table's cell:**
   - the row is found by the question's words among its cells (an entity), and every content word is found in the
     row, its headers or its file's path;
   - the column is the one whose header holds the asked noun ("the plate of ...", "which lab ..."), else an asked
     word, else a header of the asked kind (a sum: "Rate", "Amount"); the cell is not one that repeats the question
     or holds its number or code (asked 2024, a date in 2024 is not the answer), and a count or a sum is a figure;
   - a row whose first cell is the entity is preferred to one that only mentions it; two rows of one table that
     both fit mean the table does not say which: "I don't know".
3. **A fact:** a ``label: value`` line ("Chair: Helen Marsh.", "Owner: ...") whose label is the asked attribute, with
   every other asked word in its file's title, path or the page's heading (not in the sentences around it).
4. **No passage** (round 2, after round 1's kill): a sentence is scored with the gates below only to find a
   ``label: value`` line; a sentence that is not one is never served. (Round 1's passage tier: commit ``a5b8324``.)
   The gates: with its heading, half the asked words (numbers aside) and a word its file's title does not; a
   number, a code or a month asked in the line, its title or its heading; one that names another of the same kind
   is sent away (asked 2025, it says 2026); it holds an answer of the asked type.
5. **A tie refuses** (round 2, F020): two headers of a fitting row that fit the question equally, or two rows of one
   table, are "I don't know" for the whole question; no other table answers in their place.
6. **Two places that differ** (a cell against a ``label: value`` line, two cells, two lines) are both shown, each
   with its place. Two that agree are both cited. Two that cannot be compared are "I don't know".
7. **The place is read again** (``check.holds``): every place a reply would cite is read from the firm's folder
   before the reply leaves; one that no longer holds the value makes the reply "I don't know".

Nothing is generated: the reply quotes the file. The trunk never fills a gap. Developed on four rounds of questions
apart from order 0139's 200 (``validation/firm_0139/dev*_questions.jsonl``); round 2 also on round 1's spent 200.

Wired: WIRED (the command line, ``python -m cubbyllm.worlds.firm --ask``, calls ``answer``).
"""
from __future__ import annotations

import re

from . import guard, passages
from . import check, frames, words as W

__wiring__ = "WIRED"

MONEY = re.compile(r"[$€£]|\bcad\b|\bdollars?\b|\bper cent\b|%|\bpour cent\b")
UNIT = re.compile(r"\b(?:km/h|km|m|cm|mm|metres?|meters?|kilometres?|hectares?|ha|mètres?|kilomètres?)\b")
MONEY_WORDS = set("cost costs price prices charge charges fee fees rate rates amount amounts sum budget montant prix "
                  "cout couts tarif tarifs taux honoraires".split())
MEASURE_WORDS = set("distance length width height size speed longueur largeur hauteur taille".split())
SAY = {"en": {"dk": "I don't know: your files don't say.", "near": "The closest files: {}.", "differ":
              "Your files differ:", "page": "p.", "agree": "Your files agree:"},
       "fr": {"dk": "Je ne sais pas : vos fichiers ne le disent pas.", "near": "Les fichiers les plus proches : {}.",
              "differ": "Vos fichiers diffèrent :", "page": "p.", "agree": "Vos fichiers concordent :"}}


def _shape(t: str) -> str:
    return re.sub(r"[a-z]", "a", re.sub(r"\d", "9", t))


_LIST = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s")
_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_FIGURE = re.compile(r"[$€£]?\s?\d[\d ,.]*(?:\s?%|\s?(?:cad|\$))?", re.I)


class _Ctx:
    """Per question: the files' paths, titles, page headings and paragraphs, read once."""

    def __init__(self, idx):
        self.idx, self.cache = idx, {}

    def file(self, fid: int, path: str) -> list[tuple[int, int | None, str]]:
        if fid not in self.cache:
            rows = self.idx.db.execute("SELECT id, page, text, para FROM units WHERE file=? AND sheet IS NULL "
                                       "ORDER BY id", (fid,)).fetchall()
            self.cache[fid] = rows
        return self.cache[fid]

    def around(self, c: dict) -> tuple[set[str], set[str], set[str]]:
        """(the file's words: its path, its title, its Re: line; the unit's page heading, the title not counted; the
        other sentences of its paragraph)."""
        units = self.file(c["file"], c["path"])
        out = W.bag(c["path"].replace("/", " ").replace("_", " ").replace(".", " "))
        if units:
            out |= W.bag(units[0][2])
        heading, para = "", set()
        for k, (uid, page, text, p) in enumerate(units):
            if re.match(r"^(?:re|objet)\s*:", text, re.I):
                out |= W.bag(text)
            if page == c["page"] and p == c["para"] and uid != c["id"] and not _LIST.match(text) \
                    and not _LIST.match(c["text"]):            # a list's items are not each other's context
                para |= W.bag(text)
            if uid < c["id"] and k and page == c["page"] and _heading(text):
                heading = text
        return out, W.bag(heading), para


def _heading(text: str) -> bool:
    n = len(text.split())
    return (text.endswith(":") and n <= 8) or text.startswith("#") or bool(re.match(r"^\d+(?:\.\d+)*\.?\s", text)) \
        and n <= 6 or (n <= 4 and not text.endswith((".", ",", ";")))


def _known(word: str, vocab: set[str]) -> bool:
    return all(W.found(p, vocab) for p in re.findall(r"[a-z]+|\d+", word))


def _lexicon(idx) -> set[str]:
    """Every stem the active files use, their paths included (read once per index)."""
    if getattr(idx, "_lex", None) is None:
        stems = {W.stem(t) for t in idx.vocabulary()}
        for (path,) in idx.db.execute("SELECT path FROM files WHERE retired IS NULL AND skip IS NULL"):
            stems |= W.bag(path.replace("/", " ").replace("_", " ").replace(".", " "))
        idx._lex = stems
    return idx._lex


def _passages(cands, a, ctx, qwords) -> list[dict]:
    need, out = a["content"], []
    for c in cands:
        if c["sheet"] is not None or len(c["text"].split()) > 60:
            continue
        s, (doc, heading, para) = W.bag(c["text"]), ctx.around(c)
        around = doc | heading | para
        in_s = [w for w in need if W.found(w, s)]
        if not any(not W.found(w, around) for w in in_s) or not all(W.found(w, s | around) for w in need):
            continue                                    # the sentence adds a word of its own; the rest is its file's
        frame = frames.read(c["text"])
        fact = bool(frame) and any(W.found(w, W.bag(frame[0][0])) for w in need)
        if fact and not all(W.found(w, s | doc | heading) for w in need):
            continue                                    # a "Chair: ..." line: the rest is in its title, not nearby
        words = [w for w in need if w not in a["codes"]]
        if not fact and words and 2 * sum(W.found(w, s | heading) for w in words) < len(words):
            continue                                    # a sentence holds half the asked words itself, numbers aside
        if not all(W.found(w, s | doc | heading) for w in a["codes"] + a["when"]):
            continue                                    # a number, a code, a month: in the sentence or its title
        if any(not W.found(w, s) and W.tokens(c["text"]) and set(W.tokens(c["text"])) & W.same_kind(w)
               for w in a["when"]):
            continue                                    # asked about November, it says December
        if not all(W.found(w, s | heading) for w in a["head"]):
            continue                                    # "what is the X of Y": X is in the sentence or its heading
        low = W.fold(c["text"])
        if any(not W.found(code, s) and any(_shape(t) == _shape(code) and t != code for t in W.tokens(low))
               for code in a["codes"]):
            continue
        typed = [t for t in a["types"] if t in MONEY_WORDS and not W.found(t, s | around)]
        if typed and not MONEY.search(low):
            continue
        if any(t in MEASURE_WORDS and not W.found(t, s | around) for t in a["types"]) and not UNIT.search(low):
            continue
        if not W.has_type(c["text"], a["want"], qwords):
            continue
        score = len(in_s) + 0.5 * sum(W.found(t, s) for t in a["types"])
        out.append({**c, "score": score, "kind": "fact" if fact else "passage"})
    return out


def _cells(idx, cands, a, qwords) -> tuple[list[dict], bool]:
    """The fitting cells, and whether a tie was met (two headers of one row, or two rows of one table)."""
    asked = a["content"] + a["types"]
    out = []
    for c in cands:
        if c["sheet"] is None:
            continue
        cells = idx.cells(c["file"], c["sheet"], c["row"])
        vals = set().union(*(W.bag(x["value"]) for x in cells))
        heads = set().union(*(W.bag(x["header"]) for x in cells))
        path = W.bag(c["path"].replace("/", " ").replace("_", " ").replace(".", " ") + " " + c["sheet"])
        if not all(W.found(w, vals | heads | path) for w in a["content"]):
            continue
        anchors = [w for w in a["content"] if W.found(w, vals)]
        if not anchors:
            continue
        # the answer is a cell the question does not already hold: not one that repeats it, not one that holds an
        # asked number or code (a date holding the asked year; a name in an email address is fine); a count is not
        # a date
        codes = [w for w in anchors if any(ch.isdigit() for ch in w)]
        free = [x for x in cells if not W.bag(x["value"]) <= qwords
                and not any(W.found(w, W.bag(x["value"])) for w in codes)]
        if a["want"] == "number":                   # a figure, not a date or a code (P-2401)
            free = [x for x in free if _FIGURE.fullmatch(x["value"].strip()) or W.NUMBER_WORDS & set(W.tokens(x["value"]))]
        best, top = [], 0
        for x in free:
            n = sum(W.found(w, W.bag(x["header"])) for w in (a["head"] or asked))
            best, top = ([x], n) if n > top else (best + [x], top) if n == top and n else (best, top)
        money = set(a["types"]) & MONEY_WORDS or (a["want"] == "number" and {"much", "combien"} & set(a["types"]))
        if not best and a["want"] == "measure":     # a measure only from a measure's header (guard; r2-158)
            best = [x for x in free if guard.measure_head(x["header"])]
        elif not best and (a["want"] in ("date", "time") or money):      # "how much": a sum
            kind = MONEY_WORDS if a["want"] == "number" else set(W.TYPES["date"].split()) | {"due", "on", "expires"}
            best = [x for x in free if W.bag(x["header"]) & {W.stem(k) for k in kind}]
        key = any(W.found(w, W.bag(cells[0]["value"])) for w in anchors)
        if len(best) > 1:                              # two headers fit equally: kept as a tie, to refuse below
            out.append({**c, "kind": "tie", "key": key})
        if len(best) != 1:
            continue
        x = best[0]
        if a["head"] and not any(W.found(w, W.bag(x["header"]) | vals) for w in a["head"]):
            continue
        out.append({**c, "kind": "cell", "ref": x["ref"], "value": x["value"], "header": x["header"], "key": key})
    if any(x["key"] for x in out):                 # the entity's own row (its first cell) over rows that mention it
        out = [x for x in out if x["key"]]
    tied = any(x["kind"] == "tie" for x in out)   # a tie among the rows kept refuses the whole question
    out = [x for x in out if x["kind"] != "tie"]
    rows = {}
    for x in out:
        rows.setdefault((x["file"], x["sheet"]), set()).add(x["row"])
    tied = tied or any(len(r) > 1 for r in rows.values())                  # two rows of one table: it does not say which
    return out, tied


def _place(x: dict, lang: str) -> str:
    if x["kind"] == "cell":
        return f"{x['path']}, {x['sheet'] + '!' if x['sheet'] else ''}{x['ref']}"
    return f"{x['path']}, {SAY[lang]['page']} {x['page']}" if x["page"] else x["path"]


def _said(x: dict, lang: str) -> str:
    q = ("« {} »" if lang == "fr" else "\"{}\"")
    return f"{_place(x, lang)}: " + (f"{x['header']}: {x['value']}" if x["kind"] == "cell" else q.format(x["text"]))


def _value(x: dict):
    if x["kind"] == "cell":
        if _DATE.fullmatch(x["value"].strip()):
            return x["value"].strip()
        n = frames.number(x["value"])
        return n if n is not None and re.fullmatch(r"[\d,. $%-]+", x["value"]) else W.fold(x["value"])
    f = frames.read(x["text"])
    return frames.number(f[0][1]) if f and frames.number(f[0][1]) is not None else None


def _reply(kind, found, lang, near=()) -> dict:
    s = SAY[lang]
    if kind == "dont_know":
        text = s["dk"] + (" " + s["near"].format(", ".join(near)) if near else "")
    elif kind == "answer":
        text = _said(found[0], lang)
    else:
        text = (s["differ"] if kind == "disagree" else s["agree"]) + " " + "; ".join(_said(x, lang) for x in found)
    at = [{"file": x["path"], **({"cell": (x["sheet"] + "!" if x["sheet"] else "") + x["ref"]} if x["kind"] == "cell"
                                 else {"page": x["page"]} if x["page"] else {})} for x in found]
    return {"kind": kind, "reply": text, "at": at, "from": sorted({x["kind"] for x in found})}


def answer(idx, question: str, lang: str = "en") -> dict:
    lang = lang if lang in SAY else "en"
    a = W.ask(question)
    vocab = _lexicon(idx)
    if not a["content"] or not all(_known(w, vocab) for w in a["content"]):
        return _reply("dont_know", [], lang)
    terms = a["content"] + a["types"] + sorted({x for w in a["content"] for x in W.alts(w)})
    cands = idx.search(terms)
    qwords = {W.stem(p) for t in W.tokens(question) for p in W.parts(t)}
    cells, tied = _cells(idx, cands, a, qwords)
    cells = [x for x in cells if guard.time_agrees(idx, question, x.get("value"))]   # "our new technician" (r3-195)
    if tied:
        return _reply("dont_know", [], lang, _near(cands))
    psg = [p for p in _passages(cands, a, _Ctx(idx), qwords)                             # round 2: no passage, but
           if (p["kind"] == "fact" or passages.keep(p, a, qwords))                       # with CB_FIRM_PASSAGES=1
           and not guard.repeats(p["text"], qwords) and not guard.superseded(idx, p, question)]  # the guards (r2-200)
    psg = guard.named_note(psg, question)                # (c): the note a question names by its day
    psg = passages.agree(psg)                            # a passage's span: the places agree, or nothing answers
    psg = sorted(psg, key=lambda x: (-x["score"], len(x["text"])))
    psg = [p for p in psg if p["score"] == psg[0]["score"]] if psg else []
    places = {(p["path"], p["page"]) for p in psg}
    if len(places) > 1 or (cells and psg):
        found = cells + psg[:1] if len(places) == 1 else cells + psg
        vals = [_value(x) for x in found]
        if any(v is None for v in vals) or len({(x["path"], x.get("page"), x.get("ref")) for x in found}) != len(found):
            return _reply("dont_know", [], lang, _near(cands))
        return _checked("agree" if len(set(vals)) == 1 else "disagree", found, lang, idx, cands)
    if len(cells) > 1:
        vals = [_value(x) for x in cells]
        return _checked("agree" if len(set(vals)) == 1 else "disagree", cells, lang, idx, cands)
    if cells or psg:
        return _checked("answer", (cells or psg)[:1], lang, idx, cands)
    return _reply("dont_know", [], lang, _near(cands))


def _checked(kind, found, lang, idx, cands) -> dict:
    """The reply only if every place it cites still holds its value in the firm's folder (``check.holds``)."""
    if all(check.holds(idx, x) for x in found):
        return _reply(kind, found, lang)
    return _reply("dont_know", [], lang, _near(cands))


def _near(cands, k: int = 3) -> list[str]:
    out = []
    for c in cands:
        if c["path"] not in out:
            out.append(c["path"])
    return out[:k]
