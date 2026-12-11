"""validation/exp_0123_state_probe.py -- order 0123: does the programs seat's state carry a question's form?

    python3 validation/exp_0123_state_probe.py --states [--chunks 10]   (the card, resumable, again until none is left)
    python3 validation/exp_0123_state_probe.py --read                    (the CPU)

Questions: Mintaka's train split in English (its authors' nine ``complexityType`` labels, eight categories), then the
turns 0054's arm C refused (SimpleQA, NQ, WebQ, AA), for the transfer read only. ``--states``: the programs seat (the
base export and the emitter adapter 0054 froze) on grilly2, ``hidden`` over the emitter's prompt frame, two poolings
kept a question (the mean over its own tokens, the prompt's last token), ``CHUNK`` questions a file, off the repo.
``--read``: two categories drawn by seed 123 are the gate; on the other six, leave one category out picks the pooling
and C by the three types' mean AUROC; one logistic regression a type (against all eight others), fit on the six, read
on the gate once; baselines: the served word table's codes, and labels shuffled within each category. Writes
``validation/logs/exp_0123_<date>.json`` (numbers only).

Wired: STANDALONE (order 0123).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import re
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
TYPES = ("comparative", "superlative", "count")
CS = (0.01, 0.1, 1.0, 10.0)
POOLS = ("mean", "last")
CHUNK = 500
SEED = 123
BACKGROUND = ("simpleqa", "nq", "webq", "aa")
COUNT_WORDS = re.compile(r"\bhow many\b|\bnumber of\b", re.I)


def load_rows() -> list[dict]:
    """Mintaka train (English) in file order, then 0054's refused turns in bench order."""
    from cubbyllm.local_paths import data_dir
    from retrieval_sets.common import raw_dir
    rs = json.load(open(os.path.join(raw_dir("mintaka"), "mintaka_train.json"), encoding="utf-8"))
    rows = [{"id": f"mintaka:{r['id']}", "q": r["question"], "type": r["complexityType"], "cat": r["category"]}
            for r in rs]
    for b in BACKGROUND:
        for line in open(data_dir("system_eval", "run_0054", f"c_{b}.jsonl"), encoding="utf-8"):
            r = json.loads(line)
            if r.get("verdict") == "refused" and r.get("question"):
                rows.append({"id": r["id"], "q": r["question"], "type": None, "cat": f"bg:{b}"})
    return rows


def states_dir() -> pathlib.Path:
    from cubbyllm.local_paths import data_dir
    d = pathlib.Path(data_dir("probe_0123"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def states(a) -> dict:
    from cubbyllm.emit.format import PROMPT_HEAD, PROMPT_TAIL
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    from cubbyllm.local_paths import expand
    rows, out_dir = load_rows(), states_dir()
    m = expand("$CUBBY_MODELS")
    trunk = Cubby450mTrunk(f"{m}/base450m_cont/grilly", f"{m}/base450m_cont/grilly/tokenizer.json",
                           {"programs": f"{m}/emitter/cubby450m_v12e_w_step_cont"})
    tok, made, ms = trunk.tokenizer, 0, []
    n_head = len(tok.encode(PROMPT_HEAD).ids)
    for c in range(0, len(rows), CHUNK):
        f = out_dir / f"chunk_{c // CHUNK:03d}.npz"
        if f.exists():
            continue
        if made >= a.chunks:
            break
        mean, last = [], []
        for r in rows[c:c + CHUNK]:
            q = r["q"].strip()
            ids = tok.encode(PROMPT_HEAD + q + PROMPT_TAIL).ids[-trunk.max_ctx:]
            n_hq = len(tok.encode(PROMPT_HEAD + q).ids)
            t0 = time.perf_counter()
            H = np.asarray(trunk.hidden("programs", ids), np.float32).reshape(len(ids), -1)
            ms.append(1000 * (time.perf_counter() - t0))
            span = H[n_head:n_hq] if n_hq > n_head else H
            mean.append(span.mean(0))
            last.append(H[-1])
        np.savez(f, mean=np.stack(mean), last=np.stack(last), ids=np.array([r["id"] for r in rows[c:c + CHUNK]]))
        made += 1
        print(f.name, flush=True)
    left = sum(not (out_dir / f"chunk_{c // CHUNK:03d}.npz").exists() for c in range(0, len(rows), CHUNK))
    return {"chunks_made": made, "chunks_left": left,
            "hidden_ms_per_question_median": round(float(np.median(ms)), 2) if ms else None}


def auroc(score: np.ndarray, y: np.ndarray) -> float:
    """The probability a positive outscores a negative (ties count half), from ranks."""
    from scipy.stats import rankdata
    pos, n_pos = y.astype(bool), int(y.sum())
    n_neg = len(y) - n_pos
    r = rankdata(score)
    return float((r[pos].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def recall_at_fpr(score: np.ndarray, y: np.ndarray, fpr: float = 0.10) -> tuple[float, float]:
    """The recall at the threshold that lets ``fpr`` of the negatives through, and that threshold."""
    th = float(np.quantile(score[~y.astype(bool)], 1 - fpr))
    return float((score[y.astype(bool)] > th).mean()), th


def gate_cats(cats: list[str], seed: int = SEED) -> list[str]:
    return sorted(np.random.default_rng(seed).choice(sorted(set(cats)), 2, replace=False).tolist())


def shuffled_within(types: list[str], cats: list[str], seed: int = SEED) -> list[str]:
    """The labels permuted inside each category (the leak check: each category keeps its own mix)."""
    rng, out = np.random.default_rng(seed), list(types)
    for c in sorted(set(cats)):
        idx = [i for i, x in enumerate(cats) if x == c]
        perm = rng.permutation(len(idx))
        for i, j in zip(idx, perm):
            out[i] = types[idx[j]]
    return out


def fit(X: np.ndarray, y: np.ndarray, C: float):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=3000)).fit(X, y)


def loco(X: np.ndarray, types: list[str], cats: list[str], C: float) -> float:
    """Dev: leave one category out; the mean over the three types of the mean AUROC over held categories."""
    t, c = np.array(types), np.array(cats)
    per = []
    for ty in TYPES:
        y = (t == ty).astype(int)
        per.append(np.mean([auroc(fit(X[c != h], y[c != h], C).decision_function(X[c == h]), y[c == h])
                            for h in sorted(set(cats))]))
    return float(np.mean(per))


def gate_read(Xd, td, Xg, tg, C) -> dict:
    out = {}
    for ty in TYPES:
        yd, yg = (np.array(td) == ty).astype(int), (np.array(tg) == ty).astype(int)
        s = fit(Xd, yd, C).decision_function(Xg)
        r, _ = recall_at_fpr(s, yg)
        out[ty] = {"auroc": round(auroc(s, yg), 4), "recall_at_10pct_fp": round(r, 4), "positives": int(yg.sum())}
    return out


def read(a) -> dict:
    from cubbyllm.selfimprove.groups import unit
    from cubbyllm.worlds.fact_pool import V4_TABLE
    from cubbyllm.worlds.fast_words import FastWordEncoder
    rows, d = load_rows(), states_dir()
    files = sorted(d.glob("chunk_*.npz"))
    if len(files) * CHUNK < len(rows):
        sys.exit(f"states missing: {len(files)} chunks for {len(rows)} questions; run --states")
    Z = {p: np.concatenate([np.load(f)[p] for f in files])[:len(rows)] for p in POOLS}
    ids = np.concatenate([np.load(f)["ids"] for f in files])[:len(rows)]
    assert list(ids) == [r["id"] for r in rows], "states out of order with the rows"
    mi = [i for i, r in enumerate(rows) if r["type"] is not None]
    types, cats = [rows[i]["type"] for i in mi], [rows[i]["cat"] for i in mi]
    gc = gate_cats(cats)
    dv = [k for k, c in enumerate(cats) if c not in gc]
    gt = [k for k, c in enumerate(cats) if c in gc]
    td, tg, cd = [types[k] for k in dv], [types[k] for k in gt], [cats[k] for k in dv]
    enc = FastWordEncoder.from_npz(str(V4_TABLE))
    W = np.stack([unit(enc.encode(rows[i]["q"]).reshape(-1)) for i in mi]).astype(np.float32)
    res = {"order": "0123", "date": datetime.date.today().isoformat(), "seed": SEED, "gate_categories": gc,
           "n": {"mintaka": len(mi), "dev": len(dv), "gate": len(gt), "background": len(rows) - len(mi)}, "dev": {}}
    feats = {f"state_{p}": Z[p][mi] for p in POOLS}
    feats["words"] = W
    for name, X in feats.items():
        res["dev"][name] = {str(C): round(loco(X[dv], td, cd, C), 4) for C in CS}
        print("dev", name, res["dev"][name], flush=True)
    best = max(((n, float(C)) for n in feats if n.startswith("state") for C in res["dev"][n]),
               key=lambda nc: res["dev"][nc[0]][str(nc[1])])
    wC = max(CS, key=lambda C: res["dev"]["words"][str(C)])
    res["chosen"] = {"state": best[0], "C": best[1], "words_C": wC}
    X = feats[best[0]]
    res["gate"] = {"state": gate_read(X[dv], td, X[gt], tg, best[1]),
                   "words": gate_read(W[dv], td, W[gt], tg, wC),
                   "shuffled": gate_read(X[dv], shuffled_within(td, cd), X[gt], tg, best[1])}
    a_ = {ty: res["gate"]["state"][ty]["auroc"] for ty in TYPES}
    void = any(res["gate"]["shuffled"][ty]["auroc"] > 0.60 for ty in TYPES)
    res["lines"] = {"met": (not void) and all(v >= 0.85 for v in a_.values()),
                    "kill": (not void) and any(v < 0.85 for v in a_.values()), "void": void}
    yd, yg = (np.array(td) == "count").astype(int), (np.array(tg) == "count").astype(int)
    probe = fit(X[dv], yd, best[1])
    _, th = recall_at_fpr(probe.decision_function(X[gt]), yg)
    bi = [i for i, r in enumerate(rows) if r["type"] is None]
    flag = probe.decision_function(Z[best[0].split("_")[1]][bi]) > th
    rule = np.array([bool(COUNT_WORDS.search(rows[i]["q"])) for i in bi])
    res["transfer_count"] = {"background": len(bi), "flagged": int(flag.sum()), "rule": int(rule.sum()),
                             "both": int((flag & rule).sum()),
                             "share_of_rule_flagged": round(float((flag & rule).sum() / max(1, rule.sum())), 4),
                             "share_of_flagged_with_rule": round(float((flag & rule).sum() / max(1, flag.sum())), 4)}
    print(json.dumps({k: res[k] for k in ("chosen", "gate", "lines", "transfer_count")}, indent=1), flush=True)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--states", action="store_true")
    ap.add_argument("--chunks", type=int, default=10)
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args()
    if a.states == a.read:
        ap.error("one of --states or --read")
    rep = states(a) if a.states else read(a)
    LOGS.mkdir(parents=True, exist_ok=True)
    tag = "states" if a.states else "read"
    path = LOGS / f"exp_0123_{tag}_{datetime.date.today().isoformat()}.json"
    if a.states:                                       # one line a call: the card's runs add up
        log = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"order": "0123", "calls": []}
        log["calls"].append(rep)
        rep = log
        print(json.dumps(rep["calls"][-1]), flush=True)
    path.write_text(json.dumps(rep, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
