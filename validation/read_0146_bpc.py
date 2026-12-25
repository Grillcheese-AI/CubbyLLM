"""read_0146_bpc -- order 0146's token loss line: a run's held-out bpc, measured the same way for every run.

**The windows** are the trainer's own validation windows (``Corpus.val_batch``): ``--windows`` evenly spaced
windows of ``--seq`` tokens in each shard's held-out tail. A run of the same corpus reads the same windows.

**The loss** is the trainer's own validation loss (``make_fns``'s ``tok_loss_fn``), the fused one when
``CB_FUSED_CE=1``. **The bpc** is the total over every window: the bits of all the targets over the characters they
decode to. No mix weights enter.

**The line** (``read_0146_lines.token_line``) puts a run against the control of its own seed, with the two controls'
difference beside it.

  python validation/read_0146_bpc.py --ckpt <final.pt> --corpus <the run's corpus> --tokenizer <bbpe json>
         --out <json> [--windows 8] [--seq 2048]          (no tokenizer: bits a token)

Wired: STANDALONE (order 0146's read).
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import time

__wiring__ = "STANDALONE"
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent)]


def heldout_bpc(model, meta: dict, corpus_dir: str, seq: int, windows: int, dev, decode=None) -> dict:
    """``{"bpc", "nats", "chars", "tokens", "by_shard"}`` over the corpus's validation windows. Without ``decode``, a
    token counts as one character (bits a token). The 0146 head takes no part: it is set aside while the loss is
    built, so a joint run's trunk is read exactly as its control's."""
    import torch
    import train_base as tb
    corpus = tb.Corpus(corpus_dir, seq, tb.VAL_TOKENS, 0)
    head, model.qfhrr = getattr(model, "qfhrr", None), None
    try:
        tok_loss = tb.make_fns(model, int(meta["vocab"]), dev)[1]
    finally:
        model.qfhrr = head
    tot_nats, tot_chars, tot_tok, by = 0.0, 0, 0, {}
    for name in corpus.names:
        x, y = corpus.val_batch(name, windows)
        with torch.no_grad():
            nats = float(tok_loss(x.to(dev), y.to(dev)).double().sum())
        ids = y.ids if hasattr(y, "ids") else y
        chars = sum(len(decode(row.tolist())) for row in ids) if decode else int(ids.numel())
        by[name] = {"nats": round(nats, 3), "chars": chars, "tokens": int(ids.numel()),
                    "bpc": round(nats / math.log(2) / max(chars, 1), 5)}
        tot_nats, tot_chars, tot_tok = tot_nats + nats, tot_chars + chars, tot_tok + int(ids.numel())
    return {"bpc": round(tot_nats / math.log(2) / max(tot_chars, 1), 5), "nats": round(tot_nats, 3),
            "chars": tot_chars, "tokens": tot_tok, "windows": windows, "seq": seq, "by_shard": by}


def main(argv=None) -> int:
    import torch
    from read_0146 import load
    ap = argparse.ArgumentParser()
    for k in ("--ckpt", "--corpus", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--tokenizer", default=None, help="without it, a token counts as a character (the kit's smoke)")
    ap.add_argument("--windows", type=int, default=8)
    ap.add_argument("--seq", type=int, default=2048)
    a = ap.parse_args(argv)
    decode = None
    if a.tokenizer:
        from tokenizers import Tokenizer
        decode = Tokenizer.from_file(a.tokenizer).decode
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    t = time.time()
    model, meta = load(a.ckpt, dev)
    rec = heldout_bpc(model, meta, a.corpus, a.seq, a.windows, dev, decode=decode)
    rec |= {"order": "0146", "ckpt": pathlib.Path(a.ckpt).name, "arm": (meta.get("qfhrr") or {}).get("arm") or
            "control", "seconds": round(time.time() - t), "date": time.strftime("%Y-%m-%d")}
    pathlib.Path(a.out).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in rec.items() if k != "by_shard"}), flush=True)
    return 0


__all__ = ["heldout_bpc"]

if __name__ == "__main__":
    raise SystemExit(main())
