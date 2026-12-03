"""warm -- the seats warmed at boot (order 0092, step 3; ``CB_WARM_BOOT=1``, off by default).

Step 1's read: the talk seat's first use cost 10.7 s outside its decode (the third ask, a "who is" paraphrase), the
later ones under 2 s. On, once the brain is built, each seat runs its whole emit once on a fixed short prompt (the
programs seat a question, the talk seat a one-fact paraphrase), straight on the seat: the emitter's per-role call
counts and the ask loop see nothing. The boot log says how long each took. Off: nothing runs.

Wired: WIRED (``cubby_serve.cli.boot``, last before the brain is served).
"""
from __future__ import annotations

import os
import time

__wiring__ = "WIRED"

QUESTION = "What is the capital of France?"
TALK_PROMPT = "Facts: Paris -- country: France"
TALK_CONTEXT = {"role": "talk", "facts": [("Paris", "country", "France")], "question": "What is Paris?"}


def on() -> bool:
    return os.environ.get("CB_WARM_BOOT") == "1"


def warm_boot(brain, log=print) -> dict | None:
    """Each seat's emit once ({seat: seconds}); None when off or the brain has no seats to warm."""
    if not on():
        return None
    seats = getattr(brain.emitter, "adapters", None) or {"programs": brain.emitter}
    took = {}
    for role, seat in seats.items():
        t = time.perf_counter()
        try:
            if role == "talk":
                seat.emit(TALK_PROMPT, max_new_tokens=24, context=dict(TALK_CONTEXT), temperature=0.0)
            else:
                seat.emit(QUESTION, max_new_tokens=96)
        except Exception as e:                          # noqa: BLE001 -- a seat that cannot warm still serves, cold
            log(f"warm boot: the {role} seat did not warm ({str(e)[:80]})")
            continue
        took[role] = round(time.perf_counter() - t, 2)
    log("warm boot: " + ", ".join(f"{r} {s} s" for r, s in took.items()) + " (the first question pays none of it)")
    return took
