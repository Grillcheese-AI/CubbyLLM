"""cubbyllm/reasoning/seat_retry.py -- order 0084: a refused plan gets more tries from the programs seat
(``CB_SEAT_RETRY`` = ``off``, ``sample`` or ``feedback``; off, the default, nothing here runs and the ask is unchanged).

After the gate refuses the seat's first plan, for any reason but an ambiguity the asker must settle (the ``clarify``
route of ``sleep.ROUTES``), the seat proposes again:
- **sample:** ``K`` plans in one batched decode (``emit_samples``) at temperature 0.7 and top-k 40, seeded by the
  question;
- **feedback:** one fixed host-written line after the question (``FEEDBACK``: the refusal and the plan's relations),
  then one greedy plan.

Each distinct plan, in the order proposed, is disposed of exactly as the first one was. A plan already disposed of (the
first, or an earlier try) is not run again. The first certified try is spoken, and its index is in the record. A try
only proposes: the gate, the levers, the walk and the VM are the same for every try. K, the sampling settings and the
feedback lines are fixed here, before any read (the order's held-out discipline).

``first_certified`` is the search over any disposer (the ask loop's walk, or a bench's ``learn_and_answer``);
``in_loop`` is the ask loop's hook.

Wired: WIRED (``reasoning/ask.py``'s ``_ask`` calls ``in_loop`` when ``mode() != "off"``; order 0084's benches call
``proposals`` and ``first_certified``).
"""
from __future__ import annotations

import os
import time
import zlib

__wiring__ = "WIRED"

MODES = ("off", "sample", "feedback")
K, TEMPERATURE, TOP_K = 4, 0.7, 40               # the step vote's settings (order 0078), fixed before any read

FEEDBACK = {                                     # the refusal, said to the seat; fixed before any read
    "plan_does_not_cover_question": "the plan does not cover the question",
    "retrieval_exhausted": "no fact was found along the plan",
    "unknown_relation": "no held relation answers to the plan's wording",
    "seed_is_relation": "the plan's seed is a word of its relation, not a name",
    "name_left_over": "a name in the question is not in the plan",
    "answer_type_mismatch": "the plan ends on the wrong kind of answer",
}
OTHER = "the plan was not certified"


def mode() -> str:
    m = (os.environ.get("CB_SEAT_RETRY") or "off").strip().lower()
    return m if m in MODES else "off"


def retryable(reason: str | None) -> bool:
    """A refusal the seat may try again on: any but none and an ambiguity the asker must settle."""
    if not reason:
        return False
    from .sleep import ROUTES
    return ROUTES.get(reason, ("",))[0] != "clarify"


def feedback_line(reason: str | None, rels) -> str:
    return f"Refused: {FEEDBACK.get(reason or '', OTHER)} (relations: {', '.join(rels or [])})."


def question_seed(question: str) -> int:
    """The sampling seed: the question's own, so a question draws the same plans on every run."""
    return zlib.crc32(" ".join(question.split()).lower().encode("utf-8")) & 0x7FFFFFFF


def proposals(seat, asked: str, question: str, rels, reason: str | None, how: str, max_new: int) -> list[str]:
    """The raw programs the seat proposes after a refusal, in order. ``seat``: an emitter with ``emit`` (feedback) or
    ``emit_samples`` (sample; a slot seat drops the plans its check refuses). A seat that cannot sample proposes none."""
    if how == "sample":
        sample = getattr(seat, "emit_samples", None)
        if sample is None:
            return []
        return list(sample(asked, K, max_new_tokens=max_new, temperature=TEMPERATURE, top_k=TOP_K,
                           seed=question_seed(question)))
    if how == "feedback":
        return [seat.emit(f"{asked}\n{feedback_line(reason, rels)}", max_new_tokens=max_new)]
    return []


def plan_of(program: str):
    """A raw program -> (relations, seed) as the loop reads them, or None."""
    from ..emit.base import strip_fences
    from .emitted import emitted_plan
    from .planner import normalize
    ep = emitted_plan(strip_fences(program or ""), normalize)
    return (list(ep[0]), ep[1]) if ep and ep[0] and ep[1] else None


def key(rels, seed) -> tuple:
    from .planner import normalize
    return tuple(normalize(r) for r in rels), normalize(seed)


def first_certified(raws, first: tuple, dispose, log: list) -> tuple | None:
    """Each distinct plan in ``raws``, in order, through ``dispose(rels, seed) -> (certified, reason, got)``; the first
    certified -> (try index, rels, seed, got), else None. ``first``: the plan already disposed of (rels, seed). ``log``
    gets one entry per try: its index, plan and seed, and its reason, or ``repeat`` / ``no_plan``."""
    seen = {key(*first)}
    for i, raw in enumerate(raws, 1):
        ep = plan_of(raw)
        if ep is None:
            log.append({"try": i, "plan": None, "reason": "no_plan"})
            continue
        if key(*ep) in seen:
            log.append({"try": i, "plan": ep[0], "seed": ep[1], "reason": "repeat"})
            continue
        seen.add(key(*ep))
        ok, why, got = dispose(*ep)
        log.append({"try": i, "plan": ep[0], "seed": ep[1], "reason": None if ok else why})
        if ok:
            return i, ep[0], ep[1], got
    return None


def in_loop(loop, question: str, item, choose, rec: dict, rels, seed, plan, learn, lr):
    """The ask loop's hook, after the seat's first plan was walked and refused: (rels, seed, plan, learn, lr) of the
    first certified try, else the first's unchanged. ``rec["retry"]``: the mode, the first refusal, each try, and the
    try that answered (None when none did)."""
    how, reason = mode(), lr.result.reason
    if how == "off" or lr.result.verified or not retryable(reason):
        return rels, seed, plan, learn, lr
    from .ask_words import strip_as_of
    from .practice import seat as seat_for
    asked = strip_as_of(question)[0]                 # what the first plan was emitted from: the year is a constraint
    t0 = time.perf_counter()
    log: list = []
    rec["retry"] = {"mode": how, "first": reason, "tries": log, "answered_by": None}
    seat = seat_for(loop.emitter, "programs") if how == "sample" else loop.emitter
    src = loop.source
    names = getattr(src, "asked_names", None)
    before = {k: rec.get(k) for k in ("plan", "seed")}

    def dispose(r, s):
        p, _source, lrn, one_item = loop._walk_setup(question, question, r, s, item, choose, rec)
        with one_item:
            got = lrn()
        if not got.result.verified:
            rec.pop("world", None)
        return bool(got.result.verified), got.result.reason, (p, lrn, got)

    try:
        raws = proposals(seat, asked, question, rels, reason, how, loop.max_new)
    except Exception as e:                       # noqa: BLE001 -- the proposer failed: the first refusal stands
        raws = []
        rec["retry"]["error"] = str(e)[:120]
    won = first_certified(raws, (rels, seed), dispose, log)
    rec["retry"]["s"] = round(time.perf_counter() - t0, 3)
    if won is None:
        rec.update(before)                       # the first plan's, as the record had it
        if names is not None:
            src.asked_names = names
        return rels, seed, plan, learn, lr
    i, r, s, (p, lrn, got) = won
    rec["retry"]["answered_by"] = i
    return r, s, p, lrn, got
