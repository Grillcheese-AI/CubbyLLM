"""validation/exp_0116_pq_vocab.py -- order 0116: the trained base's embedding and head as product-quantized codes.

    CB_CORPUS=<token_cache_c3> CUBBY_SPM=<tokenizer.json> CB_SHARE_JSON=<0109's shares> \\
        python3 validation/exp_0116_pq_vocab.py codes --ckpt <base450m_cont_final.pt>
    ... python3 validation/exp_0116_pq_vocab.py read --ckpt <base450m_cont_final.pt>

``codes``: for each (M, K) in (8, 4096), (16, 4096), (32, 4096) and each matrix (``emb``, the embedding's core table;
``head``, the head's matrix), k-means in each of M slices of 1,024 / M columns (seeded rows to start, ``--iters`` Lloyd
steps, distances as one matrix product a chunk, numpy at the threads given); each row keeps its nearest centroid's
index, and its vector is the concatenation of its M centroids. Kept off the repo in ``$CUBBY_MODELS/pq_0116/``, with
each matrix's relative reconstruction error. Nothing is trained.

``speed``: the head as codes on the card (``cubbyllm/ops/grilly_pq_head.py``) against the dense head, batch 1 and 32,
the median of 100 calls each, at each M; and its logits against the rebuilt matrix's.

``read``: ``train_base``'s ``evaluate`` (8 evenly spaced windows of each shard's held-out tail, the mix by the run's
shares, and the in-context copy read), the base's weights swapped in place for each arm: ``dense``; ``emb``, ``head``
and ``both`` at each M. First the dev read, on other windows of the same tails (half a spacing after each gate window),
for ``dense`` and ``both`` at each M: it chooses M, the smallest whose dev mix is within 0.03 of the dense one (else 32).
Then the gate's windows, once for each arm. Then 16 greedy completions, the same prompts on ``dense`` and the chosen
``both``. Logs ``validation/logs/exp_0116_<step>_<date>.json``: numbers only (the completions' text off the repo).

Wired: STANDALONE (order 0116).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
GRID = ((8, 4096), (16, 4096), (32, 4096))
PROMPTS_EXTRA = ["The capital of France is", "Water boils at", "My favourite book is", "Il fait beau aujourd'hui et",
                 "Question: What is the largest planet?\nAnswer:", "The cat sat on the", "In 1969, the first",
                 "Le Québec est une province", "import numpy as np\n", "Once upon a time", "The best way to learn is",
                 "Photosynthesis is the process"]


def _today() -> str:
    return datetime.date.today().isoformat()


def out_dir() -> str:
    from cubbyllm.local_paths import expand
    return expand("$CUBBY_MODELS/pq_0116")


def kmeans(X: np.ndarray, K: int, iters: int, seed: int, chunk: int = 8192) -> tuple:
    """``(centroids (K, d), index (n,))``: Lloyd's steps from K seeded rows; an empty cluster takes the worst-fit row."""
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), K, replace=False)].astype(np.float32).copy()
    for _ in range(iters + 1):
        c2 = 0.5 * (C * C).sum(1)
        idx, best = np.empty(len(X), np.int64), np.empty(len(X), np.float32)
        for i in range(0, len(X), chunk):
            s = X[i:i + chunk] @ C.T - c2
            idx[i:i + chunk] = s.argmax(1)
            best[i:i + chunk] = s.max(1)
        if _ == iters:
            break
        order = np.argsort(idx, kind="stable")
        ks, starts = np.unique(idx[order], return_index=True)
        sums = np.add.reduceat(X[order], starts, axis=0)
        C[ks] = sums / np.diff(np.append(starts, len(X)))[:, None]
        empty = np.setdiff1d(np.arange(K), ks)
        if len(empty):                                   # the rows the centroids fit worst
            err = (X * X).sum(1) - 2 * best
            C[empty] = X[np.argsort(-err)[:len(empty)]]
    return C, idx


def quantize(W: np.ndarray, M: int, K: int, iters: int, seed: int) -> tuple:
    """``(codes (V, M) uint16, centroids (M, K, d/M), relative error)`` of ``W`` (V, d)."""
    V, d = W.shape
    w = d // M
    codes, cents = np.empty((V, M), np.uint16), np.empty((M, K, w), np.float32)
    for m in range(M):
        cents[m], idx = kmeans(np.ascontiguousarray(W[:, m * w:(m + 1) * w], np.float32), K, iters, seed + m)
        codes[:, m] = idx
    R = rebuild(codes, cents)
    return codes, cents, float(np.linalg.norm(W - R) / np.linalg.norm(W))


def rebuild(codes: np.ndarray, cents: np.ndarray) -> np.ndarray:
    return np.concatenate([cents[m][codes[:, m]] for m in range(codes.shape[1])], axis=1)


def load(ckpt: str):
    import torch
    from probe_model import load_model
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", 6)))
    ck = torch.load(ckpt, map_location="cpu", weights_only=False)
    model = load_model(ck, torch.device("cpu"))
    return model, {"emb": model.embedding.core.weight, "head": model.head._codes()}


def codes_step(a) -> dict:
    _, mats = load(a.ckpt)
    os.makedirs(out_dir(), exist_ok=True)
    res = {"order": "0116", "date": _today(), "iters": a.iters, "seed": a.seed, "matrices": {}}
    for name, t in mats.items():
        W = t.detach().float().cpu().numpy()
        res["matrices"][name] = {"shape": list(W.shape), "arms": {}}
        for M, K in GRID:
            t0 = time.perf_counter()
            codes, cents, err = quantize(W, M, K, a.iters, a.seed)
            np.savez(os.path.join(out_dir(), f"{name}_M{M}_K{K}.npz"), codes=codes, centroids=cents)
            p = codes.size * 2 + cents.size * 4
            res["matrices"][name]["arms"][f"M{M}"] = {
                "rel_error": round(err, 4), "seconds": round(time.perf_counter() - t0, 1),
                "params": int(cents.size), "bytes": int(p), "dense_bytes": int(W.size * 4),
                "ratio": round(W.size * 4 / p, 2)}
            print(name, M, res["matrices"][name]["arms"][f"M{M}"], flush=True)
    return res


def dev_windows(corpus, name: str, n: int):
    """``n - 1`` windows half a spacing after each of ``val_batch``'s, in the same held-out tail."""
    arr, s0 = corpus.arrays[name], corpus.val_start[name]
    span = len(arr) - s0 - corpus.seq - 1
    starts = [s0 + (span * (2 * i + 1)) // (2 * max(n - 1, 1)) for i in range(max(n - 1, 1))]
    wins = [corpus._window(name, s) for s in starts]
    return corpus._pack(np.stack([w[0] for w in wins]), [w[1] for w in wins])


def read_step(a) -> dict:
    import torch
    import train_base as tb
    model, mats = load(a.ckpt)
    dense = {k: v.detach().clone() for k, v in mats.items()}
    stored = {}
    for name in mats:
        for M, K in GRID:
            z = np.load(os.path.join(out_dir(), f"{name}_M{M}_K{K}.npz"))
            stored[(name, M)] = torch.from_numpy(rebuild(z["codes"], z["centroids"]))

    def arm(which: str, M: int | None):
        with torch.no_grad():
            for name, t in mats.items():
                t.copy_(stored[(name, M)] if which in (name, "both") else dense[name])
            if not model.head.learnable:                 # a fixed head scores by cosine: its rows stay unit-norm
                mats["head"].copy_(torch.nn.functional.normalize(mats["head"], dim=-1))

    corpus = tb.Corpus(tb.CORPUS, tb.SEQ, tb.VAL_TOKENS, tb.SEED)
    _, tok_loss_fn = tb.make_fns(model, tb.vocab_sizes()[3], torch.device("cpu"))
    probs = corpus.probs["stable"]
    gate_batch = corpus.val_batch

    def ev(windows: str) -> dict:
        corpus.val_batch = gate_batch if windows == "gate" else (lambda n, k: dev_windows(corpus, n, k))
        t0 = time.perf_counter()
        out = tb.evaluate(corpus, tok_loss_fn, torch.device("cpu"), probs)
        out = {k: round(float(v), 4) for k, v in out.items()}
        out["_seconds"] = round(time.perf_counter() - t0, 1)
        return out

    res = {"order": "0116", "date": _today(), "ckpt": os.path.basename(a.ckpt), "eval_windows": tb.EVAL_WINDOWS,
           "seq": tb.SEQ, "shares": tb.SHARE_JSON or None, "dev": {}, "gate": {}}
    for which, M in [("dense", None)] + [("both", M) for M, _ in GRID]:
        arm(which, M)
        res["dev"][f"{which}" + (f"_M{M}" if M else "")] = r = ev("dev")
        print("dev", which, M, r["_mix"], r["_copy"], r["_seconds"], "s", flush=True)
    d0 = res["dev"]["dense"]["_mix"]
    ok = [M for M, _ in GRID if res["dev"][f"both_M{M}"]["_mix"] <= d0 + 0.03]
    res["chosen_M"] = min(ok) if ok else 32
    for which, M in [("dense", None)] + [(w, M) for M, _ in GRID for w in ("emb", "head", "both")]:
        arm(which, M)
        res["gate"][f"{which}" + (f"_M{M}" if M else "")] = r = ev("gate")
        print("gate", which, M, r["_mix"], r["_copy"], r["_seconds"], "s", flush=True)
    g, M = res["gate"], res["chosen_M"]
    res["lines"] = {"chosen_M": M, "dense_mix": g["dense"]["_mix"], "both_mix": g[f"both_M{M}"]["_mix"],
                    "gate_vs_2.2265": g[f"both_M{M}"]["_mix"] <= 2.2265 + 0.03,
                    "gate_vs_dense_here": g[f"both_M{M}"]["_mix"] <= g["dense"]["_mix"] + 0.03,
                    "copy": g[f"both_M{M}"]["_copy"], "copy_met": g[f"both_M{M}"]["_copy"] <= 1.255,
                    "kill_M32": g["both_M32"]["_mix"] > 2.2265 + 0.10}
    if not a.no_samples:
        res["samples_kept_off_repo"] = completions(model, arm, M, tb)
    return res


def completions(model, arm, M: int, tb) -> str:
    """16 greedy completions (no penalties) on ``dense`` and ``both`` at M; the text off the repo, its path returned."""
    import torch
    from cubbyllm.core.decoding import DecodeConfig, generate
    enc, dec, _, _ = tb.vocab_sizes()
    cfg = DecodeConfig(max_new_tokens=32, temperature=0.0, repetition_penalty=1.0, no_repeat_ngram=0)
    rows = []
    for which in ("dense", "both"):
        arm(which, M)
        for p in (tb.PROMPTS + PROMPTS_EXTRA)[:16]:
            with torch.no_grad():
                out, _ = generate(model, enc(p), cfg, state=model.init_state(1, torch.device("cpu")),
                                  step=lambda tok, st: model.step(tok, st))
            rows.append({"arm": which, "M": M, "prompt": p, "completion": dec(list(out))})
    path = os.path.join(out_dir(), f"completions_{_today()}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    return os.path.basename(path)


def speed_step(a) -> dict:
    """The head's time on the card (grilly2): the PQ head at each M against the dense head, batch 1 and 32, the median
    of 100 calls each; and its logits against the rebuilt matrix's on a few queries (the largest difference)."""
    from cubbyllm.ops.grilly_pq_head import PQHead, time_heads
    _, mats = load(a.ckpt)
    W = mats["head"].detach().float().cpu().numpy()
    res = {"order": "0116", "date": _today(), "shape": list(W.shape), "arms": {}}
    for M, K in GRID:
        z = np.load(os.path.join(out_dir(), f"head_M{M}_K{K}.npz"))
        head = PQHead(z["codes"], z["centroids"])
        h = np.random.default_rng(7).standard_normal((4, W.shape[1])).astype(np.float32)
        diff = float(np.abs(head.logits(h).numpy() - h @ rebuild(z["codes"], z["centroids"]).T).max())
        res["arms"][f"M{M}"] = {"max_abs_diff_vs_rebuilt": round(diff, 6),
                                "batch1": time_heads(head, W, 1), "batch32": time_heads(head, W, 32)}
        print(M, res["arms"][f"M{M}"], flush=True)
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("codes", "read", "speed"))
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--iters", type=int, default=20)
    ap.add_argument("--seed", type=int, default=116)
    ap.add_argument("--no-samples", action="store_true")
    a = ap.parse_args()
    res = {"codes": codes_step, "read": read_step, "speed": speed_step}[a.step](a)
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / f"exp_0116_{a.step}_{_today()}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
