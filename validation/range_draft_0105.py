"""range_draft_0105 -- order 0105, step 2: four drafts a turn from one version of the talk seat on one prompt shape, on
torch (Colab), drawn as the served chat draws them. It writes the drafts and nothing else; ``range_0105.py`` counts.

    python validation/range_draft_0105.py --ckpt <base .pt> --tokenizer <json> --adapter <dir | none>
        --contexts <contexts_<shape>.jsonl> --out <drafts.jsonl> [--draws 4] [--temperature 0.7] [--top-k 40]

The contexts are frozen at home (0104's player, ``--dump-contexts``, Code A): one JSON a line, ``id`` (the turn,
``<conversation>:<n>``), ``shape`` (``today``, ``rows`` or ``rows_bare``: ``rows`` without its ``Mood:``, ``Shade:`` and
``They seem:`` lines), ``prompt`` (the exact text the seat reads), ``user`` (the user's turn, for the cap) and ``seems``
(the ``They seem:`` word, or null). Each version drafts on the same prompts. **Code A's files**
(``contexts_0105_<shape>.jsonl``: ``id``, ``n``, ``lang``, ``text``, ``diverged``, ``shape``) are read as they are
(``turn_of``): the id is ``<id>:<n>``, the prompt is ``text``, the user's turn is the text after the prompt's last
``User:`` (``Question:`` in ``today``) (checked at home against the development set: the same on every row), and ``seems`` is its ``They seem:``
line's word (none in ``rows_bare``).

As served (``chat_draws`` under 0104's preset): temperature 0.7, top-k 40 (``grilly_seats.generate``'s), four drafts in
one batch, the cap ``talk_cap.cap_for(user)``; each draft cut by ``talk_answer`` (``CB_TALK_LINES=1``, and the
second shape's stop for ``rows``), then a draft that reached its cap cut back to its last full sentence
(``talk_cap.cut_back``; None: it is not finished), then ``clean_reply``. The seed of a turn is fixed by its id
(``seed_for``), the same for every version. The base has no adapter with ``--adapter none``. Resumable: the turns
already in ``--out`` are skipped.

Wired: STANDALONE (order 0105's Colab read).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

__wiring__ = "STANDALONE"
MAX_CTX = 2048                       # Cubby450mTalk's
SHAPES = ("today", "rows", "rows_bare")
LABELS = {"today": ("Question: ", "Answer:"), "rows": ("User: ", "Cubby:"), "rows_bare": ("User: ", "Cubby:")}


def seed_for(turn_id: str) -> int:
    return int(hashlib.sha256(f"0105:{turn_id}".encode("utf-8")).hexdigest()[:8], 16)


def turn_of(row: dict) -> dict:
    """A context row in this script's fields, from Code A's (``id, n, text, shape``) or already in them."""
    if "prompt" in row:
        return row
    text = row["text"]
    ask, say = LABELS[row["shape"]]
    assert text.rstrip().endswith(say) and ask in text, (row["id"], row["shape"])
    user = text[text.rfind(ask) + len(ask):].rstrip()
    user = user[:-len(say)].rstrip()
    seems = [ln.split(":", 1)[1].strip() for ln in text.splitlines() if ln.startswith("They seem:")]
    return {"id": f"{row['id']}:{row['n']}", "shape": row["shape"], "prompt": text, "user": user,
            "seems": seems[-1] if seems else None}


def env_for(shape: str) -> dict:
    """The served talk shape's flags that change the answer's cut: the lines kept; the second shape's stop."""
    return {"CB_TALK_LINES": "1", "CB_TALK_ONE_EMOJI": "0", "CB_TALK_FORMAT": "1" if shape == "today" else "2"}


def finish(raw: str, hit: bool, user: str, shape: str) -> dict:
    """One draft as the chat keeps it: ``text`` (after ``talk_answer``), ``cut`` (after the cap's cut back and
    ``clean_reply``; None when a capped draft holds no full sentence)."""
    from cubbyllm.emit.base import clean_reply
    from cubbyllm.emit.talk import talk_answer
    from cubbyllm.speech import talk_cap
    flags = env_for(shape)
    before = {k: os.environ.get(k) for k in flags}
    os.environ.update(flags)                     # read at call time; put back after, so nothing leaks out
    try:
        text = talk_answer(raw, user)
        kept = talk_cap.cut_back(text) if hit else text
        return {"text": text, "cut": clean_reply(kept) if kept is not None else None}
    finally:
        for k, v in before.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def load(ckpt: str, adapter: str, device: str):
    from train_base import load_base
    from train_talk_torch import load_adapter
    model = load_base(ckpt, device)
    if adapter.lower() != "none":
        load_adapter(model, adapter, "talk_lora")
    # no eval(): a CubbyModel is not an nn.Module, and nothing in cubbyllm/ or the talk adapter acts differently in
    # training (no dropout, no batch norm, no self.training branch); the drafting runs under no_grad (dev_read_torch)
    return model


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for k in ("--ckpt", "--tokenizer", "--adapter", "--contexts", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--draws", type=int, default=4)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--top-k", type=int, default=40)
    a = ap.parse_args(argv)
    import torch
    from tokenizers import Tokenizer
    from cubbyllm.speech import talk_cap
    from dev_read_torch import rows_ids, stepper_for
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    tk = Tokenizer.from_file(a.tokenizer)
    eos = tk.token_to_id("</s>")
    model = load(a.ckpt, a.adapter, str(dev))
    stepper = stepper_for(model, dev)
    version = "base" if a.adapter.lower() == "none" else os.path.basename(os.path.normpath(a.adapter))
    out = pathlib.Path(a.out)
    have = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    turns = [turn_of(json.loads(l)) for l in open(a.contexts, encoding="utf-8") if l.strip()]
    t0, n = time.perf_counter(), 0
    with open(out, "a", encoding="utf-8") as f:
        for t in turns:
            if t["id"] in have:
                continue
            assert t["shape"] in SHAPES, t["shape"]
            cap = talk_cap.cap_for(t["user"])
            ids = tk.encode(t["prompt"]).ids[-MAX_CTX:]
            torch.manual_seed(seed_for(t["id"]))
            rows = rows_ids(model, [ids] * a.draws, eos, cap, a.temperature, a.top_k, dev, None, stepper)
            drafts = [{"k": k, "tokens": len(r), "hit": len(r) >= cap, **finish(tk.decode(r), len(r) >= cap, t["user"],
                                                                                  t["shape"])}
                      for k, r in enumerate(rows)]
            f.write(json.dumps({"version": version, "shape": t["shape"], "id": t["id"], "seed": seed_for(t["id"]),
                                "cap": cap, "seems": t.get("seems"), "drafts": drafts}, ensure_ascii=False) + "\n")
            n += 1
    print(f"{version} {turns[0]['shape'] if turns else '?'}: {n} turns in {time.perf_counter() - t0:.0f}s -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
