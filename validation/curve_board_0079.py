"""curve_board_0079 -- order 0079's learning curve: the board's three turns of 2026-11-27 answered by one arm's adapter
on torch (Colab), as one conversation, and printed for Nick (not a measure).

    CB_TALK_FORMAT=2 python validation/curve_board_0079.py --ckpt <base .pt> --adapter <arm dir> --tokenizer <json>
        [--out <arm dir>/board.json]

Each turn goes through the host's chat state as serving would make it under the curve's flags (`CB_TALK_FORMAT=2`,
`CB_TALK_MOOD=1`, `CB_MOOD_REGULATION=1`): the hormones nudged by the turn, the user's emotion read by the seat itself
(`ModelAppraiser`), every earlier turn above it (the rows carry them all); greedy, the guards off, so the reply is
the seat's own. No facts: none of the three asks for one.

Wired: STANDALONE (the curve notebook's print).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "validation"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

__wiring__ = "STANDALONE"

TURNS = ("hi there what is your mood today?", "Thanks and congrat on the reply those are some of your first words :)",
         "thanks")
FLAGS = {"CB_TALK_FORMAT": "2", "CB_TALK_MOOD": "1", "CB_MOOD_REGULATION": "1", "CB_TALK_CHECKED": "0",
         "CB_TALK_ONE_EMOJI": "0"}


def converse(emitter, turns=TURNS, max_new_tokens: int = 120) -> list[dict]:
    """The turns as one conversation through the host's chat state; -> [{user, seems, prompt, reply}]."""
    os.environ.update(FLAGS)
    from cubbyllm.affect.perception import ModelAppraiser
    from cubbyllm.emit import talk_format
    from cubbyllm.speech import chat
    from cubbyllm.speech.identity import load_facts
    facts = load_facts()
    c = chat.CubbyChat(emitter, facts)
    c.appraiser = ModelAppraiser(emitter, facts)
    c.history_turns = len(turns)
    out = []
    for text in turns:
        c.nudge(text)
        ctx = c.talk_context(text, "en")
        reply = emitter.emit("", max_new_tokens=max_new_tokens, context=ctx)
        out.append({"user": text, "seems": ctx.get("seems"), "prompt": talk_format.render("", ctx), "reply": reply})
        c.history.append({"user": text, "reply": reply})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for k in ("--ckpt", "--adapter", "--tokenizer"):
        ap.add_argument(k, required=True)
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)
    from talk_read_torch import TorchTalk
    got = converse(TorchTalk(a.ckpt, a.adapter, a.tokenizer))
    for t in got:
        print(f"User: {t['user']}\n  (they seem: {t['seems']})\nCubby: {t['reply']}\n")
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(got, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
