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


def warm_boot(brain, log=print, marks=None) -> dict | None:
    """Each seat's emit once ({seat: seconds}); None when off. ``marks`` ([(step, perf_counter)], the boot's): with
    ``CB_STAGE_TIMES=1`` the boot's time by step goes to the log, the warm-up last, and onto ``brain.boot_steps``
    (step 9)."""
    rest = time.perf_counter()                           # the boot's last step ends where the warm-up starts
    if not on():
        brain.boot_steps = steps(marks, rest, None, log)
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
    brain.boot_steps = steps(marks, rest, took, log)
    return took


def steps(marks, rest: float, took, log) -> dict | None:
    """The boot's time by step on its log (``CB_STAGE_TIMES=1``): the build (the model's files, the worlds, the slot
    index; the wiki world's own seconds are on its line above), the ask loop, the rest, the warm-up."""
    if not marks or os.environ.get("CB_STAGE_TIMES") != "1":
        return None
    now = time.perf_counter()
    marks = list(marks) + [("the rest", rest)]
    parts = {name: round(b - a, 2) for (_n, a), (name, b) in zip(marks, marks[1:])}
    if took:
        parts["the warm-up"] = round(sum(took.values()), 2)
    parts["in all"] = round(now - marks[0][1], 2)
    log("boot steps: " + ", ".join(f"{k} {v:.1f} s" for k, v in parts.items() if k != "in all")
        + f"; {parts['in all']:.1f} s in all")
    return parts
