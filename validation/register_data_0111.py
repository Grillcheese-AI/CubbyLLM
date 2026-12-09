"""validation/register_data_0111.py -- the texts of order 0111's read (registers and tone), all already local.

- **Registers from the pinned cache's held-out tails** (never trained by any base): ``cache_docs`` reads each source's
  tail (``_holdout.json`` gives its length; the tail is the shard's last tokens), takes non-overlapping windows of
  ``doc_tokens`` at seeded offsets and decodes them with the base's tokenizer.
- **People's registers:** Topical-Chat's train user lines (10 consecutive lines a document; CDLA-Sharing-1.0) and
  GoEmotions' train comments (8 a document; Apache-2.0), both as 0097 read them.
- **Tone:** GoEmotions' single-label train comments, grouped into Ekman's six and neutral as the GoEmotions paper
  does (Demszky et al., 2020); the comments used for the registers are kept out.

Nothing here writes text anywhere; the read keeps numbers only.

Wired: STANDALONE (order 0111).
"""
from __future__ import annotations

import json
import pathlib
import random

import numpy as np

__wiring__ = "STANDALONE"
CACHE_SOURCES = ("arxiv", "books", "fineweb_edu", "nemotron_code", "nemotron_legal", "nemotron_qa", "wiki_full")
EKMAN = {"anger": ("anger", "annoyance", "disapproval"), "disgust": ("disgust",), "fear": ("fear", "nervousness"),
         "joy": ("joy", "amusement", "approval", "excitement", "gratitude", "love", "optimism", "relief", "pride",
                 "admiration", "desire", "caring"),
         "sadness": ("sadness", "disappointment", "embarrassment", "grief", "remorse"),
         "surprise": ("surprise", "realization", "confusion", "curiosity"), "neutral": ("neutral",)}


def cache_docs(cache: str, tokenizer: str, n: int, doc_tokens: int = 200, seed: int = 0,
               sources=CACHE_SOURCES) -> dict[str, list[str]]:
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(tokenizer)
    tails = json.load(open(pathlib.Path(cache) / "_holdout.json", encoding="utf-8"))
    rng = np.random.default_rng(seed)
    out = {}
    for s in sources:
        ids = np.memmap(pathlib.Path(cache) / f"{s}.u32", dtype=np.uint32, mode="r")
        tail = ids[len(ids) - int(tails[s]):]
        slots = rng.choice(len(tail) // doc_tokens, size=n, replace=False)
        out[s] = [tok.decode([int(x) for x in tail[j * doc_tokens:(j + 1) * doc_tokens]]) for j in sorted(slots)]
    return out


def _goemotions():
    import pyarrow.parquet as pq
    from cubbyllm.local_paths import data_dir
    t = pq.read_table(pathlib.Path(data_dir()).parent / "hf" / "goemotions_train.parquet")
    meta = json.loads(t.schema.metadata[b"huggingface"])
    names = meta["info"]["features"]["labels"]["feature"]["names"]
    return t.to_pylist(), names


def people_docs(n: int, seed: int = 0) -> tuple[dict[str, list[str]], set]:
    """Topical-Chat (10 lines a document) and GoEmotions (8 comments a document); returns the comment ids used."""
    from cubbyllm.local_paths import data_dir
    rng = random.Random(seed)
    tc = [json.loads(x) for x in (pathlib.Path(data_dir("talk_lines")) / "user_lines_topical_chat.jsonl")
          .open(encoding="utf-8")]
    lines = [r["text"] for r in tc if r.get("pool") == "rows" and r.get("split") == "train" and not r.get("sensitive")]
    start = rng.sample(range(0, len(lines) - 10, 10), n)
    rows, _ = _goemotions()
    rng.shuffle(rows)
    ge = rows[:8 * n]
    return ({"topical_chat": [" ".join(lines[s:s + 10]) for s in start],
             "goemotions": [" ".join(r["text"] for r in ge[i:i + 8]) for i in range(0, 8 * n, 8)]},
            {r["id"] for r in ge})


def tone_set(n_fit: int, n_test: int, exclude: set, seed: int = 0) -> dict[str, tuple[list[str], list[str]]]:
    """{group: (fit comments, test comments)}: single-label comments, none of the register documents' ids."""
    rows, names = _goemotions()
    group = {name: g for g, ns in EKMAN.items() for name in ns}
    missing = [x for x in names if x not in group]
    assert not missing, f"names without an Ekman group: {missing}"
    by: dict[str, list[str]] = {g: [] for g in EKMAN}
    for r in rows:
        if len(r["labels"]) == 1 and r["id"] not in exclude:
            by[group[names[r["labels"][0]]]].append(r["text"])
    rng = random.Random(seed)
    out = {}
    for g, texts in by.items():
        rng.shuffle(texts)
        m = min(len(texts), n_fit + n_test)
        f = m * n_fit // (n_fit + n_test)
        out[g] = (texts[:f], texts[f:m])
    return out
