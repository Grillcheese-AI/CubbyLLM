"""exp_0100_run -- order 0100's scorer: every text of a set read by one model, its log-probability summed.

Each text is read after the model's start token (the base: the document separator ``</s>``; a Hugging Face model:
its start-of-text token, or end-of-text when it has none), as 0095 read BLiMP, and lm-evaluation-harness reads a
text after an empty context. The rows keep, for each text, the summed log p of its tokens, the token count and the
UTF-8 byte count, so the report can judge an item by the sum (the published way for minimal pairs and for the
harness's ``acc``), per token, or per byte (the book's many options; bits a byte on new text). Nothing is generated.

``--way authors``: QFrBLiMP's authors' own reading, to check our numbers against theirs: the tokenizer's default
encoding (its own special tokens, no added start), the model's mean loss over the tokens after the first; a pair is
right when the good sentence's mean loss is lower. Hugging Face arms only.

Batches are filled up to ``--budget`` tokens (rows x the longest row), shortest texts first, so a long Wikipedia
piece and a short pair use memory alike.

  <grilly2's python> validation/exp_0100_run.py --set qfrblimp --arm hf --repo EleutherAI/pythia-410m
      --revision <commit> --label pythia410m_step143000 [--way authors] [--first 200]
  <grilly2's python> validation/exp_0100_run.py --set xnli_fr --arm base

Rows: ``validation/logs/_exp_0100_<set>_<label>[_authors].rows.jsonl`` (untracked); the report reads them.

Wired: STANDALONE (order 0100's read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

import numpy as np

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"


def batches(lengths: list[int], budget: int) -> list[list[int]]:
    """Indices grouped shortest first, each group's rows x longest row at most ``budget`` (a row alone if longer)."""
    order = sorted(range(len(lengths)), key=lambda i: lengths[i])
    out, cur = [], []
    for i in order:
        if cur and (len(cur) + 1) * lengths[i] > budget:
            out.append(cur)
            cur = []
        cur.append(i)
    if cur:
        out.append(cur)
    return out


def score_all(logprobs, ids: list[list[int]], budget: int) -> list[tuple[float, int]]:
    """For each token row, (summed log p of every token after the first, how many): ``logprobs(x, y)`` -> (B, T)."""
    out: list[tuple[float, int]] = [(0.0, 0)] * len(ids)
    for group in batches([len(r) for r in ids], budget):
        rows = [ids[i] for i in group]
        T = max(len(r) for r in rows)
        if T < 2:
            continue
        x = np.zeros((len(rows), T), np.int64)
        for r, row in enumerate(rows):
            x[r, :len(row)] = row
        y = np.concatenate([x[:, 1:], np.zeros((len(rows), 1), np.int64)], 1)
        lp = logprobs(x, y)
        for r, (i, row) in enumerate(zip(group, rows)):
            n = len(row) - 1
            out[i] = (float(lp[r, :n].sum()), n)
    return out


def token_rows(texts: list[str], encode, prefix: list[int]) -> list[list[int]]:
    return [prefix + list(encode(t)) for t in texts]


def load_hf_on(name: str, revision: str, device: str, threads: int):
    """0095's ``load_hf`` on another device (a CUDA card on Colab), fp32 as on the CPU; the same contract."""
    import hashlib
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(threads)
    torch.backends.cuda.matmul.allow_tf32 = False                 # fp32 products, as on the CPU
    torch.backends.cudnn.allow_tf32 = False
    kw = dict(local_files_only=True, revision=revision)
    tk = AutoTokenizer.from_pretrained(name, **kw)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32, **kw).eval().to(device)
    snap = pathlib.Path(snapshot_download(name, **kw))
    sha = {}
    for f in sorted(snap.glob("*.safetensors")) + sorted(snap.glob("*.bin")):
        h = hashlib.sha256()
        with open(f, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 24), b""):
                h.update(block)
        sha[f.name] = h.hexdigest()
    start = tk.bos_token_id if tk.bos_token_id is not None else tk.eos_token_id
    meta = {"repo": name, "revision": revision, "commit": snap.name, "sha256": sha, "device": device,
            "parameters": sum(p.numel() for p in model.parameters()), "start_token": start}

    def logprobs(x, y):
        with torch.no_grad():
            lp = torch.log_softmax(model(torch.from_numpy(x).to(device)).logits.float(), -1)
            return lp.gather(-1, torch.from_numpy(y).to(device).unsqueeze(-1))[..., 0].double().cpu().numpy()
    return logprobs, (lambda s: tk.encode(s, add_special_tokens=False)), start, f"{device} (torch)", meta


def load_arm(a):
    """-> (logprobs, encode, prefix, device, meta, label)."""
    from exp_0095_b2 import load, load_hf
    if a.arm == "base":
        if a.way == "authors":
            raise SystemExit("--way authors is for Hugging Face arms")
        logprobs, encode, sep, dev = load("base")
        return logprobs, encode, [sep], dev, {"export": "base450m_cont"}, a.label or "base"
    if a.device == "cpu":
        logprobs, encode, start, dev, meta = load_hf(a.repo, a.revision, a.threads)
    else:
        logprobs, encode, start, dev, meta = load_hf_on(a.repo, a.revision, a.device, a.threads)
    if a.way == "authors":
        from transformers import AutoTokenizer
        tk = AutoTokenizer.from_pretrained(a.repo, revision=a.revision, local_files_only=True)
        return logprobs, (lambda s: tk(s)["input_ids"]), [], dev, meta, a.label
    return logprobs, encode, [start], dev, meta, a.label


def rows_path(set_name: str, label: str, way: str) -> pathlib.Path:
    return LOGS / f"_exp_0100_{set_name}_{label}{'_authors' if way == 'authors' else ''}.rows.jsonl"


def run(a) -> pathlib.Path | None:
    from exp_0100_sets import load as load_set
    items = load_set(a.set, a.items)
    t = time.perf_counter()
    logprobs, encode, prefix, dev, meta, label = load_arm(a)
    load_s = time.perf_counter() - t
    texts = sorted({x for it in items for x in it["texts"]})
    if a.first:
        t = time.perf_counter()
        score_all(logprobs, token_rows(texts[:: max(1, len(texts) // a.first)][:a.first], encode, prefix), a.budget)
        took = time.perf_counter() - t
        print(f"{a.set}/{label}: {a.first} texts in {took:.0f}s; all {len(texts)} about "
              f"{took / a.first * len(texts) / 3600:.2f} h", flush=True)
        return None
    t = time.perf_counter()
    ids = token_rows(texts, encode, prefix)
    got = dict(zip(texts, score_all(logprobs, ids, a.budget)))
    took = time.perf_counter() - t
    path = rows_path(a.set, label, a.way)
    with path.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"head": {"set": a.set, "arm": label, "way": a.way, "device": dev, "threads": a.threads,
                                     "load_s": round(load_s, 1), "score_s": round(took, 1), "texts": len(texts),
                                     "tokens": int(sum(len(r) for r in ids)), "model": meta,
                                     "date": time.strftime("%Y-%m-%d")}}) + "\n")
        for it in items:
            s = [[round(got[x][0], 4), got[x][1], len(x.encode("utf-8"))] for x in it["texts"]]
            f.write(json.dumps({k: it[k] for k in it if k != "texts"} | {"s": s}, ensure_ascii=False) + "\n")
    print(f"{a.set}/{label}{' (authors)' if a.way == 'authors' else ''}: {len(items)} items, {len(texts)} texts, "
          f"{took:.0f}s -> {path.name}", flush=True)
    return path


def main(argv=None) -> None:
    from exp_0100_sets import SETS
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=SETS, required=True)
    ap.add_argument("--items", default=None, help="the set's file when not the datasets folder's (book: required)")
    ap.add_argument("--arm", choices=["base", "hf"], default="base")
    ap.add_argument("--repo")
    ap.add_argument("--revision")
    ap.add_argument("--label")
    ap.add_argument("--way", choices=["sum", "authors"], default="sum")
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--device", default="cpu", help="hf: cpu (0095's loader) or a torch device such as cuda (Colab)")
    ap.add_argument("--budget", type=int, default=4096, help="tokens a batch: rows x the longest row")
    ap.add_argument("--first", type=int, default=0, help="time N texts only; write nothing")
    a = ap.parse_args(argv)
    if a.arm == "hf" and not (a.repo and a.revision and a.label):
        ap.error("--arm hf needs --repo, --revision and --label")
    run(a)


if __name__ == "__main__":
    main()
