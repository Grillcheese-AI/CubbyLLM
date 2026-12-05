"""Order 0105, step 2.1: the prompts, frozen at home. A served pool of 0104 is replayed without drafting, and each
turn's exact talk-seat input is written (``talk_prompt(prompt, context)`` and the steer's prefix, as
``Cubby450mTalk.emit_samples`` builds it, before the cut to the seat's context).

How: the pool's conversation is played again through ``CubbyChat.turn`` with the pool's own facts and route for each
turn and the same flags; ``chat_draws._draw`` is replaced by a capture that returns the pool's spoken reply as every
draft, so no draft is decoded. The perception reads (the mood, the ``They seem:`` word) run on the real seat, as
served, so the card is used. After each turn the history holds the pool's spoken reply even when today's checks
would have said another (counted as ``diverged``). The history in every prompt is therefore talk_v3a's (``today``)
or A's (``rows``), as the order says.

Three shapes: ``today`` (``pool_v3a_s0``), ``rows`` (``pool_curve_A_s0``), and ``rows_bare``: ``rows`` with its
``Mood:``, ``Shade:`` and ``They seem:`` lines taken out. For each, the count of prompts over 512 tokens (the base's
attention window) and over 2,048 (the trainer's limit) by the base's tokenizer, and the longest.

  <grilly2's python> validation/sft/served_0104.py --dump-contexts --pool <pool_v3a_s0.jsonl> --prompt today \
      --adapter <talk_v3a> --out <contexts_today.jsonl>
  (``--prompt rows`` writes ``rows`` and, beside it, ``rows_bare``)

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import json
import pathlib
import re

__wiring__ = "STANDALONE"

BARE = re.compile(r"^\s*(Mood|Shade|They seem)\s*:.*(?:\r?\n|$)", re.M)


def bare(text: str) -> str:
    """The rows' shape with its Mood:, Shade: and They seem: lines taken out."""
    return BARE.sub("", text)


class Capture:
    """Stands in for ``chat_draws._draw``: keeps the seat's exact input and returns the pool's reply as each draft."""

    def __init__(self):
        self.reply, self.texts = "", []

    def __call__(self, chat, prompt, draws, system, ctx, temp, steered, cap, until):
        from cubbyllm.emit.talk import talk_prompt
        steer = (ctx or {}).get("steer") if isinstance(ctx, dict) else None
        prefix = (steer or {}).get("prefix") or ""
        self.texts.append(talk_prompt(prompt, ctx) + ((" " + prefix) if prefix else ""))
        return [(self.reply, False)] * max(1, int(draws))


def replay(emitter, conv: dict, seed: int = 0) -> list[dict]:
    """[{id, n, lang, text, diverged}] for one pooled conversation, the pool's replies spoken."""
    from cubbyllm.affect.perception import ModelAppraiser
    from cubbyllm.reasoning.fact_words import say_all
    from cubbyllm.speech import chat, chat_draws
    from cubbyllm.speech.identity import load_facts
    facts = load_facts()
    c = chat.CubbyChat(emitter, facts)
    c.appraiser = ModelAppraiser(emitter, facts)
    c.history_turns = len(conv["turns"])
    c._turns = int(seed) * 100_000
    cap, real = Capture(), chat_draws._draw
    chat_draws._draw = cap
    out, kept_facts = [], []
    try:
        for n, t in enumerate(conv["turns"], 1):
            cap.reply, cap.texts = t["reply"], []
            c.nudge(t["user"])
            said = say_all(t.get("facts") or [], "1")
            c.turn_facts = list(said) or None
            c.facts_kept = list(kept_facts)
            rec = c.turn(t["user"], mediate=False)
            c.turn_facts = None
            kept_facts += [f for f in said if f not in kept_facts]
            diverged = rec["reply"] != t["reply"]
            if diverged and c.history:
                c.history[-1]["reply"] = t["reply"]        # the conversation goes on with the pool's spoken reply
            out.append({"id": conv["id"], "n": n, "lang": conv["lang"], "text": cap.texts[0] if cap.texts else None,
                        "diverged": diverged})
    finally:
        chat_draws._draw = real
    return out


def counts(rows: list[dict], encode) -> dict:
    lens = [len(encode(r["text"])) for r in rows if r["text"] is not None]
    return {"prompts": len(lens), "no_draw": sum(r["text"] is None for r in rows),
            "over_512": sum(x > 512 for x in lens), "over_2048": sum(x > 2048 for x in lens),
            "longest": max(lens, default=0), "mean": round(sum(lens) / len(lens), 1) if lens else 0.0,
            "diverged": sum(r["diverged"] for r in rows)}


def run(a, emitter) -> int:
    """``served_0104 --dump-contexts``: replay ``--pool`` and write each shape's prompts, then the counts."""
    import datetime
    pool = [json.loads(l) for l in open(a.pool, encoding="utf-8")][: a.first or None]
    rows = [r for conv in pool for r in replay(emitter, conv, a.seed)]
    shapes = {a.prompt: rows}
    if a.prompt == "rows":
        shapes["rows_bare"] = [{**r, "text": bare(r["text"]) if r["text"] is not None else None} for r in rows]
    tok = emitter.trunk.tokenizer
    encode = lambda s: tok.encode(s).ids  # noqa: E731
    out = pathlib.Path(a.out)
    res = {"order": "0105", "step": "2.1", "date": datetime.date.today().isoformat(),
           "pool": pathlib.Path(a.pool).stem, "adapter": pathlib.Path(a.adapter).name, "shapes": {}}
    for shape, rs in shapes.items():
        path = out.with_name(out.stem.replace(a.prompt, shape) if a.prompt in out.stem else f"{out.stem}_{shape}")
        path = path.with_suffix(".jsonl")
        with open(path, "w", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps({**r, "shape": shape}, ensure_ascii=False) + "\n")
        res["shapes"][shape] = counts(rs, encode)
        print(shape, res["shapes"][shape], "->", path, flush=True)
    if a.log:
        pathlib.Path(a.log).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    return 0
