"""validation/tone_data_0112.py -- the labelled texts of order 0112's read, all already local (people's text).

- **Emotion:** GoEmotions (Apache-2.0) single-label comments in Ekman's 7 groups (``register_data_0111.EKMAN``): its
  train split to fit, its own test split to test, each balanced by capping every group at the smallest group's count.
- **Conversational sentiment:** Topical-Chat's user lines (CDLA-Sharing-1.0) with their writers' own labels, the
  ``rows`` pool's train split only (0079's held pool is not read), split by conversation (a fifth of the conversations
  to test, by hash). ``four``: the four frequent labels, balanced. ``eight``: all eight as they come.
- **Registers:** 0111's nine, the same documents in the same order (its seed and steps); here the stream and the fit
  documents fit (150 a register) and the test documents test (50).

Wired: STANDALONE (order 0112).
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import random

__wiring__ = "STANDALONE"
FOUR = ("Curious to dive deeper", "Neutral", "Happy", "Surprised")
EIGHT = FOUR + ("Sad", "Disgusted", "Fearful", "Angry")


def _ge(split: str):
    import pyarrow.parquet as pq
    from cubbyllm.local_paths import data_dir
    t = pq.read_table(pathlib.Path(data_dir()).parent / "hf" / f"goemotions_{split}.parquet")
    names = json.loads(t.schema.metadata[b"huggingface"])["info"]["features"]["labels"]["feature"]["names"]
    return t.to_pylist(), names


def _balanced(texts: list, labels: list, cap: int | None, rng) -> tuple[list, list]:
    by: dict = {}
    for x, c in zip(texts, labels):
        by.setdefault(c, []).append(x)
    cap = min(len(v) for v in by.values()) if cap is None else cap
    out = []
    for c in sorted(by):
        xs = list(by[c])
        rng.shuffle(xs)
        out += [(x, c) for x in xs[:cap]]
    rng.shuffle(out)
    return [x for x, _ in out], [c for _, c in out]


def emotion(seed: int = 0, cap: int | None = None) -> dict:
    from register_data_0111 import EKMAN
    groups = list(EKMAN)
    rng = random.Random(seed)
    out = {"names": groups}
    for split in ("train", "test"):
        rows, names = _ge(split)
        g = {name: groups.index(e) for e, ns in EKMAN.items() for name in ns}
        one = [r for r in rows if len(r["labels"]) == 1]
        out["fit" if split == "train" else "test"] = _balanced([r["text"] for r in one],
                                                               [g[names[r["labels"][0]]] for r in one], cap, rng)
    return out


def sentiment(seed: int = 0, cap_fit: int = 1000, cap_test: int = 300, cap_eight: int = 20000) -> dict:
    from cubbyllm.local_paths import data_dir
    rows = [json.loads(x) for x in (pathlib.Path(data_dir("talk_lines")) / "user_lines_topical_chat.jsonl")
            .open(encoding="utf-8")]
    rows = [r for r in rows if r.get("pool") == "rows" and r.get("split") == "train" and not r.get("sensitive")
            and r.get("sentiment") in EIGHT]
    test = lambda r: int(hashlib.md5(r["id"].split(":")[1].encode()).hexdigest(), 16) % 5 == 0  # noqa: E731
    fit_rows, test_rows = [r for r in rows if not test(r)], [r for r in rows if test(r)]
    rng = random.Random(seed)
    four = {"names": list(FOUR)}
    for name, rs, cap in (("fit", fit_rows, cap_fit), ("test", test_rows, cap_test)):
        f = [r for r in rs if r["sentiment"] in FOUR]
        four[name] = _balanced([r["text"] for r in f], [FOUR.index(r["sentiment"]) for r in f], cap, rng)
    fr = list(fit_rows)
    rng.shuffle(fr)
    fr = fr[:cap_eight]
    eight = {"names": list(EIGHT), "fit": ([r["text"] for r in fr], [EIGHT.index(r["sentiment"]) for r in fr]),
             "test": ([r["text"] for r in test_rows], [EIGHT.index(r["sentiment"]) for r in test_rows])}
    return {"four": four, "eight": eight}


def registers(cache: str, tokenizer: str, seed: int = 0, n_stream: int = 100, n_fit: int = 50, n_test: int = 50) -> dict:
    """0111's documents and split, step for step (its main): fit = its stream + fit, test = its test."""
    from register_data_0111 import cache_docs, people_docs
    n = n_stream + n_fit + n_test
    docs = cache_docs(cache, tokenizer, n, seed=seed)
    people, _ = people_docs(n, seed=seed)
    docs.update(people)
    rng = random.Random(seed)
    names, fit, test = list(docs), ([], []), ([], [])
    for i, (c, ts) in enumerate(docs.items()):
        ts = list(ts)
        rng.shuffle(ts)
        fit[0].extend(ts[:n_stream + n_fit])
        fit[1].extend([i] * (n_stream + n_fit))
        test[0].extend(ts[n_stream + n_fit:n])
        test[1].extend([i] * (n - n_stream - n_fit))
    order = list(range(len(fit[0])))
    random.Random(seed + 7).shuffle(order)
    return {"names": names, "fit": ([fit[0][j] for j in order], [fit[1][j] for j in order]), "test": test}
