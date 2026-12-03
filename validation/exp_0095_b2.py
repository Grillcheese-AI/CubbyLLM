"""exp_0095_b2 -- order 0095's read: the B2 book's items and BLiMP scored by the 450M with no generation.

Each item is a set of whole sentences, the keyed one first (``build_b2_test.py``; BLiMP: the good and the bad
sentence of a pair). Each sentence is read by grilly2's forward pass after the document separator ``</s>`` (so its
first token has a probability too): log p of every token, summed. The item is right when the keyed sentence scores
strictly highest (primary: the sum over the sentence; secondary, beside it: the mean per token). Nothing is
generated and no model judges.

Arms: ``base`` (the export alone, ``base450m_cont``) and ``talk`` (the export with the served talk adapter, its
LoRA pair copied in as the seats do); ``lfm``, the reference row: LiquidAI's LFM2.5-2.6B base (an open model, from
the local Hugging Face cache only, never fetched here) on the CPU with torch, read the same way after its own
start-of-text token.

  <grilly2's python> validation/exp_0095_b2.py --run --set b2 --items <_b2_test/items.jsonl> --arm base
  <grilly2's python> validation/exp_0095_b2.py --run --set blimp --arm talk
  <python> validation/exp_0095_b2.py --report --items <_b2_test/items.jsonl>

Per-item rows: the book's beside its items (off-repo: ``results_<arm>.jsonl``); BLiMP's in ``validation/logs/
_exp_0095_blimp_<arm>.rows.jsonl`` (untracked). ``--report`` -> ``validation/logs/exp_0095_b2_<date>.json``: counts and
scores only (``exp_0095_stats``).

Wired: STANDALONE (order 0095's read).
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


def items_of(which: str, path: str | None) -> list[dict]:
    if which == "b2":
        return [json.loads(l) for l in open(path, encoding="utf-8")]
    from cubbyllm.local_paths import expand
    p = path or expand("$CUBBY_DATASETS/blimp/blimp.jsonl")
    return [{"id": f"{r['UID']}/{r['pair_id']}", "area": r["UID"], "field": r["field"], "kind": "pair",
             "sentences": [r["sentence_good"], r["sentence_bad"]], "chance": 0.5} for r in map(json.loads, open(p))]


def rows_path(which: str, items: str | None, arm: str) -> pathlib.Path:
    if which == "b2":
        return pathlib.Path(items).parent / f"results_{arm}.jsonl"
    return LOGS / f"_exp_0095_blimp_{arm}.rows.jsonl"


def score(logprobs, encode, sentences: list[str], sep: int, batch: int) -> dict:
    """{sentence: (summed log p, tokens)}; `logprobs(x, y)` -> log p(y | x) for every position (B, T)."""
    uniq = sorted(set(sentences), key=lambda s: len(encode(s)))
    out = {}
    for i in range(0, len(uniq), batch):
        chunk = uniq[i:i + batch]
        ids = [[sep] + encode(s) for s in chunk]
        T = max(len(r) for r in ids)
        x = np.zeros((len(chunk), T), np.int64)
        for r, row in enumerate(ids):
            x[r, :len(row)] = row
        y = np.concatenate([x[:, 1:], np.zeros((len(chunk), 1), np.int64)], 1)
        lp = logprobs(x, y)
        for r, (s, row) in enumerate(zip(chunk, ids)):
            n = len(row) - 1                             # the sentence's tokens, each predicted from all before it
            out[s] = (float(lp[r, :n].sum()), n)
    return out


def judge(item: dict, scores: dict) -> dict:
    """right (primary: summed log p) and right_mean (per token): the keyed sentence strictly above every other."""
    s = [scores[x] for x in item["sentences"]]
    tot, mean = [a for a, _ in s], [a / max(n, 1) for a, n in s]
    return {"right": all(tot[0] > t for t in tot[1:]), "right_mean": all(mean[0] > m for m in mean[1:]),
            "margin": round(tot[0] - max(tot[1:]), 3)}


def load(arm: str):
    """The 450M on grilly2 (the export the preset serves), with the talk adapter's pair copied in for ``talk``."""
    from safetensors.numpy import load_file
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    from cubbyllm.ops import grilly_seats as ops
    export = expand("$CUBBY_MODELS/base450m_cont/grilly")
    model, _cfg = ops.load_export(export)
    g = ops.grilly()
    from grilly.nn import functional as GF
    if arm == "talk":
        d = pathlib.Path(expand("$CUBBY_MODELS/base450m_cont/talk_v3a"))
        meta = json.loads((d / "talk_lora.json").read_text(encoding="utf-8"))
        wrapped = ops.wrap_lora(model, meta["rank"], meta["alpha"], meta["targets"])
        t = load_file(str(d / "talk_lora.safetensors"))
        ops.copy_pair(wrapped, {p: (t[f"{p}.lora_A.weight"], t[f"{p}.lora_B.weight"]) for p in wrapped}, g)
    tk = Tokenizer.from_file(str(pathlib.Path(export) / "tokenizer.json"))

    def logprobs(x, y):
        with g.no_grad():
            lp = GF.log_softmax(model(g.from_numpy(x)).logits, -1)
            return lp.gather(-1, g.from_numpy(np.ascontiguousarray(y)).unsqueeze(-1)).numpy()[..., 0].astype(np.float64)
    return logprobs, (lambda s: tk.encode(s).ids), tk.token_to_id("</s>"), ops.device_name(g)


def load_lfm(threads: int = 6):
    """LFM2.5-2.6B (the base, not a fine-tune) from the local cache, on the CPU; the same logprobs contract."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(threads)
    name = "LiquidAI/LFM2.5-2.6B"
    tk = AutoTokenizer.from_pretrained(name, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(name, local_files_only=True, dtype=torch.float32).eval()

    def logprobs(x, y):
        with torch.no_grad():
            lp = torch.log_softmax(model(torch.from_numpy(x)).logits.float(), -1)
            return lp.gather(-1, torch.from_numpy(y).unsqueeze(-1))[..., 0].double().numpy()
    return logprobs, (lambda s: tk.encode(s, add_special_tokens=False)), tk.bos_token_id, "cpu (torch)"


def run(a) -> None:
    items = items_of(a.set, a.items)
    t = time.perf_counter()
    logprobs, encode, sep, dev = load_lfm() if a.arm == "lfm" else load(a.arm)
    load_s = time.perf_counter() - t
    t = time.perf_counter()
    scores = score(logprobs, encode, [s for it in items for s in it["sentences"]], sep, a.batch)
    took = time.perf_counter() - t
    path = rows_path(a.set, a.items, a.arm)
    with path.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"head": {"set": a.set, "arm": a.arm, "device": dev, "load_s": round(load_s, 1),
                                     "score_s": round(took, 1), "sentences": len(scores),
                                     "date": time.strftime("%Y-%m-%d")}}) + "\n")
        for it in items:
            f.write(json.dumps({k: it.get(k) for k in ("id", "section", "area", "field", "kind", "chance", "passage")}
                               | judge(it, scores)) + "\n")
    print(f"{a.set}/{a.arm}: {len(items)} items, {len(scores)} sentences, {took:.0f}s -> {path}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--set", choices=["b2", "blimp"], default="b2")
    ap.add_argument("--items", default=None, help="the book's items.jsonl (b2); BLiMP's default is the datasets'")
    ap.add_argument("--arm", choices=["base", "talk", "lfm"], default="base")
    ap.add_argument("--batch", type=int, default=16)
    a = ap.parse_args()
    if a.report:
        from exp_0095_stats import report
        return report(a.items)
    if not a.run:
        ap.error("--run or --report")
    run(a)


if __name__ == "__main__":
    main()
