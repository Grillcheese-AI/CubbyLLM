"""cubbyllm/reasoning/nap_warmup.py -- order 0132 step 1b: one short sampled decode at boot, before a nap can start
(``CB_NAP_WARMUP=1``, read only when naps are on, ``CB_NAPS=1``; off, nothing here runs and the boot is byte-identical).

Why: on step 1's line (2026-12-15), a chunk's first nap stopped in 4.35 to 4.80 s while the others stopped in 0.025 to
0.22 s. Each was the process's first sampled batch decode, so it was paying one-time costs while a turn waited.
The warm-up pays those costs at boot instead. It runs the path a nap's try takes (the programs seat's
``emit_samples``) with practice's ``K`` rows and a few tokens.

It leaves nothing behind:
- grilly2's sampler stream is set back to where it was (``ops.grilly_seats.rng_kept``);
- the trunk's step counts are set back;
- nothing is written: no record, no memory, only the boot's own log line.

Wired: WIRED (``cubby_serve.naps_mount.mount`` calls ``run`` before the napper starts, when ``on()``).
"""
from __future__ import annotations

import collections
import os
import time

__wiring__ = "WIRED"

PROMPT = "What is the capital of France?"     # any question: only the decode's shape matters, and nothing is kept
TOKENS = 4                                    # a few steps of the k-row sampled decode, past its first token


def on() -> bool:
    return os.environ.get("CB_NAP_WARMUP") == "1"


def run(emitter, k: int | None = None, tokens: int = TOKENS) -> dict | None:
    """The warm-up on ``emitter``'s programs seat: ``k`` rows (practice's ``K``) of ``tokens`` sampled tokens, the
    sampler stream and the step counts as they were. Returns its rows, tokens and seconds; None when the seat
    does not sample."""
    from .practice import K, seat
    s = seat(emitter, "programs")
    sample = getattr(s, "emit_samples", None)
    if sample is None:
        return None
    k = K if k is None else int(k)
    trunk = getattr(s, "trunk", None)
    steps = getattr(trunk, "steps", None)
    kept = collections.Counter(steps) if steps is not None else None
    from ..ops import grilly_seats as ops
    t0 = time.perf_counter()
    with ops.rng_kept():
        sample(PROMPT, k, max_new_tokens=tokens)
    if kept is not None:
        steps.clear()
        steps.update(kept)
    return {"rows": k, "tokens": tokens, "s": round(time.perf_counter() - t0, 3)}
