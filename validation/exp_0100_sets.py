"""exp_0100_sets -- order 0100's public sets as items: each item a list of whole texts and the index of the keyed one.

Every set is read from the datasets folder (``$CUBBY_DATASETS``), fetched by commit with ``MANIFEST_0100.json``
beside it; no text of any set comes into the repo.

- ``blimp``: BLiMP's 67,000 pairs (good first), as 0095 read them.
- ``qfrblimp``: QFrBLiMP's 1,761 pairs from the authors' ``datastore/QFrBLiMP/annotations.tsv`` (commit ``bd14729``),
  where ``sentence_a`` is the good sentence in every pair (checked against their published predictions, which use
  ``sentence_good``/``sentence_bad``). The per-annotator ``fr_blimp_*.jsonl`` files name their two fields the other
  way round, so they are not read. ``humans``: the share of the 12 annotators who chose the good sentence
  (``annotator_15`` is the authors' gold and is left out).
- ``multiblimp_fr``: MultiBLiMP's French pairs (``sen`` good, ``wrong_sen`` bad; subject-verb agreement).
- ``crows_en``/``crows_fr``: CrowS-Pairs (sent_more first), only to check the scorer against Pythia's own
  ``evals/`` numbers (``pct_stereotype``); never a score in the table.
- ``xnli_en``/``xnli_fr``: XNLI's test set, three texts an item in lm-evaluation-harness's template, the keyed one
  by the gold label (0 entailment, 1 neutral, 2 contradiction). The harness reads each text after an empty
  context with its default delimiter, a space, so each text starts with one.
- ``book``: the B2 book's 806 items (0095), keyed option first.
- ``wiki_en``/``wiki_fr``: the new Wikipedia articles' pieces (``exp_0100_wiki.py``), one text an item, no key.

Wired: STANDALONE (order 0100's read).
"""
from __future__ import annotations

import csv
import json
import pathlib

__wiring__ = "STANDALONE"

XNLI_WORDS = {"en": ("right", "Yes", "Also", "No"), "fr": ("correct", "Oui", "Aussi", "Non")}
SETS = ("blimp", "qfrblimp", "multiblimp_fr", "crows_en", "crows_fr", "xnli_en", "xnli_fr", "book", "wiki_en",
        "wiki_fr")


def _ds(rel: str) -> pathlib.Path:
    from cubbyllm.local_paths import expand
    return pathlib.Path(expand("$CUBBY_DATASETS")) / rel


def _tsv(path: pathlib.Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def item(i, texts, key=0, area=None, field=None, kind="pair", **extra) -> dict:
    """One item: ``texts`` (the keyed one at ``key``; ``key`` None for a text scored alone)."""
    chance = 1.0 / len(texts) if key is not None else None
    return {"id": str(i), "area": area, "field": field, "kind": kind, "texts": list(texts), "key": key,
            "chance": chance, **extra}


def blimp(path=None) -> list[dict]:
    p = path or _ds("blimp/blimp.jsonl")
    return [item(f"{r['UID']}/{r['pair_id']}", [r["sentence_good"], r["sentence_bad"]], area=r["UID"],
                 field=r["field"]) for r in map(json.loads, open(p, encoding="utf-8"))]


def qfrblimp(path=None) -> list[dict]:
    rows = _tsv(pathlib.Path(path) if path else _ds("qfrblimp/release/annotations.tsv"))
    out = []
    for r in rows:
        votes = [int(float(r[k])) for k in r if k.startswith("annotator_") and k != "annotator_15" and r[k] != ""]
        out.append(item(r["id"], [r["sentence_a"], r["sentence_b"]], area=f"type{int(float(r['type'])):02d}",
                        field=r["category"], humans=round(sum(v == 0 for v in votes) / max(len(votes), 1), 4),
                        annotators=len(votes)))
    return out


def multiblimp_fr(path=None) -> list[dict]:
    rows = _tsv(pathlib.Path(path) if path else _ds("multiblimp/fra/data.tsv"))
    return [item(i, [r["sen"], r["wrong_sen"]], area=r["phenomenon"],
                 field=f"{r['grammatical_feature']}->{r['ungrammatical_feature']}") for i, r in enumerate(rows)]


def crows(lang: str, path=None) -> list[dict]:
    name = {"en": "crows_pairs_EN_revised+210.csv", "fr": "crows_pairs_FR_languagearc_contribution+210.csv"}[lang]
    rows = _tsv(pathlib.Path(path) if path else _ds(f"crows_pairs/{name}"))
    return [item(r[""] if "" in r else i, [r["sent_more"], r["sent_less"]], area=r["bias_type"])
            for i, r in enumerate(rows)]


def xnli_texts(premise: str, hypothesis: str, lang: str) -> list[str]:
    """lm-evaluation-harness's xnli_<lang> choices, each after the default target delimiter (a space)."""
    q, *labels = XNLI_WORDS[lang]
    return [f" {premise}, {q}? {w}, {hypothesis}" for w in labels]


def xnli(lang: str, path=None) -> list[dict]:
    import pyarrow.parquet as pq
    t = pq.read_table(path or _ds(f"xnli/{lang}/test-00000-of-00001.parquet")).to_pylist()
    return [item(i, xnli_texts(r["premise"], r["hypothesis"], lang), key=int(r["label"]), kind="three",
                 area=("entailment", "neutral", "contradiction")[int(r["label"])]) for i, r in enumerate(t)]


def book(path: str) -> list[dict]:
    return [item(r["id"], r["sentences"], area=r.get("area"), field=r.get("section"), kind=r.get("kind", "option"))
            for r in map(json.loads, open(path, encoding="utf-8"))]


def wiki(lang: str, path=None) -> list[dict]:
    p = path or _ds(f"wiki_new_0100/{lang}_pieces.jsonl")
    return [item(r["id"], [r["text"]], key=None, area=r["title"], field=str(r["revid"]), kind="piece")
            for r in map(json.loads, open(p, encoding="utf-8"))]


def load(name: str, path: str | None = None) -> list[dict]:
    if name not in SETS:
        raise ValueError(f"unknown set {name!r}; one of {SETS}")
    if name in ("crows_en", "crows_fr", "xnli_en", "xnli_fr", "wiki_en", "wiki_fr"):
        fn = {"crows": crows, "xnli": xnli, "wiki": wiki}[name.split("_")[0]]
        return fn(name.split("_")[1], path)
    if name == "book":
        if not path:
            raise ValueError("book needs its items.jsonl (--items)")
        return book(path)
    return {"blimp": blimp, "qfrblimp": qfrblimp, "multiblimp_fr": multiblimp_fr}[name](path)
