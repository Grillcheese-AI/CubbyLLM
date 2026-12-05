"""Order 0100, step 0: the share of the base's training tokens in English, in French and in anything else.

The base read 7.57B tokens in two runs (H-E5), each from its own subset cache of the same 13 sources
(`make_base_cache.py`: evenly spaced 1M-token blocks; the second run's blocks are fresh ones), with the same mix:
- run 1, `token_cache_base`: 21,103 steps of 131,072 tokens (2.77B), decay from step 16,882;
- run 2, `token_cache_cont`: 24,414 steps of 196,608 tokens (4.80B), decay from step 19,531;
- the mix, stable and decay shares by source, as both runs' `train.log` print it (`MIX`, below).

For each run and source: ``--windows`` windows of 1,024 tokens drawn uniformly (seed 100) from the training region
(the held-out tail out, `_holdout.json`), decoded, cut at line ends, each line labelled by fastText's language ID
(`lid.176`, given by ``--lid``; a label under 0.5 is "unsure") and counted by its tokens. A source's shares are its
windows' token totals; the run's share is the sum over sources of the tokens it drew from each times the source's
share. Intervals: 2,000 bootstrap draws over each source's windows (seed 100), percentile 95%.

The log keeps counts only (no text): `validation/logs/exp_0100_french_share_<date>.json`.

  <grilly2's python> validation/exp_0100_french_share.py --lid <lid.176.bin> [--windows 200]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys
import time

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

__wiring__ = "STANDALONE"

SEQ = 1024
MIX = {  # source: (stable %, decay %), from both runs' train.log
    "arxiv": (0.06, 0.05), "books": (7.65, 8.22), "fineweb_edu": (20.39, 24.67), "kbtxt": (2.66, 2.86),
    "nemotron_code": (6.68, 10.78), "nemotron_legal": (1.90, 0.77), "nemotron_qa": (8.61, 13.88),
    "pretrain_ext": (0.00, 0.00), "unified": (33.83, 27.28), "verified_facts": (2.17, 0.87),
    "wiki_full": (12.02, 6.46), "wikibooks": (3.38, 3.63), "wikipedia": (0.65, 0.52)}
RUNS = {"run1": {"cache": "token_cache_base", "steps": 21_103, "tok": 131_072, "decay_from": 16_882},
        "run2": {"cache": "token_cache_cont", "steps": 24_414, "tok": 196_608, "decay_from": 19_531}}
LANGS = ("en", "fr", "other", "unsure")


def drawn(run: dict) -> dict:
    """Tokens the run drew from each source (the printed shares are rounded to 0.01%)."""
    st, dc = run["decay_from"] * run["tok"], (run["steps"] - run["decay_from"]) * run["tok"]
    s_sum, d_sum = sum(v[0] for v in MIX.values()), sum(v[1] for v in MIX.values())
    return {k: st * v[0] / s_sum + dc * v[1] / d_sum for k, v in MIX.items()}


def label_lines(text: str, model, encode) -> dict:
    """{lang: tokens} for one decoded window, line by line."""
    out = dict.fromkeys(LANGS, 0)
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        n = len(encode(s))
        got = model.f.predict(s, 1, 0.0, "replace")       # the low-level call: fastText's own predict breaks on NumPy 2
        prob, lab = (got[0][0], got[0][1].replace("__label__", "")) if got else (0.0, "")
        key = "unsure" if prob < 0.5 else lab if lab in ("en", "fr") else "other"
        out[key] += n
    return out


def source_windows(cache: pathlib.Path, name: str, k: int, rng, model, encode, decode) -> list[dict]:
    arr = np.memmap(cache / f"{name}.u32", dtype=np.uint32, mode="r")
    hold = json.load(open(cache / "_holdout.json", encoding="utf-8")).get(name, 0)
    train = len(arr) - int(hold)
    starts = np.sort(rng.integers(0, train - SEQ, k))
    return [label_lines(decode(np.asarray(arr[i:i + SEQ]).tolist()), model, encode) for i in starts]


def shares(wins: list[dict]) -> dict:
    tot = {l: sum(w[l] for w in wins) for l in LANGS}
    n = sum(tot.values()) or 1
    return {l: tot[l] / n for l in LANGS}


def run_share(per_source: dict, weights: dict) -> dict:
    total = sum(weights.values())
    return {l: sum(weights[s] * per_source[s][l] for s in per_source) / total for l in LANGS}


def boot(by_source: dict, weights: dict, draws: int = 2000, seed: int = 100) -> dict:
    rng = np.random.default_rng(seed)
    got = {l: [] for l in LANGS}
    for _ in range(draws):
        per = {s: shares([w[i] for i in rng.integers(0, len(w), len(w))]) for s, w in by_source.items()}
        for l, v in run_share(per, weights).items():
            got[l].append(v)
    return {l: [round(float(np.percentile(v, 2.5)), 5), round(float(np.percentile(v, 97.5)), 5)] for l, v in got.items()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lid", required=True, help="fastText's lid.176.bin (local)")
    ap.add_argument("--run1", default="$CUBBY_TRAINING_DATA/token_cache_base", help="run 1's subset cache")
    ap.add_argument("--run2", default="$CUBBY_DRIVE/cubbyllm/token_cache_cont", help="run 2's subset cache")
    ap.add_argument("--tokenizer", default="$CUBBY_MODELS/base450m/grilly/tokenizer.json")
    ap.add_argument("--windows", type=int, default=200)
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    import fasttext
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    caches = {"run1": pathlib.Path(expand(a.run1)), "run2": pathlib.Path(expand(a.run2))}
    tok = Tokenizer.from_file(expand(a.tokenizer))
    encode, decode = (lambda s: tok.encode(s, add_special_tokens=False).ids), (lambda ids: tok.decode(ids))
    model = fasttext.load_model(a.lid)
    rec = {"order": "0100", "step": 0, "date": datetime.date.today().isoformat(), "windows": a.windows, "seq": SEQ,
           "lid": "fastText lid.176, a line's label under 0.5 -> unsure", "runs": {}}
    all_w, all_by = {}, {}
    for rn, run in RUNS.items():
        rng, by, t0 = np.random.default_rng([100, int(rn[-1])]), {}, time.perf_counter()
        for s in MIX:
            by[s] = source_windows(caches[rn], s, a.windows, rng, model, encode, decode)
            print(f"{rn} {s}: fr {shares(by[s])['fr']:.4f} ({time.perf_counter() - t0:.0f}s)", flush=True)
        w = drawn(run)
        rec["runs"][rn] = {"tokens": round(sum(w.values())), "share": run_share({s: shares(v) for s, v in by.items()}, w),
                           "interval": boot(by, w),
                           "sources": {s: {"drawn": round(w[s]), **{l: round(v, 5) for l, v in shares(by[s]).items()}}
                                       for s in MIX}}
        all_by.update({f"{rn}/{s}": v for s, v in by.items()})
        all_w.update({f"{rn}/{s}": v for s, v in w.items()})
    rec["both"] = {"tokens": round(sum(all_w.values())),
                   "share": run_share({k: shares(v) for k, v in all_by.items()}, all_w), "interval": boot(all_by, all_w)}
    out = pathlib.Path(a.out or ROOT / "validation" / "logs" / f"exp_0100_french_share_{rec['date']}.json")
    out.write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    b = rec["both"]
    print(f"both runs, {b['tokens'] / 1e9:.2f}B tokens: " +
          ", ".join(f"{l} {100 * b['share'][l]:.2f}% [{100 * b['interval'][l][0]:.2f}, {100 * b['interval'][l][1]:.2f}]"
                    for l in LANGS) + f" -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
