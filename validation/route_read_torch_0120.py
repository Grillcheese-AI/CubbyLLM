"""Order 0120's route read of the seat alone, in torch (Colab, after the route LoRA trains): on each held set
(`validation/builders/route_rows_0120.py`, never trained on), the share of requests whose proposed FIRST item is the
set's item (the P arm's route read), what it proposed instead, the programs with no route or an item off the menu,
and the time a request (greedy, batched). The thalamus's arm (T) and the end-to-end line need the served stack:
they are `validation/exp_0120_read.py`'s, on the local card.

    python validation/route_read_torch_0120.py --ckpt <base450m_cont_final.pt> --adapter <route lora dir> \
        --tokenizer <bbpe128k.json> --held-dir <route_0120 folder> --out <json> [--batch 32] [--max-new 96]

Wired: STANDALONE (order 0120's read; the notebook `notebooks/route_0120.ipynb` runs it).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

from cubbyllm.reasoning import think_route as TR  # noqa: E402

__wiring__ = "STANDALONE"
ITEMS = ("facts", "plans", "math", "talk", "memory")


def score(item: str, programs: list[str]) -> dict:
    """The route read of one held set from the seat's programs."""
    firsts, empty, off = Counter(), 0, Counter()
    for p in programs:
        items, rejected = TR.parse(p, menu=TR.MENU)
        off.update(rejected)
        if not items:
            empty += 1
            continue
        firsts[items[0]] += 1
    n = len(programs)
    return {"n": n, "right": firsts[item], "right_share": round(firsts[item] / n, 4) if n else None,
            "first_items": dict(firsts.most_common()), "no_route": empty, "off_menu": dict(off)}


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--held-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--max-new", type=int, default=96)
    a = ap.parse_args(argv)
    import torch
    from tokenizers import Tokenizer
    import dev_read_torch as D
    from cubbyllm.emit.format import PROMPT_HEAD, PROMPT_TAIL, decode_program
    from train_base import load_base
    from train_emitter_torch import ADAPTER
    from train_talk_torch import load_adapter
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tk = Tokenizer.from_file(a.tokenizer)
    eos = tk.token_to_id("</s>")
    model = load_base(a.ckpt, str(dev))
    for p in model.parameters():
        p.requires_grad_(False)
    load_adapter(model, a.adapter, ADAPTER)
    rep = {"order": "0120", "date": time.strftime("%Y-%m-%d"), "device": str(dev), "adapter": os.path.basename(
        os.path.normpath(a.adapter)), "items": {}}
    for item in ITEMS:
        path = os.path.join(a.held_dir, f"held_{item}.jsonl")
        rows = [json.loads(x) for x in open(path, encoding="utf-8")]
        ids = [tk.encode(PROMPT_HEAD + r["text"] + PROMPT_TAIL).ids for r in rows]
        t0 = time.perf_counter()
        with torch.no_grad():
            out = D.greedy_rows(model, ids, eos, a.max_new, dev, a.batch, D.stepper_for(model, dev))
        secs = time.perf_counter() - t0
        programs = [decode_program(tk, o, eos) for o in out]
        rep["items"][item] = {**score(item, programs), "ms_a_request_batched": round(1000 * secs / max(1, len(rows)), 1)}
        print(item, json.dumps(rep["items"][item]), flush=True)
    n = sum(v["n"] for v in rep["items"].values())
    rep["right_share_mean_over_items"] = round(sum(v["right_share"] for v in rep["items"].values()) / len(ITEMS), 4)
    rep["right_share_pooled"] = round(sum(v["right"] for v in rep["items"].values()) / n, 4)
    json.dump(rep, open(a.out, "w", encoding="utf-8"), indent=1)
    return rep


if __name__ == "__main__":
    main()
