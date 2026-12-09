"""Order 0109 (Nick's additions, 2026-12-08): two more shards for the arms, each read apart (`CB_SHARE_JSON`).

    chat   nvidia/Nemotron-SFT-Instruction-Following-Chat-v3, the `instruction_following` split (CC BY 4.0 / ODC-By):
           each conversation as plain text, "User: ...\\nAssistant: ..." turn by turn, the system line and the
           reasoning fields dropped. A conversation whose assistant text names another model or its maker
           (`OTHERS`) is left out whole, so the base never learns someone else's name as its own.
    convs  0079's drafted chats (`chat_0079_final`), as `convs_docs` says.
    math   nvidia/Nemotron-CC-Math-v1, `4plus` parquet parts (NVIDIA Data Agreement, training only): each page's text.

Each document ends with `</s>` (as every shard in the cache). The held-out tail is every document whose SHA-256 of
`0109:<shard>:<id>` starts `00` (whole documents, never in training), written after the training documents; the
training side stops at `--cap` tokens. Written: `<shard>.u32` and `<shard>_meta.json` (counts, the tail's length).

  python validation/builders/shard_0109.py chat <instruction_following.jsonl> <out dir> [--cap 300000000]
  python validation/builders/shard_0109.py convs <chat_0079_final> <out dir>
  python validation/builders/shard_0109.py math <part_000000.parquet> <part_000001.parquet> <out dir> [--cap ...]

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

__wiring__ = "STANDALONE"

OTHERS = re.compile(r"\b(openai|chatgpt|gpt-?\d|gpt-oss|glm-?\d*|zhipu|nvidia|nemotron|anthropic|claude|gemini|"
                    r"llama|meta ai|qwen|alibaba|mistral|deepseek)\b", re.I)
HELD = "00"


def held(shard: str, key: str) -> bool:
    return hashlib.sha256(f"0109:{shard}:{key}".encode()).hexdigest().startswith(HELD)


def chat_text(row: dict) -> str | None:
    """The conversation as plain text, or None (no user and assistant turn, or another model named)."""
    out = []
    for m in row.get("messages") or []:
        role, text = m.get("role"), (m.get("content") or "").strip()
        if role not in ("user", "assistant") or not text:
            continue
        if role == "assistant" and OTHERS.search(text):
            return None
        out.append(f"{'User' if role == 'user' else 'Assistant'}: {text}")
    roles = {x.split(":", 1)[0] for x in out}
    return "\n".join(out) if roles == {"User", "Assistant"} else None


def chat_docs(path: str, n: dict):
    for raw in open(path, encoding="utf-8"):
        row = json.loads(raw)
        n["rows"] += 1
        t = chat_text(row)
        if t is None:
            n["left_out"] += 1
            continue
        yield row["uuid"], t


def convs_docs(work: str, n: dict):
    """0079's drafted chats (Nick, 2026-12-08: in, the Claude-drafted rule lifted for the base): each conversation
    "User: ... / Cubby: ..." up to its first reply the merge would not keep (the gate's, then the checks added since,
    `chat_rows_0079._today`); 0079's held conversations (one in twenty) never."""
    from validation.sft import chat_conv_0079 as C
    from validation.sft import chat_rows_0079 as R
    C.WORK, C._WORDS = pathlib.Path(work), None
    for f in sorted((pathlib.Path(work) / "convs").glob("*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        n["rows"] += 1
        if R._held(c["id"]):
            n["left_out"] += 1
            continue
        out = []
        for k, t in enumerate(c["turns"]):
            if t.get("gate") != "ok" or not set(R.G.CHECKS) <= set(t.get("checks") or []) or R._today(c, k):
                break
            out += [f"User: {t['user'].strip()}", f"Cubby: {t['cubby'].strip()}"]
        if out:
            yield c["id"], "\n".join(out)
        else:
            n["left_out"] += 1


def math_docs(paths: list[str], n: dict):
    import pyarrow.parquet as pq
    for p in paths:
        f = pq.ParquetFile(p)
        for b in f.iter_batches(batch_size=2000, columns=["id", "text"]):
            for i, t in zip(b.column("id").to_pylist(), b.column("text").to_pylist()):
                n["rows"] += 1
                if t and t.strip():
                    yield i, t.strip()
                else:
                    n["left_out"] += 1


def write(shard: str, docs, out: pathlib.Path, cap: int, tk, n: dict, batch: int = 2000) -> dict:
    import numpy as np
    eos = tk.token_to_id("</s>")
    tail, buf = [], []
    tokens = 0
    tmp = out / f"{shard}.u32.tmp"

    def flush(w):
        nonlocal tokens
        ids = []
        for enc in tk.encode_batch([t for _, t in buf], add_special_tokens=False):
            ids.extend(enc.ids)
            ids.append(eos)
        np.asarray(ids, dtype=np.uint32).tofile(w)
        tokens += len(ids)
        n["train_docs"] += len(buf)
        buf.clear()

    with open(tmp, "wb") as w:
        for key, text in docs:
            if held(shard, str(key)):
                tail.append(text)
                continue
            if tokens >= cap:
                continue                                    # past the cap: only the held-out tail is still read
            buf.append((key, text))
            if len(buf) >= batch:
                flush(w)
        if buf:
            flush(w)
        train = tokens
        hold = []
        for i in range(0, len(tail), batch):
            for enc in tk.encode_batch(tail[i:i + batch], add_special_tokens=False):
                hold.extend(enc.ids)
                hold.append(eos)
        np.asarray(hold, dtype=np.uint32).tofile(w)
    os.replace(tmp, out / f"{shard}.u32")
    meta = {"order": "0109", "shard": shard, **n, "train_tokens": train, "held_out_tokens": len(hold),
            "held_out_docs": len(tail), "cap": cap, "held_out_rule": f"SHA-256 of 0109:{shard}:<id> starts {HELD}"}
    (out / f"{shard}_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    return meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("shard", choices=["chat", "math", "convs"])
    ap.add_argument("paths", nargs="+", help="the inputs, then the out dir")
    ap.add_argument("--cap", type=int, default=300_000_000)
    ap.add_argument("--tokenizer", default="")
    a = ap.parse_args(argv)
    os.environ.setdefault("RAYON_NUM_THREADS", "6")
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import expand
    tk = Tokenizer.from_file(a.tokenizer or expand(r"$CUBBY_MODELS\base450m\grilly\tokenizer.json"))
    *ins, out = a.paths
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    n = {"rows": 0, "left_out": 0, "train_docs": 0}
    docs = (chat_docs(ins[0], n) if a.shard == "chat" else convs_docs(ins[0], n) if a.shard == "convs"
            else math_docs(ins, n))
    print(json.dumps(write(a.shard, docs, out, a.cap, tk, n)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
