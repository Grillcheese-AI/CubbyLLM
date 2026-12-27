"""cubbyllm/speech/talk_seed.py -- order 0171, rule c (``CB_TALK_SEED=1``; off by default, and off the talk draft is
seeded as before, by ``chat._turns``): the talk draft is seeded by the turn's own state, not by how many talk draws
the brain has made since it booted (which, on the API, counts every session's draws).

The turn's own state:
- **the prompt** as the seat is shown it (``chat.with_history``): the question and the session's previous exchange;
- **the mood:** ``chat.state``, the hormones, each rounded to ``DIGITS`` places;
- **the draw's index in the turn** (0, 1, ...), so a second draw in one turn (the larger cap, a draft a draw) is not
  the first one again.
The same question in the same state draws the same reply, whatever came before in the process.

Wired: WIRED (``cubbyllm/speech/chat_draws.py``).
"""
from __future__ import annotations

import hashlib
import json
import os

__wiring__ = "WIRED"

FLAG = "CB_TALK_SEED"
DIGITS = 3


def on() -> bool:
    return os.environ.get(FLAG, "0") == "1"


def mood(state) -> list:
    """The hormones as a sorted list of (name, value rounded); a value that is not a number is kept as text."""
    out = []
    for k, v in sorted((state or {}).items()):
        out.append([str(k), round(float(v), DIGITS) if isinstance(v, (int, float)) else str(v)])
    return out


def seed(chat, prompt: str) -> int:
    """The seed of the turn's next draw: from the prompt, the mood and the draw's index in the turn."""
    k = getattr(chat, "_seed_draw", 0)
    chat._seed_draw = k + 1
    blob = json.dumps([prompt, mood(getattr(chat, "state", None)), k], ensure_ascii=False)
    return int.from_bytes(hashlib.sha256(blob.encode("utf-8")).digest()[:4], "big") & 0x7FFFFFFF   # 31 bits


def new_turn(chat) -> None:
    """A talk turn begins: its draws count from 0."""
    chat._seed_draw = 0
