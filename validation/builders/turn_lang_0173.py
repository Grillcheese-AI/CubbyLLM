"""validation/builders/turn_lang_0173.py -- order 0173, item 2: the table of `cubbyllm/speech/turn_lang.py`, the turn's
language read by its characters (Cowork, 2026-12-28 09:16: "a character reading of the language, built from text the
repo already holds in both languages, not a list of greeting words").

The text (`SOURCES`), all committed, none a bench set or a list of greetings:
- the explainer, in English and in French (`docs/CUBBY_EXPLAINER.md`, `_FR.md`);
- order 0148's made-up firm's letters and procedures, in English and in French;
- the Ear's seed lines (`standin/data/ear_seed.jsonl`: praise, kindness, safety ... ; its Quebec lines as French);
- the identity facts and Cubby's record, every value given in both languages.
0171's talk set (`talk_set_0171.CONTROL`, `GREETINGS`) is not read: it is what the reading is measured on.

The table: for each language, the count of every character 1- to 4-gram of each word (lower-cased, digits out, the
word padded with a space each side), with each source's sha256. Written with "\\n" line ends, keys sorted.

    python -I validation/builders/turn_lang_0173.py [--out cubbyllm/speech/turn_lang.json]

Wired: STANDALONE (builds a file `cubbyllm/speech/turn_lang.py` reads).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import re

__wiring__ = "STANDALONE"

ROOT = pathlib.Path(__file__).resolve().parents[2]
N = 4
PAIRED = [("docs/CUBBY_EXPLAINER.md", "en"), ("docs/CUBBY_EXPLAINER_FR.md", "fr"),
          ("validation/firm_0148/source/documents_letters.txt", "en"),
          ("validation/firm_0148/source/documents_procedures.txt", "en"),
          ("validation/firm_0148_fr/source/documents_letters.txt", "fr"),
          ("validation/firm_0148_fr/source/documents_procedures.txt", "fr")]
EAR = "standin/data/ear_seed.jsonl"
BILINGUAL = ["standin/data/identity_facts.json", "cubbyllm/speech/cubby_record.json"]
SOURCES = [p for p, _ in PAIRED] + [EAR] + BILINGUAL


def grams(text: str, n: int = N):
    """Every 1- to n-gram of each word of `text`, lower-cased, digits out, the word padded with a space each side."""
    t = re.sub(r"\d+", " ", re.sub(r"[^\w'’ -]+", " ", str(text or "").lower()))
    for w in t.split():
        w = f" {w} "
        for k in range(1, n + 1):
            for i in range(len(w) - k + 1):
                if w[i:i + k] != " ":
                    yield w[i:i + k]


def _strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)


def _bilingual(o, out: dict) -> None:
    """Every value given in both languages: a dict with "en" and "fr" keys."""
    if isinstance(o, dict):
        if {"en", "fr"} <= set(o):
            for k in ("en", "fr"):
                out[k].extend(_strings(o[k]))
        for v in o.values():
            _bilingual(v, out)
    elif isinstance(o, list):
        for v in o:
            _bilingual(v, out)


def texts(root: pathlib.Path = ROOT) -> dict:
    out = {"en": [], "fr": []}
    for p, lang in PAIRED:
        out[lang].append((root / p).read_text(encoding="utf-8"))
    for line in (root / EAR).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        out["fr" if r["lang"] in ("fr", "qc") else "en"].extend([r["good"], r["bad"]])
    for p in BILINGUAL:
        _bilingual(json.loads((root / p).read_text(encoding="utf-8")), out)
    return out


def table(root: pathlib.Path = ROOT) -> dict:
    t = texts(root)
    counts = {k: dict(sorted(collections.Counter(g for s in v for g in grams(s)).items())) for k, v in t.items()}
    return {"order": "0173", "n": N, "smoothing": 0.5,
            "sources": {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in SOURCES},
            "chars": {k: sum(map(len, v)) for k, v in t.items()}, "grams": counts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "cubbyllm/speech/turn_lang.json"))
    a = ap.parse_args(argv)
    t = table()
    pathlib.Path(a.out).write_text(json.dumps(t, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
                                   encoding="utf-8", newline="\n")
    print(json.dumps({"out": a.out, "chars": t["chars"], "grams": {k: len(v) for k, v in t["grams"].items()}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
