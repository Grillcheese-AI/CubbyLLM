"""validation/typed_estimate_0139.py -- order 0139's design note: how far a typed reading reaches on the spent rounds.

A prototype of the reading Cowork asked for (2026-12-23 15:40), to estimate before any production code:
1. **Files typed when read.** Every table row keyed by its first cell, its name-like cells as aliases. Each cell typed:
   date, amount, id, person, organisation, status, number, text. People and organisations come from the firm's own
   directory and client and supplier tables. "Label: value" lines become facts of their document, typed the same way.
2. **The question read into three parts:** the kind asked (who, when, how much, which id or number, what status), the
   thing (exactly one row's alias, or one document's name, in the question), and the attribute (exactly one header or
   label, through the glossary).
3. **It binds only when all three do, no content word is left over, and the value's type is the type asked.**
For each N and M row of a spent round it reports bound or not, and whether the bound place is the key's place (right)
or another (a wrong answer, had it spoken). Run with ``CB_FIRM_GLOSSARY=1``; it reads run 2's files.

    python validation/typed_estimate_0139.py --set <round file or test> [--set ...] --out <log.json>
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
__wiring__ = "STANDALONE"

RUN2 = ROOT / "validation" / "firm_0139" / "firm_run2"
ID = re.compile(r"^[A-Z]{1,4}-\d[\dA-Z-]*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$|^\d{1,2} [A-Za-zéû]+ \d{4}$")
AMOUNT = re.compile(r"^[$€]?\s?\d[\d,. ]*(?:\s?\$)?$")
KINDS = [  # (regex on the folded question, the types it takes)
    (r"^(?:who|qui)\b|\bto whom\b|\ba qui\b", {"person", "org"}),
    (r"^(?:when|quand)\b|\bwhat date\b|\bwhich date\b|\bquelle date\b|\bwhat year\b|\bin what year\b|\bsince what\b|"
     r"\bexpire\b|\bdue\b|\bdate\b", {"date"}),
    (r"\bhow much\b|\bcombien\b|\bwhat (?:was |is )?(?:the )?(?:fee|rate|price|amount|total)\b|\bquel (?:taux|prix|montant|tarif)\b|\bcost\b|"
     r"\bcoute\b|\bworth\b|\bfee\b|\brate\b", {"amount", "number"}),
    (r"\bhow many\b|\bquantity\b", {"number"}),
    (r"\b(?:status|etat|stand|where does|ou en est)\b", {"status", "text"}),
    (r"\b(?:number|numero|id|code|which (?:unit|project|invoice|client)|serial|plate|plaque|extension|email|courriel|"
     r"phone|telephone|address|adresse)\b", {"id", "number", "text"}),
]


def _cells(path: pathlib.Path):
    if path.suffix == ".csv":
        rows = list(csv.reader(open(path, encoding="utf-8")))
        return [("", rows)]
    import openpyxl
    wb = openpyxl.load_workbook(str(path), data_only=True)
    return [(ws.title, [[("" if c.value is None else str(c.value)) for c in r] for r in ws.iter_rows()]) for ws in wb]


def load(run: pathlib.Path):
    """The typed rows (one per table row) and the typed facts (one per "Label: value" line)."""
    from cubbyllm.worlds.firm import frames, readers
    from cubbyllm.worlds.firm import words as W
    tables = []
    for path in sorted(run.rglob("*")):
        if path.suffix in (".csv", ".xlsx"):
            for sheet, rows in _cells(path):
                if len(rows) > 1:
                    tables.append((path.relative_to(run).as_posix(), sheet, rows[0], rows[1:]))
    people, orgs = set(), set()
    for rel, _sh, head, rows in tables:
        h = [W.fold(x) for x in head]
        for r in rows:
            for j, v in enumerate(r):
                if j < len(h) and v and ("name" in h[j] or "contact" in h[j] or "lead" in h[j] or "manager" in h[j]):
                    (people if "staff" in rel or "contact" in h[j] or "lead" in h[j] or "manager" in h[j] else orgs).add(W.fold(v))
                if j < len(h) and v and ("client" in rel or "supplier" in rel) and j <= 1 and not ID.match(v):
                    orgs.add(W.fold(v))

    def typ(header: str, v: str) -> str:
        f, hh = W.fold(v), W.fold(header)
        if DATE.match(v.strip()):
            return "date"
        if ID.match(v.strip()):
            return "id"
        if f in people:
            return "person"
        if f in orgs:
            return "org"
        if "status" in hh or "etat" in hh:
            return "status"
        if AMOUNT.match(v.strip()):
            return "amount" if re.search(r"rate|fee|amount|price|cost|total|cad|\$", hh) else "number"
        return "text"
    rows_out = []
    for rel, sheet, head, rows in tables:
        for i, r in enumerate(rows, 2):
            key = r[0] if r else ""
            aliases = {W.fold(x) for x in r if x and len(x) >= 3 and not DATE.match(x) and not AMOUNT.match(x)}
            cells = [{"header": head[j] if j < len(head) else "", "value": v, "type": typ(head[j] if j < len(head) else "", v),
                      "ref": (f"{sheet}!" if sheet else "") + f"{chr(65 + j)}{i}"} for j, v in enumerate(r) if v]
            rows_out.append({"file": rel, "key": key, "aliases": aliases, "cells": cells})
    facts = []
    for path in sorted(run.rglob("*")):
        if path.suffix in (".md", ".txt", ".docx", ".pdf"):
            rel = path.relative_to(run).as_posix()
            doc = readers.read(path, rel)
            for k, page in enumerate(getattr(doc, "pages", []) or [], 1):
                for line in (page if isinstance(page, list) else str(page).splitlines()):
                    text = line if isinstance(line, str) else str(line)
                    f = frames.read(text)
                    if f:
                        label, value = f[0][0], f[0][1]
                        facts.append({"file": rel, "page": k if path.suffix in (".pdf", ".docx") else None,
                                      "doc": W.bag(rel.replace("/", " ").replace("_", " ").replace(".", " ")),
                                      "label": label, "value": value, "type": typ(label, value.strip())})
    return rows_out, facts


def bind(q: str, rows, facts) -> dict:
    """The typed reading's one binding for a question, or why it refuses."""
    from cubbyllm.worlds.firm import words as W
    f = W.fold(q)
    kinds = [t for rx, t in KINDS if re.search(rx, f)]
    want = kinds[0] if kinds else None
    content = set(W.ask(q)["content"])
    hits = [r for r in rows if any(len(a) >= 3 and re.search(r"\b" + re.escape(a) + r"\b", f) for a in r["aliases"])]
    thing = None
    own = [r for r in hits if r["key"] and re.search(r"\b" + re.escape(W.fold(r["key"])) + r"\b", f)]
    hits = own or hits                                   # the row whose key is the mention, over rows that mention it
    if hits:
        files = {(r["file"], r["key"]) for r in hits}
        if len(files) > 1:
            longest = max(hits, key=lambda r: max(len(a) for a in r["aliases"] if re.search(r"\b" + re.escape(a) + r"\b", f)))
            hits = [longest]
        thing = hits[0]
    if thing is None:
        return {"bound": False, "why": "no_thing"}
    used = {w for a in thing["aliases"] if re.search(r"\b" + re.escape(a) + r"\b", f) for w in W.bag(a)}
    heads = [c for c in thing["cells"][1:] if any(W.found(w, W.bag(c["header"])) for w in content - used)]   # never the key
    named = bool(heads)
    if want and named:                                   # a header named fixes the attribute: a type that is not the
        heads = [c for c in heads if c["type"] in want]  # one asked refuses (r3-076: the Client column holds C-105,
        if not heads:                                    # and "who" must not fall to the Lead column)
            return {"bound": False, "why": "type"}
    if want and not named:
        if not heads:                                    # no header named: the kind asked binds it, when one cell of
            typed = [c for c in thing["cells"][1:] if c["type"] in want]     # the row (its key aside) has that type
            heads = typed if len(typed) == 1 else []
    if len(heads) != 1:
        return {"bound": False, "why": "no_attribute" if not heads else "two_attributes"}
    cell = heads[0]
    used |= {w for w in content if W.found(w, W.bag(cell["header"]))}
    left = [w for w in content - used if not any(w in W.alts(x) for x in W.bag(cell["header"]))]
    left = [w for w in left if not re.search(r"^(?:client|project|projet|invoice|facture|year|annee|date|day|jour)$", w)]
    if left:
        return {"bound": False, "why": "word_left_over", "left": left}
    if want and cell["type"] not in want:
        return {"bound": False, "why": "type"}
    return {"bound": True, "file": thing["file"], "cell": cell["ref"], "value": cell["value"], "type": cell["type"]}


def key_places(q: dict) -> list[dict]:
    if q["kind"] == "answer":
        return q.get("at", [])
    if q["kind"] == "disagree":
        return [p for v in q.get("values", []) for p in v.get("at", [])]
    return (q.get("run2") or {}).get("at", []) if q["kind"] == "change" else []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", action="append", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows, facts = load(RUN2)
    out = {}
    for path in a.set:
        p = pathlib.Path(path)
        qs = (json.loads(p.read_text(encoding="utf-8"))["questions"] if p.suffix == ".json" else
              [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()])
        for q in qs:                                     # round 1 carries no form: a cell place makes it a cell row
            if "form" not in q and any("cell" in pl for pl in key_places(q)):
                q["form"] = "cell"
        N = [q for q in qs if q["kind"] == "answer" and q.get("form") in ("cell", "fact")]
        M = [q for q in qs if q["kind"] in ("disagree", "change") and q.get("form") in ("cell", "fact")]
        res = {}
        for name, group in (("N", N), ("M", M)):
            tally, why = collections.Counter(), collections.Counter()
            for q in group:
                b = bind(q["q"], rows, facts)
                places = key_places(q)
                if not b["bound"]:
                    tally["refused"] += 1
                    why[b["why"]] += 1
                elif any(pl.get("file") == b["file"] and pl.get("cell", "").split("!")[-1] == b["cell"].split("!")[-1]
                         for pl in places):
                    tally["bound_right_place"] += 1
                else:
                    tally["bound_other_place"] += 1
            res[name] = {"rows": len(group), **tally, "refused_by": dict(why)}
        out[p.name] = res
        print(p.name, json.dumps(res))
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
