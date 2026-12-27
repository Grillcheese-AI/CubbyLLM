"""cubbyllm/speech/chat_draws.py -- the chat turn's drafts: one batched decode (``emit_samples``) or one decode a draft
(a steered turn, or a seat without batches), each with whether it reached its token cap. Split out of ``chat.py``
(order 0092, addendum 2), where it was inline; off, the calls are the same, word for word.

With ``CB_TALK_CAP=1`` (``talk_cap``): the cap follows the sheet (64 tokens, 160 for an explanation); a draft that
reached it is cut back to its last full sentence, or dropped; with none left, one more draw at the larger cap. With
``CB_TALK_EARLY=1`` too: ``passes`` goes to the seat, which ends the batch once two drafts that ended pass it.
In order 0118's direct mode (``talk_mode``): every draft at most 32 tokens, cut to its first sentence.

With ``CB_TALK_SEED=1`` (order 0171, ``talk_seed``) a draft is seeded by the turn's own state, not by
``chat._turns``.

Wired: WIRED (``cubbyllm/speech/chat.py``).
"""
from __future__ import annotations

from . import talk_cap, talk_seed, talk_whole

__wiring__ = "WIRED"


def _draw(chat, prompt: str, draws: int, system, ctx: dict, temp: float, steered: bool, cap: int, until: dict) -> list:
    if draws > 1 and hasattr(chat.emitter, "emit_samples") and not steered:
        chat._turns = getattr(chat, "_turns", 0) + 1
        seed = talk_seed.seed(chat, prompt) if talk_seed.on() else chat._turns   # 0171 (CB_TALK_SEED): the turn's own
        raws = chat.emitter.emit_samples(prompt, draws, max_new_tokens=cap,
                                         system=system, temperature=temp, seed=seed, context=ctx, **until)
        last = getattr(chat.emitter, "last", None) or {}
        hits = list(last.get("hits") or [bool(last.get("hit_limit"))] * len(raws))
        return list(zip(raws, hits))
    pairs = []
    for _ in range(draws):
        chat._turns = getattr(chat, "_turns", 0) + 1
        seed = talk_seed.seed(chat, prompt) if talk_seed.on() else chat._turns
        raw = chat.emitter.emit(prompt, context=ctx, max_new_tokens=cap,
                                system=system, temperature=temp, seed=seed)
        last = getattr(chat.emitter, "last", None) or {}
        pairs.append((raw, bool(last.get("hit_limit"))))
    return pairs


def cut(pairs: list) -> list:
    """Step 10: a draft that reached its cap, cut back to its last full sentence (then it ended), or dropped."""
    out = []
    for raw, hit in pairs:
        if hit:
            raw = talk_cap.cut_back(raw)
            if raw is None:
                continue
        out.append((raw, False))
    return out


def draw(chat, prompt: str, draws: int, system, ctx: dict, temp: float, steered: bool, user_text: str,
         passes=None) -> list:
    """[(draft, reached its cap)]; ``chat.last_draws`` notes the cap and whether the larger one was drawn."""
    if talk_seed.on():                                   # order 0171: a talk turn begins (its draws, its drops)
        talk_seed.new_turn(chat)
    if talk_whole.on():
        talk_whole.new_turn(chat)
    from . import talk_mode                              # order 0118, direct: one sentence, at most 32 tokens decoded
    if talk_mode.now() == talk_mode.DIRECT:
        chat.last_draws = {"cap": talk_mode.CAP, "larger": None, "mode": talk_mode.DIRECT}
        return talk_mode.one_sentence(_draw(chat, prompt, draws, system, ctx, temp, steered, talk_mode.CAP, {}))
    if not talk_cap.on():
        return _draw(chat, prompt, draws, system, ctx, temp, steered, chat.max_new_tokens, {})
    cap = talk_cap.cap_for(user_text)
    until = {"until": passes} if passes is not None and talk_cap.early() else {}
    pairs = cut(_draw(chat, prompt, draws, system, ctx, temp, steered, cap, until))
    chat.last_draws = {"cap": cap, "larger": None}
    if not pairs:
        big = talk_cap.larger(cap, chat.max_new_tokens)
        pairs = cut(_draw(chat, prompt, draws, system, ctx, temp, steered, big, until))
        chat.last_draws["larger"] = big
    return pairs
