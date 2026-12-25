"""screen_0144_sets -- order 0144's screen of the run's corpus: the public sets the program reads, as items to look for.

Each set is ``[(item id, [texts])]``; an item counts as found when any of its texts is found. Read from the datasets
folders (``$CUBBY_DATASETS``, the retrieval folder, ``$CUBBY_DATA``); no text of any set comes into the repo or the log.

- **The 1B's grammar reads:** ``blimp``, ``qfrblimp`` and ``multiblimp_fr`` (both sentences of a pair, 0100's loaders),
  and ``book``, the Destination B2 book's 806 items (the private twin, given by path; 0095), every option.
- **What the served reads use:**
  - ``gsm8k``: the test's 1,319 and the 329 dev items drawn from train (``dev_ids.json``). The question, the answer,
    and the answer without its ``<<...>>`` calculator notes (a copy often drops them).
  - ``math``: MATH's 5,000 test problems, MATH-500 among them (fetched for this screen at a pinned commit, MIT,
    ``MANIFEST_0144.json`` beside it). The problem and the solution.
  - ``ifeval``, ``ifbench``: the prompt.
  - ``webq`` (WebQuestions test), ``nq`` (NQ validation), ``simpleqa`` (SimpleQA test) and ``mintaka`` (Mintaka test,
    in English and in French): the question.
- **Not screened:** GPQA. It isn't on disk, it is gated (its terms are accepted per account), and no read in the repo
  uses it.

Wired: STANDALONE (``validation/screen_0144.py``).
"""
from __future__ import annotations

import csv
import json
import pathlib
import re

__wiring__ = "STANDALONE"

CALC = re.compile(r"<<[^<>]*>>")
GRAMMAR = ("blimp", "qfrblimp", "multiblimp_fr")
SERVED = ("gsm8k", "math", "ifeval", "ifbench", "webq", "nq", "simpleqa", "mintaka")


def _ds(rel: str) -> pathlib.Path:
    from cubbyllm.local_paths import expand
    return pathlib.Path(expand("$CUBBY_DATASETS")) / rel


def _jsonl(path) -> list[dict]:
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def _parquet(path) -> list[dict]:
    import pyarrow.parquet as pq
    return pq.read_table(path).to_pylist()


def gsm8k() -> list[tuple[str, list[str]]]:
    dev = set(json.load(open(_ds("gsm8k/dev_ids.json"), encoding="utf-8")))
    rows = _jsonl(_ds("gsm8k/test.jsonl")) + [r for r in _jsonl(_ds("gsm8k/train.jsonl")) if r["id"] in dev]
    return [(r["id"], [r["question"], r["answer"], CALC.sub("", r["answer"])]) for r in rows]


def math_test() -> list[tuple[str, list[str]]]:
    out = []
    for f in sorted(_ds("hendrycks_math").glob("*/test-*.parquet")):
        out += [(f"{f.parent.name}/{i}", [r["problem"], r["solution"]]) for i, r in enumerate(_parquet(f))]
    return out


def prompts(path) -> list[tuple[str, list[str]]]:
    rows = _jsonl(path) if str(path).endswith(".jsonl") else _parquet(path)
    return [(str(r["key"]), [r["prompt"]]) for r in rows]


def questions(rows: list[dict], field: str, prefix: str) -> list[tuple[str, list[str]]]:
    return [(f"{prefix}{i}", [r[field]]) for i, r in enumerate(rows) if r.get(field)]


def simpleqa() -> list[tuple[str, list[str]]]:
    from cubbyllm.local_paths import data_dir
    p = data_dir("simpleqa", "simple_qa_test_set.csv")
    with open(p, encoding="utf-8", newline="") as f:
        return questions(list(csv.DictReader(f)), "problem", "")


def mintaka() -> list[tuple[str, list[str]]]:
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from retrieval_sets.common import raw_dir
    rows = json.load(open(pathlib.Path(raw_dir("mintaka")) / "mintaka_test.json", encoding="utf-8"))
    return [(r["id"], [t for t in (r["question"], (r.get("translations") or {}).get("fr")) if t]) for r in rows]


def load(name: str, book: str | None = None) -> list[tuple[str, list[str]]]:
    if name in GRAMMAR:
        from exp_0100_contam import parts
        return parts(name)
    if name == "book":
        from exp_0100_sets import book as read_book
        return [(it["id"], it["texts"]) for it in read_book(book)]
    return {"gsm8k": gsm8k, "math": math_test, "simpleqa": simpleqa, "mintaka": mintaka,
            "ifeval": lambda: prompts(_ds("ifeval/ifeval_input_data.jsonl")),
            "ifbench": lambda: prompts(_ds("ifbench/ifbench_test.parquet")),
            "webq": lambda: questions(_parquet(_ds("webquestions/test.parquet")), "question", "wq"),
            "nq": lambda: questions(_parquet(_ds("webquestions/nq_validation.parquet")), "question", "nq")}[name]()


def load_all(book: str | None = None) -> dict[str, list[tuple[str, list[str]]]]:
    names = GRAMMAR + (("book",) if book else ()) + SERVED
    return {n: load(n, book) for n in names}


__all__ = ["GRAMMAR", "SERVED", "load", "load_all"]
