"""Order 0191's shards, the documents (1 of 2): nine sources as (key, text), each with the screens' drops applied.

Every generator takes `n` (the counts its manifest gets): `rows_in`, `out` (rows out, by reason), `drops` (each
screen's drop set, which the writer checks against the screens log by SHA-256) and `format` (what a document is).
The drops are the screens' own functions (`screens_0191_a`, `_b`, `_c`), never a copy of their logic.

- **dolly15k**: "User: <instruction>\\n<context>\\nAssistant: <response>"; screen 1's rows out.
- **gsm8k**: "<question>\\n<answer>", train only; screen 2's rows out.
- **rule_rows_v4**: "<instruction>\\nPlan: <plan as JSON>", train only; screen 3's rows out (Cowork, 03:14).
- **long_rows_0074**: the instruction, then each reply with the VM's verdict on it ("Kept to the instruction: yes"
  or "no"; the rows' `held` is that verdict, not a held-out mark); train and pair rows, screen 3's rows out.
- **view_programs_0067**: the program's body, then each reply and its verdict.
- **cubelang_0067**: each program's text.
- **unimorph_fra**: one document a lemma: its lines (lemma, form, features) as in the file.
- **personas_fr**: one persona as "field: value" lines (the uuid and the `_list` copies left out); screen 11's out.
- **meld**: one train dialogue as "Speaker: utterance" lines; screen 10's utterances and dialogues out.

Wired: STANDALONE (`shard_0191.py`).
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "validation"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import screens_0191_a as A  # noqa: E402
import screens_0191_c as C  # noqa: E402

__wiring__ = "STANDALONE"

DS = A.DS


def _n(n: dict, fmt: str) -> None:
    n.setdefault("rows_in", 0)
    n.setdefault("out", Counter())
    n.setdefault("drops", {})
    n["format"] = fmt


def dolly(n: dict):
    _n(n, "User: <instruction>\\n<context>\\nAssistant: <response>")
    drop, _ = A.dolly_drops()
    n["drops"]["1"] = drop
    for i, r in enumerate(A.rd(DS / "dolly15k" / "databricks-dolly-15k.jsonl")):
        n["rows_in"] += 1
        if i in drop:
            n["out"]["screen 1: 0077's held prompts"] += 1
            continue
        ctx = (r.get("context") or "").strip()
        yield i, f"User: {r['instruction'].strip()}" + (f"\n{ctx}" if ctx else "") + f"\nAssistant: {r['response'].strip()}"


def gsm8k(n: dict):
    _n(n, "<question>\\n<answer> (train only)")
    drop, _ = A.gsm8k_drops()
    n["drops"]["2"] = drop
    for r in A.rd(DS / "gsm8k" / "train.jsonl"):
        n["rows_in"] += 1
        if r["id"] in drop:
            n["out"]["screen 2: 0078's dev, or the test's text"] += 1
            continue
        yield r["id"], f"{r['question'].strip()}\n{r['answer'].strip()}"


def rule_rows(n: dict):
    _n(n, "<instruction>\\nPlan: <plan as JSON> (train only)")
    drop, _ = A.rule_drops()
    n["drops"]["3"] = drop
    for r in A.rd(DS / "rule_rows_0067_v4_asked" / "rows.jsonl"):
        if r["split"] != "train":
            continue
        n["rows_in"] += 1
        if r["id"] in drop:
            n["out"]["screen 3: a held split's wording"] += 1
            continue
        yield r["id"], f"{r['instruction'].strip()}\nPlan: {json.dumps(r['plan'], ensure_ascii=False)}"


def _replies(head: str, replies: list, word: str) -> str:
    return "\n".join([head.strip()] + [f"Reply: {x['text'].strip()}\n{word}: {'yes' if x['held'] else 'no'}"
                                       for x in replies])


def long_rows(n: dict):
    _n(n, "<instruction>, then 'Reply: <text>' and 'Kept to the instruction: yes|no' (the VM's verdict) a reply")
    drop, _ = A.long_drops()
    n["drops"]["3"] = drop
    d = DS / "long_rows_0074"
    for f in ("rows.jsonl", "pair_rows.jsonl"):
        for r in A.rd(d / f):
            if r["split"] != "train":
                continue
            n["rows_in"] += 1
            if r["id"] in drop:
                n["out"]["screen 3: a held split's instruction"] += 1
                continue
            yield r["id"], _replies(r["instruction"], r["replies"], "Kept to the instruction")


def view_programs(n: dict):
    _n(n, "<program body>, then 'Reply: <text>' and 'Passes: yes|no' (the VM's verdict) a reply")
    for r in A.rd(DS / "view_programs_0067" / "rows.jsonl"):
        n["rows_in"] += 1
        yield r["id"], _replies(r["body"], r["replies"], "Passes")


def cubelang(n: dict):
    _n(n, "<program text>")
    for r in A.rd(DS / "cubelang_curriculum_0067" / "programs.jsonl"):
        n["rows_in"] += 1
        yield r["id"], r["text"].strip()


def unimorph(n: dict):
    _n(n, "one lemma: its lines '<lemma>\\t<form>\\t<features>', in the file's order")
    lemma, lines = None, []
    for raw in open(DS / "unimorph_fra" / "fra", encoding="utf-8"):
        parts = raw.rstrip("\n").split("\t")
        if len(parts) != 3:
            n["out"]["not a lemma line (blank, or not three columns)"] += 1
            continue
        n["rows_in"] += 1
        if parts[0] != lemma and lines:
            yield lemma, "\n".join(lines)
            lines = []
        lemma = parts[0]
        lines.append("\t".join(parts))
    if lines:
        yield lemma, "\n".join(lines)


def personas(n: dict):
    import pyarrow.parquet as pq
    _n(n, "'<field>: <value>' lines (uuid and the *_list copies left out)")
    drop, _ = C.persona_drops()
    n["drops"]["11"] = drop
    for p in sorted((DS / "hf" / "nvidia__Nemotron-Personas-France" / "data").glob("*.parquet")):
        for r in pq.read_table(p).to_pylist():
            n["rows_in"] += 1
            if r["uuid"] in drop:
                n["out"]["screen 11: opens with a real person's name"] += 1
                continue
            yield r["uuid"], "\n".join(f"{k}: {v}" for k, v in r.items()
                                       if k != "uuid" and not k.endswith("_list") and v not in (None, ""))


def meld(n: dict):
    _n(n, "one train dialogue: 'Speaker: utterance' lines in utterance order")
    utt, dlg, _ = C.meld_drops()
    n["drops"]["10"] = utt | {f"d{d}" for d in dlg}
    rows = list(csv.DictReader(open(DS / "emotion" / "meld" / "train_sent_emo.csv", encoding="utf-8")))
    by = {}
    for r in rows:
        n["rows_in"] += 1
        if r["Dialogue_ID"] in dlg:
            n["out"]["screen 10: the dialogue (dev/test's, or in the scripts)"] += 1
        elif r["Sr No."] in utt:
            n["out"]["screen 10: the utterance is dev's or test's"] += 1
        else:
            by.setdefault(r["Dialogue_ID"], []).append(r)
    for d, rs in by.items():
        rs.sort(key=lambda r: int(r["Utterance_ID"]))
        yield d, "\n".join(f"{r['Speaker'].strip()}: {r['Utterance'].strip()}" for r in rs)


DOCS = {"dolly15k": dolly, "gsm8k": gsm8k, "rule_rows_v4": rule_rows, "long_rows_0074": long_rows,
        "view_programs_0067": view_programs, "cubelang_0067": cubelang, "unimorph_fra": unimorph,
        "personas_fr": personas, "meld": meld}
