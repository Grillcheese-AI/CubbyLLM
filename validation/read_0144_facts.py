"""read_0144_facts -- order 0144's facts read: shown facts asked in new wordings, and shown against never-shown.

The questions are the development facts' (``validation/builders/dev_facts_0144.py``), one JSON line each:
``prompt`` (a held-out frame up to the value, with its separator), ``value``, ``lang`` (asked in), ``shown`` (the
languages the fact was trained in; empty for a fact never shown), ``tier`` (its exposures; null when never shown),
``kind``, ``ended``, and ``fact`` (its id). Each question is read under ``world: reality``, after an end of document,
as the corpus writes a fact's document.

One forward pass a question gives both numbers, the value teacher-forced after the prompt:
- **exact:** every value token is the model's top token at its place. That is exactly what greedy decoding would
  write for the value, whatever follows.
- **the answer's probability:** the sum of the value tokens' log-probabilities, so the log of the value's
  probability given the prompt. **AUROC** is the chance that a shown fact's answer is more probable than a
  never-shown one's, ties counted half (Mann-Whitney), within a language.

Reported by tier, language and kind; the cross-language rows apart (asked in a language the fact was not shown in);
the ended facts ("until <year>") apart too. With ``--realized`` (``exposures_0144.py``'s count of what the run drew),
also by realized exposures, both languages summed, in bins of 10 (``realized/<low>``), reported with no line. A question whose value does not tokenize as a continuation of its prompt
(``prompt`` ids not a prefix of ``prompt + value`` ids) is counted and left out.

  python validation/read_0144_facts.py --ckpt <checkpoint> --tokenizer <tokenizer.json> \
      --questions <questions.jsonl> --out validation/logs/read_0144_facts_<run>_<date>.json

Wired: STANDALONE (a read; nothing imports it). It imports the trainer, so it runs under the card's lock.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import time

__wiring__ = "STANDALONE"

WORLD = "world: reality\n"


def auroc(pos: list[float], neg: list[float]) -> float | None:
    """P(a shown answer scores above a never-shown one), ties counted half; None without both sides."""
    if not pos or not neg:
        return None
    allv = sorted([(v, 1) for v in pos] + [(v, 0) for v in neg])
    rank_sum, i = 0.0, 0
    while i < len(allv):
        j = i
        while j < len(allv) and allv[j][0] == allv[i][0]:
            j += 1
        mid = (i + j + 1) / 2.0                           # the average 1-based rank of the tied run
        rank_sum += mid * sum(1 for k in range(i, j) if allv[k][1] == 1)
        i = j
    n1, n0 = len(pos), len(neg)
    return (rank_sum - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def encode(q: dict, enc, lead: list[int]) -> tuple[list[int], int] | None:
    """(the ids of lead + prompt + value, where the value starts), or None when the prompt's ids are not a prefix of
    the prompt-and-value's (a merge across the boundary)."""
    p = enc(q["prompt"].rstrip())
    full = enc(q["prompt"].rstrip() + (" " if q["prompt"][-1:].isspace() else "") + q["value"])
    if full[:len(p)] != p or len(full) == len(p):
        return None
    return lead + full, len(lead) + len(p)


def score(model, rows: list[tuple[list[int], int]], batch: int = 32) -> list[tuple[bool, float]]:
    """(exact, the value's log-probability) for each (ids, value start), batched right-padded: the model is
    causal, so the padding after a row changes none of its logits."""
    import torch
    import torch.nn.functional as F
    out: list[tuple[bool, float] | None] = [None] * len(rows)
    order = sorted(range(len(rows)), key=lambda i: len(rows[i][0]))
    with torch.inference_mode():
        for k in range(0, len(order), batch):
            idx = order[k:k + batch]
            n = max(len(rows[i][0]) for i in idx)
            x = torch.zeros((len(idx), n), dtype=torch.long)
            for r, i in enumerate(idx):
                x[r, :len(rows[i][0])] = torch.tensor(rows[i][0])
            logp = F.log_softmax(model.forward(x).float(), -1)
            for r, i in enumerate(idx):
                ids, a = rows[i]
                t = torch.tensor(ids[a:])
                lp = logp[r, a - 1:len(ids) - 1]                    # the logits that predict the value's tokens
                out[i] = (bool((lp.argmax(-1) == t).all()), float(lp.gather(1, t[:, None]).sum()))
    return out  # type: ignore[return-value]


BIN, TOP = 10, 150


def realized_bin(n: int) -> str:
    return f"{min(n, TOP) // BIN * BIN:03d}" + ("+" if n >= TOP else "")


def summarize(qs: list[dict], got: list[tuple[bool, float]], realized: dict | None = None) -> dict:
    """exact over the shown questions, AUROC of shown against never-shown within each language, by group. A kind's
    row and the ended row read against the never-shown of that kind (ended), not all: on a model that never saw a
    fact, all-kind pools put taxa at 0.29 and organisations at 0.62 (the pilot's null read, 2026-12-26)."""
    groups: dict = collections.defaultdict(lambda: {"exact": [], "lp": []})
    unknown: dict = collections.defaultdict(list)
    for q, (ex, lp) in zip(qs, got):
        if not q["shown"]:
            for pool in ((), ("kind", q["kind"])) + ((("ended",),) if q.get("ended") else ()):
                unknown[(q["lang"],) + pool].append(lp)
            continue
        cross = q["lang"] not in q["shown"]
        for key in (("all",), ("tier", q["tier"]), ("lang", q["lang"]), ("tier_lang", q["tier"], q["lang"]),
                    ("kind", q["kind"]), ("cross" if cross else "same", q["lang"])) + ((("ended",),) if q.get("ended")
                                                                                       else ()) + (
                (("realized", realized_bin(sum(realized.get(q["fact"], {}).values()))),) if realized else ()):
            g = groups[key]
            g["exact"].append(ex)
            g["lp"].append((q["lang"], lp))
    res = {}
    for key, g in sorted(groups.items(), key=lambda kv: [str(x) for x in kv[0]]):
        by_lang = collections.defaultdict(list)
        for lang, lp in g["lp"]:
            by_lang[lang].append(lp)
        pool = key if key[0] in ("kind", "ended") else ()
        aucs = {lang: auroc(v, unknown[(lang,) + pool]) for lang, v in by_lang.items()}
        res["/".join(str(x) for x in key)] = {
            "n": len(g["exact"]), "exact": round(sum(g["exact"]) / len(g["exact"]), 4),
            "auroc": {lang: (None if a is None else round(a, 4)) for lang, a in sorted(aucs.items())}}
    res["never_shown"] = {k[0]: len(v) for k, v in sorted(unknown.items()) if len(k) == 1}
    return res


def sample(qs: list[dict], n: int, seed: int = 144) -> list[dict]:
    """Every question of ``n`` facts drawn by a seeded shuffle (a fact's languages and frames stay together)."""
    if not n:
        return qs
    import random
    facts = sorted({q["fact"] for q in qs})
    keep = set(random.Random(seed).sample(facts, min(n, len(facts))))
    return [q for q in qs if q["fact"] in keep]


def load_questions(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--questions", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--sample", type=int, default=0, help="read a seeded sample of this many facts (0: all)")
    ap.add_argument("--realized", default=None, help="exposures_0144.py's counts: also group by realized exposures")
    a = ap.parse_args(argv)
    import torch
    from tokenizers import Tokenizer
    torch.set_num_threads(a.threads)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from export_base import load_trunk                       # a 0146 head's checkpoint loads its trunk alone
    tk = Tokenizer.from_file(a.tokenizer)
    enc = lambda s: tk.encode(s, add_special_tokens=False).ids  # noqa: E731
    eos = tk.token_to_id("</s>")
    lead = ([eos] if eos is not None else []) + enc(WORLD)
    t0 = time.time()
    model, left = load_trunk(a.ckpt)
    qs, rows, split = [], [], 0
    for q in sample(load_questions(a.questions), a.sample):
        r = encode(q, enc, lead)
        if r is None:
            split += 1
            continue
        qs.append(q)
        rows.append(r)
    got = score(model, rows, a.batch)
    out = {"order": "0144", "what": "the facts read: exact on held-out wordings, AUROC shown against never-shown",
           "ckpt": os.path.basename(a.ckpt), "questions": os.path.basename(a.questions), "sample_facts": a.sample,
           "read": len(qs),
           "left_out_boundary": split, "left_out_head": left, "seconds": round(time.time() - t0, 1),
           "realized": os.path.basename(a.realized) if a.realized else None,
           "groups": summarize(qs, got, json.load(open(a.realized, encoding="utf-8")) if a.realized else None)}
    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1)
    print(json.dumps({k: out[k] for k in ("read", "left_out_boundary", "seconds")}),
          json.dumps(out["groups"].get("all")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
