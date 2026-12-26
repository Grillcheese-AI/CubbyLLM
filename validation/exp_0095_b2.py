"""exp_0095_b2 -- order 0095's read: the B2 book's items and BLiMP scored by the 450M with no generation.

Each item is a set of whole sentences, the keyed one first (``build_b2_test.py``; BLiMP: the good and the bad
sentence of a pair). Each sentence is read by grilly2's forward pass after the document separator ``</s>`` (so its
first token has a probability too): log p of every token, summed. The item is right when the keyed sentence scores
strictly highest (primary: the sum over the sentence; secondary, beside it: the mean per token). Nothing is
generated and no model judges.

Arms: ``base`` (the export alone, ``base450m_cont``) and ``talk`` (the export with the served talk adapter, its
LoRA pair copied in as the seats do); ``lfm``, the reference row: LiquidAI's LFM2.5-2.6B base (an open model, from
the local Hugging Face cache only, never fetched here) on the CPU with torch, read the same way after its own
start-of-text token; ``hf`` (0095's addendum), any Hugging Face causal model by repository and revision, read as
lfm is (``--repo --revision --label``; from the local cache only, so the fetch is a separate, approved step), its
rows under its label, and its commit, weights' SHA-256 and parameter count in the rows' head.

  <grilly2's python> validation/exp_0095_b2.py --run --set blimp --arm hf --repo EleutherAI/pythia-410m
      --revision <commit> --label pythia410m_step4000 [--first 2000 | --per-phenomenon 200]
  <grilly2's python> validation/exp_0095_b2.py --run --set b2 --items <_b2_test/items.jsonl> --arm base
  <grilly2's python> validation/exp_0095_b2.py --run --set blimp --arm talk
  <python> validation/exp_0095_b2.py --report --items <_b2_test/items.jsonl>

Order 0144 item 6, another trunk on the same read: ``--export <dir> --label <name>`` reads the base (or talk) arm on
any export of `validation/export_base.py` (base-v2 included, on grilly2's port), its tokenizer the export's
``tokenizer.json`` unless ``--tokenizer``; ``--arm ckpt --ckpt <train_base.py checkpoint> --tokenizer <json> --label``
reads the same trunk in torch on the CPU (`export_base.load_trunk`), the parity row; ``--parity A,B`` compares two
arms' rows of one set item by item (the largest margin difference, the items whose verdict differs). Without these
flags the read is as it was.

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


def load(arm: str, adapter: str | None = None, export: str | None = None, tokenizer: str | None = None):
    """The 450M on grilly2 (the export the preset serves), with the talk adapter's pair copied in for ``talk``
    (the served talk_v3a, or ``adapter``: another talk adapter's dir, e.g. a curve arm's)."""
    from safetensors.numpy import load_file
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    from cubbyllm.ops import grilly_seats as ops
    export = export or expand("$CUBBY_MODELS/base450m_cont/grilly")
    model, _cfg = ops.load_export(export)
    g = ops.grilly()
    from grilly.nn import functional as GF
    if arm == "talk":
        d = pathlib.Path(adapter or expand("$CUBBY_MODELS/base450m_cont/talk_v3a"))
        meta = json.loads((d / "talk_lora.json").read_text(encoding="utf-8"))
        wrapped = ops.wrap_lora(model, meta["rank"], meta["alpha"], meta["targets"])
        t = load_file(str(d / "talk_lora.safetensors"))
        ops.copy_pair(wrapped, {p: (t[f"{p}.lora_A.weight"], t[f"{p}.lora_B.weight"]) for p in wrapped}, g)
    tk = Tokenizer.from_file(tokenizer or str(pathlib.Path(export) / "tokenizer.json"))

    def logprobs(x, y):
        with g.no_grad():
            lp = GF.log_softmax(model(g.from_numpy(x)).logits, -1)
            return lp.gather(-1, g.from_numpy(np.ascontiguousarray(y)).unsqueeze(-1)).numpy()[..., 0].astype(np.float64)
    return logprobs, (lambda s: tk.encode(s).ids), tk.token_to_id("</s>"), ops.device_name(g)


def load_ckpt(path: str, tokenizer: str, threads: int = 6):
    """A trainer checkpoint read in torch on the CPU, the same logprobs contract: the parity row for its export."""
    import torch
    from tokenizers import Tokenizer
    from export_base import load_trunk
    torch.set_num_threads(threads)
    model, _left_out = load_trunk(path)
    model.eval()
    tk = Tokenizer.from_file(tokenizer)

    def logprobs(x, y):
        with torch.no_grad():
            lp = torch.log_softmax(model.forward(torch.from_numpy(x)).float(), -1)
            return lp.gather(-1, torch.from_numpy(y).unsqueeze(-1))[..., 0].double().numpy()
    return logprobs, (lambda s: tk.encode(s).ids), tk.token_to_id("</s>"), "cpu (torch)"


def parity(which: str, items: str | None, arms: list[str]) -> dict:
    """Two arms' rows of one set, item by item: how far the margins are apart and where the verdicts differ."""
    a, b = ({r["id"]: r for r in map(json.loads, rows_path(which, items, arm).open(encoding="utf-8")) if "id" in r}
            for arm in arms)
    both = sorted(set(a) & set(b))
    diff = [abs(a[i]["margin"] - b[i]["margin"]) for i in both]
    return {"set": which, "arms": arms, "items": len(both), "only_one": len(set(a) ^ set(b)),
            "max_margin_diff": round(max(diff), 4) if diff else None,
            "verdict_differs": sum(a[i]["right"] != b[i]["right"] for i in both),
            "right": {arms[0]: sum(a[i]["right"] for i in both), arms[1]: sum(b[i]["right"] for i in both)}}


def load_lfm(threads: int = 6):
    """LFM2.5-2.6B (the base, not a fine-tune) from the local cache, on the CPU; the same logprobs contract."""
    return load_hf("LiquidAI/LFM2.5-2.6B", None, threads)[:4]


def load_hf(name: str, revision: str | None, threads: int = 6):
    """Any causal model from the local Hugging Face cache, on the CPU in fp32, read after its start-of-text token;
    -> (logprobs, encode, start id, device, meta: commit, weights' SHA-256, parameters)."""
    import hashlib
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(threads)
    kw = dict(local_files_only=True, revision=revision)
    tk = AutoTokenizer.from_pretrained(name, **kw)
    model = AutoModelForCausalLM.from_pretrained(name, dtype=torch.float32, **kw).eval()
    snap = pathlib.Path(snapshot_download(name, **kw))
    sha = {}
    for f in sorted(snap.glob("*.safetensors")):
        h = hashlib.sha256()
        with open(f, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 24), b""):
                h.update(block)
        sha[f.name] = h.hexdigest()
    start = tk.bos_token_id if tk.bos_token_id is not None else tk.eos_token_id
    assert start is not None, f"{name}: no start-of-text token"
    meta = {"repo": name, "revision": revision, "commit": snap.name, "sha256": sha,
            "parameters": sum(p.numel() for p in model.parameters()), "start_token": start}

    def logprobs(x, y):
        with torch.no_grad():
            lp = torch.log_softmax(model(torch.from_numpy(x)).logits.float(), -1)
            return lp.gather(-1, torch.from_numpy(y).unsqueeze(-1))[..., 0].double().numpy()
    return logprobs, (lambda s: tk.encode(s, add_special_tokens=False)), start, "cpu (torch)", meta


def sample(items: list[dict], per: int, seed: int = 95) -> list[dict]:
    """`per` items a BLiMP phenomenon (area), seeded; the items' order kept."""
    import random
    by = {}
    for it in items:
        by.setdefault(it["area"], []).append(it["id"])
    rng = random.Random(seed)
    keep = {i for a in sorted(by) for i in rng.sample(by[a], min(per, len(by[a])))}
    return [it for it in items if it["id"] in keep]


def run(a) -> None:
    items = items_of(a.set, a.items)
    if a.per_phenomenon:
        items = sample(items, a.per_phenomenon)
    t = time.perf_counter()
    meta, arm = {}, a.arm
    if a.arm == "hf":
        logprobs, encode, sep, dev, meta = load_hf(a.repo, a.revision)
        arm = a.label
    else:
        logprobs, encode, sep, dev = (load_lfm() if a.arm == "lfm" else load_ckpt(a.ckpt, a.tokenizer)
                                      if a.arm == "ckpt" else load(a.arm, a.adapter, a.export, a.tokenizer))
        arm = a.label or arm
    load_s = time.perf_counter() - t
    sents = [s for it in items for s in it["sentences"]]
    if a.first:                                          # a timing only: no rows written
        t = time.perf_counter()
        score(logprobs, encode, sents[:a.first], sep, a.batch)
        took = time.perf_counter() - t
        n = len(set(sents))
        print(f"{arm}: {a.first} sentences in {took:.0f}s; all {n} would take {took / a.first * n / 3600:.1f} h",
              flush=True)
        return
    t = time.perf_counter()
    scores = score(logprobs, encode, sents, sep, a.batch)
    took = time.perf_counter() - t
    path = rows_path(a.set, a.items, arm)
    with path.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"head": {"set": a.set, "arm": arm, "device": dev, "load_s": round(load_s, 1),
                                     "score_s": round(took, 1), "sentences": len(scores),
                                     "per_phenomenon": a.per_phenomenon, "model": meta,
                                     "date": time.strftime("%Y-%m-%d")}}) + "\n")
        for it in items:
            f.write(json.dumps({k: it.get(k) for k in ("id", "section", "area", "field", "kind", "chance", "passage")}
                               | judge(it, scores)) + "\n")
    print(f"{a.set}/{arm}: {len(items)} items, {len(scores)} sentences, {took:.0f}s -> {path}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--set", choices=["b2", "blimp"], default="b2")
    ap.add_argument("--items", default=None, help="the book's items.jsonl (b2); BLiMP's default is the datasets'")
    ap.add_argument("--arm", choices=["base", "talk", "lfm", "hf", "ckpt"], default="base")
    ap.add_argument("--export", help="base/talk: another export's dir (with --label); default the 450M's")
    ap.add_argument("--ckpt", help="ckpt: a train_base.py checkpoint, read in torch (with --tokenizer, --label)")
    ap.add_argument("--tokenizer", help="ckpt: the tokenizer; base/talk: instead of the export's")
    ap.add_argument("--parity", help="A,B: two arms' rows of --set compared item by item")
    ap.add_argument("--repo", help="hf: the Hugging Face repository")
    ap.add_argument("--revision", help="hf: the commit (as fetched)")
    ap.add_argument("--label", help="hf: the rows' name, e.g. pythia410m_step4000; talk with --adapter: its name")
    ap.add_argument("--adapter", help="talk: another talk adapter's dir (default the served talk_v3a)")
    ap.add_argument("--first", type=int, default=0, help="time the first N sentences only; write nothing")
    ap.add_argument("--per-phenomenon", type=int, default=0, help="BLiMP: N pairs a phenomenon (seed 95)")
    ap.add_argument("--batch", type=int, default=16)
    a = ap.parse_args()
    if a.report:
        from exp_0095_stats import report
        return report(a.items)
    if a.parity:
        return print(json.dumps(parity(a.set, a.items, a.parity.split(","))))
    if not a.run:
        ap.error("--run or --report")
    if a.arm == "hf" and not (a.repo and a.revision and a.label):
        ap.error("--arm hf needs --repo, --revision and --label")
    if a.adapter and not (a.arm == "talk" and a.label):
        ap.error("--adapter goes with --arm talk and a --label")
    if (a.export or a.arm == "ckpt") and not a.label:
        ap.error("--export and --arm ckpt need a --label (the 450M's rows keep their names)")
    if a.arm == "ckpt" and not (a.ckpt and a.tokenizer):
        ap.error("--arm ckpt needs --ckpt and --tokenizer")
    run(a)


if __name__ == "__main__":
    main()
