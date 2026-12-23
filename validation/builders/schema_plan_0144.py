"""The schema-planning bench's generator (order 0144; Cowork 2026-12-23 18:15 and 18:21).

    python validation/builders/schema_plan_0144.py --split dev --n 4000 --seed 1
    python validation/builders/schema_plan_0144.py --split test --n 600 --seed 2

Invented firms (``schema_plan_vocab_0144.TRADES``), half of them French-first, each with 8 to 20 tables, look-alikes
among them (copies sharing headers and keys). A sample hands the whole firm's schema as the typed path mounts it, a
question, and the plan the typed path would certify (subject = the row's key, relation = the header, two hops for a
join) or a refusal with its reason. The truth comes from the generator, which placed every value; ``answer`` and
``place`` are what the VM must find there. Tables only (documents come later, as their own family).

The hold-out is by whole families: the test side's question families (Q3 the row by its name, Q6 a noun phrase or an
imperative), trades and header wordings are never generated on the dev side, and the other way round; ``generate``
refuses a crossing. A refusal sample is a family's surface form with no plan. Files go to ``$CUBBY_DATASETS``.

Wired: STANDALONE (a data builder; the bench reads its files).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(1, str(pathlib.Path(__file__).resolve().parents[2]))
import schema_plan_vocab_0144 as V  # noqa: E402

__wiring__ = "STANDALONE"

FAMILIES = {"dev": ["Q1", "Q2", "Q4", "Q5"], "test": ["Q3", "Q6"]}
REFUSALS = ["no_thing", "no_attribute", "two_things", "two_attributes", "kind_not_asked"]
NAME_CONCEPTS = ("name_person", "name_org", "name_item")


def col(i: int) -> str:
    s, i = "", i + 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def strip_accents(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _name(rng, words=2) -> str:
    return " ".join(("".join(rng.choice(V.SYL) for _ in range(rng.randint(2, 3)))).capitalize() for _ in range(words))


def _value(rng, concept: str, lang: str, keys: dict) -> str:
    kind = V.CONCEPTS[concept][0]
    if concept == "name_org":
        return f"{_name(rng, 1)} {rng.choice(V.ORG_TAIL_EN if lang == 'en' else V.ORG_TAIL_FR)}"
    if kind == "person":
        return _name(rng)
    if concept == "name_item":
        return f"{rng.choice(keys['items'])} {rng.choice(V.SYL).upper()}{rng.randint(1, 9)}"
    if concept == "supplier_ref":
        return rng.choice(keys["S"]) if keys["S"] else "S-100"
    if concept == "client_ref":
        return rng.choice(keys["C"]) if keys["C"] else "C-100"
    if kind == "date":
        return f"20{rng.randint(19, 26)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
    if kind == "amount":
        return f"{rng.randint(20, 9000)}"
    if kind == "number":
        return str(rng.randint(1, 60))
    if kind == "status":
        return rng.choice(V.STATUS_EN if lang == "en" else V.STATUS_FR)
    if kind == "id":
        return f"{rng.choice('ABDGHJ')}{rng.randint(10, 99)}-{rng.randint(1000, 9999)}"
    if concept == "role":
        return rng.choice(V.ROLE_EN if lang == "en" else V.ROLE_FR)
    if concept == "department":
        return rng.choice(V.DEPT_EN if lang == "en" else V.DEPT_FR)
    if concept == "city":
        return rng.choice(V.CITY)
    if concept == "phone":
        return f"555-{rng.randint(1000, 9999)}"
    if concept == "email":
        return f"{rng.choice(V.SYL)}{rng.choice(V.SYL)}@example.test"
    return _name(rng, 1).lower()


def make_firm(rng, trade: str, lang: str, split: str) -> dict:
    """{"trade", "lang", "tables": [{"file", "type", "headers": [{"name", "kind", "concept"}], "key", "rows"}]}."""
    _en, _fr, items, services, extra = V.TRADES[trade]
    types = ["staff", "contractors", "clients", "clients_archive", "suppliers", "inventory", "orders", "invoices", "rates"]
    types += extra
    copies = rng.choices(["staff", "clients", "inventory", "orders", "invoices", "suppliers", "contractors"],
                         k=rng.randint(0, 11 - len(extra)))  # 8 to 20 tables, look-alikes among them
    keys = {"S": [], "C": [], "items": items}
    tables = []
    for n, t in enumerate(types + copies):
        (stem_en, stem_fr), (key_en, key_fr), prefix, concepts = V.TABLES[t]
        stem = stem_en if lang == "en" else stem_fr
        if n >= len(types):
            stem += rng.choice(["_2024", "_north", "_old", "_site2"]) if lang == "en" else rng.choice(["_2024", "_nord", "_ancien", "_site2"])
        heads = [{"name": key_en if lang == "en" else key_fr, "kind": "id" if prefix else "text", "concept": "key"}]
        for c in concepts:
            wordings = V.split_half(V.CONCEPTS[c][1 if lang == "en" else 2], split)
            heads.append({"name": rng.choice(wordings), "kind": V.CONCEPTS[c][0], "concept": c})
        if rng.random() < 0.2:                           # an invented column word, about one table in five
            heads.append({"name": _name(rng, 1), "kind": "text", "concept": "invented"})
        rows = []
        reuse = [r[0] for tb in tables if tb["type"] == t for r in tb["rows"]]
        for i in range(rng.randint(3, 6)):
            if prefix:
                key = rng.choice(reuse) if reuse and rng.random() < 0.4 else f"{prefix}-{rng.randint(100, 999)}"
            else:
                key = rng.choice(services).capitalize() + (f" {i + 1}" if i else "")
            rows.append([key] + [_value(rng, h["concept"], lang, keys) if h["concept"] != "invented" else _name(rng, 1).lower()
                                 for h in heads[1:]])
        seen, uniq = set(), []                           # one key once per table
        for r in rows:
            if r[0] not in seen:
                seen.add(r[0])
                uniq.append(r)
        if t == "suppliers":
            keys["S"] += [r[0] for r in uniq]
        if t == "clients":
            keys["C"] += [r[0] for r in uniq]
        tables.append({"file": stem + ".csv", "type": t, "headers": heads, "key": heads[0]["name"], "rows": uniq})
    return {"trade": trade, "lang": lang, "tables": tables}


def _rows_of(firm, key):
    return [(tb, r) for tb in firm["tables"] for r in tb["rows"] if r[0] == key]


def _plan(tb, r, j, hops=None) -> dict:
    h = tb["headers"][j]
    return {"subject": r[0], "relation": h["name"], "file": tb["file"], "kind": [h["kind"]], "hops": hops or []}


T, WHEN, NOT_NOUNS = V.T, V.WHEN, V.NOT_NOUNS


def _word(h: dict, q_lang: str, s_lang: str, split: str, rng) -> str:
    """The header as the question names it: itself in the schema's language, else the concept's other wording."""
    if q_lang == s_lang or h["concept"] in ("key", "invented"):
        return h["name"]
    return rng.choice(V.split_half(V.CONCEPTS[h["concept"]][1 if q_lang == "en" else 2], split))


def _pick(rng, firm, want=None):
    """A row whose key is unique in the firm, and a column of it (a concept in ``want`` when given)."""
    cands = [(tb, r, j) for tb in firm["tables"] for r in tb["rows"] if len(_rows_of(firm, r[0])) == 1
             for j, h in enumerate(tb["headers"]) if j and (want is None or h["concept"] in want)]
    return rng.choice(cands) if cands else None


def _answerable(rng, firm, fam, q_lang, split):
    s_lang = firm["lang"]
    fr = 1 if q_lang == "fr" else 0
    if fam == "Q5":
        got = _pick(rng, firm, ("client_ref", "supplier_ref"))
        if not got:
            return None
        tb, r, j = got
        far = [(t2, r2) for t2, r2 in _rows_of(firm, r[j]) if t2["type"] in ("clients", "suppliers")]
        if len(_rows_of(firm, r[j])) != 1 or not far:
            return None
        t2, r2 = far[0]
        nj = next(i for i, h in enumerate(t2["headers"]) if h["concept"] == "name_org")
        q = rng.choice(T[fam][fr]).format(h=_word(tb["headers"][j], q_lang, s_lang, split, rng), k=r[0])
        return q, _plan(t2, r2, nj, hops=[_plan(tb, r, j)]), r2[nj], (t2, r2, nj)
    want = {"Q2": [c for c in V.CONCEPTS if c not in NAME_CONCEPTS], "Q4": ["status"]}.get(fam)
    got = _pick(rng, firm, want)
    if not got:
        return None
    tb, r, j = got
    h = tb["headers"][j]
    fill = {"h": _word(h, q_lang, s_lang, split, rng), "k": r[0]}
    if fam == "Q2":                                      # a noun that asks the concept ("Which extension…")
        nouns = [w for w in V.CONCEPTS[h["concept"]][4 if fr else 3] if w not in NOT_NOUNS]
        if not nouns:
            return None
        fill["a"] = rng.choice(nouns)
    if fam == "Q4":
        fill["v"] = rng.choice(V.STATUS_FR if fr else V.STATUS_EN)
    if fam == "Q3":
        nj = [i for i, x in enumerate(tb["headers"]) if x["concept"] in NAME_CONCEPTS and i != j]
        names = [r2[nj[0]] for t2 in firm["tables"] for r2 in t2["rows"] if nj and t2 is tb] if nj else []
        if not nj or names.count(r[nj[0]]) != 1:
            return None
        fill["n"] = r[nj[0]]
    return rng.choice(T[fam][fr]).format(**fill), _plan(tb, r, j), r[j], (tb, r, j)


def _refusal(rng, firm, fam, q_lang, split, why):
    s_lang, fr = firm["lang"], 1 if q_lang == "fr" else 0
    frames = T[fam][fr] if fam in ("Q1", "Q6") else T["Q1"][fr]
    got = _pick(rng, firm)
    if not got:
        return None
    tb, r, j = got
    h, k = _word(tb["headers"][j], q_lang, s_lang, split, rng), r[0]
    if why == "no_thing":
        k = f"{r[0].split('-')[0]}-{rng.randint(1000, 1999)}" if "-" in r[0] else _name(rng)
    elif why == "no_attribute":
        held = {x["concept"] for t2, _r in _rows_of(firm, r[0]) for x in t2["headers"]}
        absent = [c for c in V.CONCEPTS if c not in held]
        h = rng.choice(V.split_half(V.CONCEPTS[rng.choice(absent)][2 if fr else 1], split))
    elif why == "two_things":
        shared = [(t1, r1, i) for t1 in firm["tables"] for r1 in t1["rows"] if len(_rows_of(firm, r1[0])) > 1
                  for i, x in enumerate(t1["headers"]) if i and x["concept"] not in ("invented",)
                  and len({rr[[y["name"] for y in tt["headers"]].index(x["name"])] for tt, rr in _rows_of(firm, r1[0])
                           if x["name"] in [y["name"] for y in tt["headers"]]}) > 1]
        if not shared:
            return None
        t1, r1, i = rng.choice(shared)
        h, k = _word(t1["headers"][i], q_lang, s_lang, split, rng), r1[0]
    elif why == "two_attributes":
        c = tb["headers"][j]["concept"]
        if c in ("key", "invented") or not V.CONCEPTS[c][3]:
            return None
        other = [w for w in V.split_half(V.CONCEPTS[c][1 if s_lang == "en" else 2], split) if w != tb["headers"][j]["name"]]
        if not other:
            return None
        tb["headers"].append({"name": rng.choice(other), "kind": tb["headers"][j]["kind"], "concept": c})
        for row in tb["rows"]:
            row.append(_value(rng, c, s_lang, {"S": [], "C": [], "items": ["item"]}))
        h = rng.choice(V.CONCEPTS[c][4 if fr else 3])
    elif why == "kind_not_asked":
        if tb["headers"][j]["kind"] != "text":
            return None
        frames = WHEN[fr]
    fill = {"h": h, "k": k, "n": k}
    return rng.choice(frames).format(**fill)


def _axes(rng, q: str, q_lang: str) -> str:
    if q_lang == "fr" and rng.random() < 0.3:
        q = strip_accents(q)
    return q.lower() if rng.random() < 0.15 else q


def generate(split: str, n: int, seed: int, family: str | None = None, trade: str | None = None):
    """``n`` samples of one side; a test family or trade on the dev side (or the other way) refuses."""
    if family is not None and family not in FAMILIES[split]:
        raise ValueError(f"family {family} is not on the {split} side")
    trades = V.DEV_TRADES if split == "dev" else V.TEST_TRADES
    if trade is not None and trade not in trades:
        raise ValueError(f"trade {trade} is not on the {split} side")
    rng, out, firm = random.Random(seed), [], None
    while len(out) < n:
        if firm is None or rng.random() < 0.1:
            firm = make_firm(rng, trade or rng.choice(trades), rng.choice(["en", "fr"]), split)
        q_lang = firm["lang"] if rng.random() < 0.7 else ("fr" if firm["lang"] == "en" else "en")
        fam = family or rng.choice(FAMILIES[split])
        work = json.loads(json.dumps(firm))
        plan = answer = place = refusal = None
        if rng.random() < 0.3:
            refusal = rng.choice(REFUSALS)
            q = _refusal(rng, work, fam, q_lang, split, refusal)
        else:
            got = _answerable(rng, work, fam, q_lang, split)
            q = got and got[0]
            if got:
                plan, answer, (tb, r, j) = got[1], got[2], got[3]
                place = {"file": tb["file"], "cell": f"{col(j)}{tb['rows'].index(r) + 2}"}
        if not q:
            continue
        q = _axes(rng, q, q_lang)
        schema = {"tables": [{"file": t["file"], "headers": [{"name": h["name"], "kind": h["kind"]} for h in t["headers"]],
                              "key": t["key"], "rows": t["rows"]} for t in work["tables"]]}
        sid = hashlib.sha256(f"{split}{seed}{len(out)}{q}".encode()).hexdigest()[:12]
        out.append({"id": f"{split}-{sid}", "family": fam, "trade": work["trade"], "schema_lang": work["lang"],
                    "q_lang": q_lang, "cross": q_lang != work["lang"], "schema": schema, "question": q, "plan": plan,
                    "refusal": refusal, "answer": answer, "place": place})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--split", choices=("dev", "test"), required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", default=None, help="default: $CUBBY_DATASETS/schema_plan_0144/<split>.jsonl")
    a = ap.parse_args(argv)
    from cubbyllm.local_paths import value
    out = pathlib.Path(a.out or pathlib.Path(value("CUBBY_DATASETS")) / "schema_plan_0144" / f"{a.split}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = generate(a.split, a.n, a.seed)
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8")
    out.write_bytes(data)
    print(json.dumps({"split": a.split, "n": len(rows), "sha256": hashlib.sha256(data).hexdigest(), "file": out.name}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
