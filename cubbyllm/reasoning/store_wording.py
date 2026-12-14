"""cubbyllm/reasoning/store_wording.py -- order 0138: a grounded answer is spoken in the store's own wording
(``CB_STORE_WORDING=1``, off by default; read at each turn).

The brain's reasoning cortex speaks the VM's own string once its ground gate matched that string with an offered
fact's object through ``planner.normalize``. Normalize drops punctuation, so a literal the emitter cut short
("Claudia (first name") still grounds and is spoken cut (order 0137's read, Found 2). On, when the VM's string and
the grounding facts' object differ only in punctuation, case or spacing, the turn speaks the fact's object. Any other
difference (a leading article normalize also drops, an accent) leaves the answer as the VM gave it, as do a VM
string that is already one grounding fact's own wording and grounding facts that word it in more than one way. The
ask loop's paths already speak the fact's object and do not come here.

Wired: WIRED (``cubbyllm/brain_reasoning.py``: ``ReasoningCortex.task_answer``).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

FLAG = "CB_STORE_WORDING"
_NOT_WORD = re.compile(r"\W+")


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


def bare(s: str) -> str:
    """The string without punctuation, case or spacing: what may differ between the VM's string and the fact's."""
    return _NOT_WORD.sub("", str(s).casefold())


def wording(vm_answer: str | None, objs) -> str | None:
    """The store's wording to speak instead of ``vm_answer``, or None (the VM's string stays). ``objs``: the objects
    of the facts that grounded it (equal to it under ``normalize``)."""
    if vm_answer is None:
        return None
    objs = [str(o) for o in objs]
    if vm_answer in objs:
        return None
    same = sorted({o for o in objs if bare(o) == bare(vm_answer)})
    return same[0] if len(same) == 1 else None


__all__ = ["FLAG", "bare", "on", "wording"]
