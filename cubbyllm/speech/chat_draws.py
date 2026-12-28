"""cubbyllm/speech/chat_draws.py -- the chat turn's drafts: one batched decode (``emit_samples``) or one decode a draft
(a steered turn, or a seat without batches), each with whether it reached its token cap. Split out of ``chat.py``
(order 0092, addendum 2), where it was inline; off, the calls are the same, word for word.

With ``CB_TALK_CAP=1`` (``talk_cap``): the cap follows the sheet (64 tokens, 160 for an explanation); a draft that
reached it is cut back to its last full sentence, or dropped; with none left, one more draw at the larger cap. With
``CB_TALK_EARLY=1`` too: ``passes`` goes to the seat, which ends the batch once two drafts that ended pass it.
In order 0118's direct mode (``talk_mode``): every draft at most 32 tokens, cut to its first sentence.

With ``CB_TALK_SEED=1`` (order 0171, ``talk_seed``) a draft is seeded by the turn's own state, not by
``chat._turns``.
With ``CB_TALK_NO_ECHO=1`` (order 0177, ``talk_echo``): when every draft says the turn back, up to two more draws,
each seeded from the turn's own seed (``again``: +k for a batch, +k times the draws for a draft at a time), without
moving ``chat._turns``; off, ``again`` is 0 and every call is as before.

Wired: WIRED (``cubbyllm/speech/chat.py``).
"""
from __future__ import annotations

from . import talk_cap, talk_echo, talk_seed, talk_whole

__wiring__ = "WIRED"


def _seed(chat, prompt: str, again: int, i: int, draws: int) -> int:
    """The draft's seed: the draw count's (or 0171's), or, for a redraw (``again`` k), the turn's first seed moved."""
    if again:
        return chat._echo_seed + again * draws + i
    chat._turns = getattr(chat, "_turns", 0) + 1
    seed = talk_seed.seed(chat, prompt) if talk_seed.on() else chat._turns   # 0171 (CB_TALK_SEED): the turn's own
    if talk_echo.on() and i == 0 and getattr(chat, "_echo_seed", None) is None:
        chat._echo_seed = seed                           # order 0177: the turn's own seed, for its redraws
    return seed


def _draw(chat, prompt: str, draws: int, system, ctx: dict, temp: float, steered: bool, cap: int, until: dict,
          again: int = 0) -> list:
    if draws > 1 and hasattr(chat.emitter, "emit_samples") and not steered:
        seed = _seed(chat, prompt, again, 0, 1)
        raws = chat.emitter.emit_samples(prompt, draws, max_new_tokens=cap,
                                         system=system, temperature=temp, seed=seed, context=ctx, **until)
        last = getattr(chat.emitter, "last", None) or {}
        hits = list(last.get("hits") or [bool(last.get("hit_limit"))] * len(raws))
        return list(zip(raws, hits))
    pairs = []
    for i in range(draws):
        seed = _seed(chat, prompt, again, i, draws)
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
    if not talk_echo.on():
        return _drafts(chat, prompt, draws, system, ctx, temp, steered, user_text, passes, 0)
    talk_echo.new_turn(chat)                             # order 0177: the turn's notes and its own seed start anew
    chat._echo_seed = None
    pairs = _drafts(chat, prompt, draws, system, ctx, temp, steered, user_text, passes, 0)
    return talk_echo.redraw(chat, pairs, user_text,
                            lambda k: _drafts(chat, prompt, draws, system, ctx, temp, steered, user_text, passes, k))


def _drafts(chat, prompt: str, draws: int, system, ctx: dict, temp: float, steered: bool, user_text: str, passes,
            again: int) -> list:
    """One round of the turn's drafts, by its mode and cap (``again``: 0, or order 0177's redraw k, passed on only
    when set, so that a stand-in ``_draw`` of the old form, as `validation/sft` replaces it, is called as before)."""
    more = (again,) if again else ()
    from . import talk_mode                              # order 0118, direct: one sentence, at most 32 tokens decoded
    if talk_mode.now() == talk_mode.DIRECT:
        chat.last_draws = {"cap": talk_mode.CAP, "larger": None, "mode": talk_mode.DIRECT}
        return talk_mode.one_sentence(_draw(chat, prompt, draws, system, ctx, temp, steered, talk_mode.CAP, {}, *more))
    if not talk_cap.on():
        return _draw(chat, prompt, draws, system, ctx, temp, steered, chat.max_new_tokens, {}, *more)
    cap = talk_cap.cap_for(user_text)
    until = {"until": passes} if passes is not None and talk_cap.early() else {}
    pairs = cut(_draw(chat, prompt, draws, system, ctx, temp, steered, cap, until, *more))
    chat.last_draws = {"cap": cap, "larger": None}
    if not pairs:
        big = talk_cap.larger(cap, chat.max_new_tokens)
        pairs = cut(_draw(chat, prompt, draws, system, ctx, temp, steered, big, until, *more))
        chat.last_draws["larger"] = big
    return pairs
