"""exp_0100_gen -- order 0100's generation check: the first 200 bytes of new Wikipedia articles, continued.

Prompts: the first 100 kept articles a language (``exp_0100_wiki.py``'s seeded order), each cut to its first 200
bytes on a character boundary. Each prompt is read after the model's start token and continued by 128 new tokens
(fewer when the model ends the text), twice: greedy, and sampled (temperature 0.8, top-k 40, top-p 1, no repetition
penalty; seeded by batch). The base runs on grilly2's ``generate`` (the seats' call), one prompt at a time; a
Hugging Face model on transformers' ``generate`` on the CPU, 25 prompts a batch, left-padded.

Counted, per reply (the new text only): **a loop**, a word 4-gram (lower case, split at spaces) three times or more;
**distinct pairs**, the share of the reply's word pairs that are distinct; **the language**, fastText's ``lid.176``
on the reply (under 0.5: unsure). The replies stay off the repo (``validation/logs/_exp_0100_gen_<label>.jsonl``,
untracked); the report counts them.

  <grilly2's python> validation/exp_0100_gen.py --lid <lid.176.bin> --arm hf --repo <repo> --revision <c> --label <l>
  <grilly2's python> validation/exp_0100_gen.py --lid <lid.176.bin> --arm base

Wired: STANDALONE (order 0100's read).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
NEW, TEMP, TOP_K, PROMPT_BYTES = 128, 0.8, 40, 200


def head_bytes(text: str, n: int = PROMPT_BYTES) -> str:
    return text.encode("utf-8")[:n].decode("utf-8", errors="ignore")


def prompts(lang: str, n: int = 100, path=None) -> list[dict]:
    from exp_0100_sets import _ds
    p = path or _ds(f"wiki_new_0100/{lang}_articles.jsonl")
    rows = [json.loads(l) for l in open(p, encoding="utf-8")][:n]
    return [{"id": f"{lang}/{r['pageid']}", "lang": lang, "prompt": head_bytes(r["text"])} for r in rows]


def loop(words: list[str], n: int = 4, times: int = 3) -> bool:
    c = collections.Counter(tuple(words[i:i + n]) for i in range(len(words) - n + 1))
    return any(v >= times for v in c.values())


def distinct_pairs(words: list[str]) -> float | None:
    pairs = list(zip(words, words[1:]))
    return len(set(pairs)) / len(pairs) if pairs else None


def measures(reply: str, lid=None) -> dict:
    w = reply.lower().split()
    out = {"words": len(w), "loop": loop(w), "distinct_pairs": distinct_pairs(w)}
    if lid is not None:
        line = " ".join(reply.split())
        got = lid.f.predict(line, 1, 0.0, "replace") if line else []   # the low-level call (NumPy 2)
        prob, lab = (got[0][0], got[0][1].replace("__label__", "")) if got else (0.0, "")
        out["reply_lang"] = "unsure" if prob < 0.5 else lab
    return out


def hf_generator(repo: str, revision: str, threads: int, batch: int = 25, device: str = "cpu"):
    """A batch of prompts at a time (left-padded, the start token first); a sampled batch seeded once."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    torch.set_num_threads(threads)
    tk = AutoTokenizer.from_pretrained(repo, revision=revision, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(repo, revision=revision, local_files_only=True,
                                                 dtype=torch.float32).eval().to(device)
    start = tk.bos_token_id if tk.bos_token_id is not None else tk.eos_token_id
    pad = tk.pad_token_id if tk.pad_token_id is not None else tk.eos_token_id

    def gen(prompts: list[str], sampled: bool, seed: int) -> list[str]:
        out = []
        for i in range(0, len(prompts), batch):
            rows = [[start] + tk.encode(x, add_special_tokens=False) for x in prompts[i:i + batch]]
            T = max(len(r) for r in rows)
            ids = torch.tensor([[pad] * (T - len(r)) + r for r in rows]).to(device)
            mask = torch.tensor([[0] * (T - len(r)) + [1] * len(r) for r in rows]).to(device)
            torch.manual_seed(seed + i)
            kw = dict(do_sample=True, temperature=TEMP, top_k=TOP_K, top_p=1.0) if sampled else dict(do_sample=False)
            with torch.no_grad():
                got = model.generate(ids, attention_mask=mask, max_new_tokens=NEW, repetition_penalty=1.0,
                                     pad_token_id=pad, eos_token_id=tk.eos_token_id, **kw)
            out += [tk.decode(g[T:], skip_special_tokens=True) for g in got]
        return out
    return gen, f"{device} (torch)"


def base_generator():
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    from cubbyllm.ops import grilly_seats as ops
    export = expand("$CUBBY_MODELS/base450m_cont/grilly")
    model, _ = ops.load_export(export)
    g = ops.grilly()
    tk = Tokenizer.from_file(str(pathlib.Path(export) / "tokenizer.json"))
    eos = tk.token_to_id("</s>")

    def gen(prompts: list[str], sampled: bool, seed: int) -> list[str]:
        out = []
        for i, prompt in enumerate(prompts):              # one row at a time: grilly2's generate takes even rows
            row = [eos] + tk.encode(prompt).ids
            got = ops.generate(model, [row], NEW, eos, temperature=TEMP if sampled else 0.0, top_k=TOP_K,
                               seed=seed + i, g=g)
            out.append(tk.decode([t for t in got[0][len(row):] if t != eos]))
        return out
    return gen, ops.device_name(g)


def relabel(path: pathlib.Path, lid) -> int:
    """Add ``reply_lang`` to a replies file written where fastText's model was not at hand."""
    lines = [json.loads(l) for l in open(path, encoding="utf-8")]
    rows = [lines[0]] + [r | measures(r["reply"], lid) for r in lines[1:]]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print("relabelled", len(rows) - 1, "replies in", path.name)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["base", "hf"], default="base")
    ap.add_argument("--repo")
    ap.add_argument("--revision")
    ap.add_argument("--label")
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--lid", help="fastText's lid.176.bin (local); without it, the language is labelled later")
    ap.add_argument("--relabel", help="a replies file written without --lid: add each reply's language, in place")
    a = ap.parse_args(argv)
    lid = None
    if a.lid:
        import fasttext
        lid = fasttext.load_model(a.lid)
    if a.relabel:
        return relabel(pathlib.Path(a.relabel), lid)
    gen, dev = base_generator() if a.arm == "base" else hf_generator(a.repo, a.revision, a.threads, device=a.device)
    label = a.label or a.arm
    path = LOGS / f"_exp_0100_gen_{label}.jsonl"
    t = time.time()
    with path.open("w", encoding="utf-8") as f:
        f.write(json.dumps({"head": {"arm": label, "device": dev, "new_tokens": NEW, "temperature": TEMP,
                                     "top_k": TOP_K, "date": time.strftime("%Y-%m-%d")}}) + "\n")
        for lang in ("en", "fr"):
            ps = prompts(lang, a.n)
            for sampled in (False, True):
                for p, reply in zip(ps, gen([p["prompt"] for p in ps], sampled, seed=100)):
                    f.write(json.dumps(p | {"mode": "sampled" if sampled else "greedy", "reply": reply}
                                       | measures(reply, lid), ensure_ascii=False) + "\n")
            print(f"{label} {lang}: {time.time() - t:.0f}s", flush=True)
    print("->", path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
