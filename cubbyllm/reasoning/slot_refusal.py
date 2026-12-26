"""cubbyllm/reasoning/slot_refusal.py -- a program the slot check refused is a refusal of its own, named for what
happened, never for a slot (order 0165, item 2; Cowork 2026-12-26 16:06: no flag).

`SlotEmitter` refuses a program that names a slot the host's table lacks (``unknown slot $N1``) or writes out a name
the host had as a slot (``copied instead of a slot: 'X'``). Before this order the ask loop kept that message as its
reason (``emit_error: unknown slot $N1``), so a record named an internal slot. ``reason(e)`` gives the record's word:

- ``plan_wants_a_number_not_in_the_question``: the program asks for a number (``$N``) the question does not hold
  (probe (b): the seat's sum ``assign s0 = $E1; sub s0, $N1;`` on a date or place question);
- ``plan_wants_a_name_not_in_the_question``: a name (``$E``) the table does not hold;
- ``plan_wants_a_value_not_in_the_question``: another slot (a referent, a constant, a value computed so far);
- ``plan_wrote_out_words_it_had_as_slots``: a name or a number written out instead of its slot;
- ``plan_failed_the_slot_check``: any other refusal of the check.

Any other error of the seat keeps its reason as before (``emit_error: <the error>``). Every word routes as
``emit_error`` did: the emitter's curriculum (`sleep.ROUTES`), ``cubby:NoPlan`` (`records.refusals.CODE`).

Wired: WIRED (`reasoning/ask.py`, `reasoning/ask_self.py`, `brain_reasoning.py`; the words: `sleep`, `records.refusals`).
"""
from __future__ import annotations

import re

__wiring__ = "WIRED"

NUMBER = "plan_wants_a_number_not_in_the_question"
NAME = "plan_wants_a_name_not_in_the_question"
VALUE = "plan_wants_a_value_not_in_the_question"
COPIED = "plan_wrote_out_words_it_had_as_slots"
FAILED = "plan_failed_the_slot_check"
WORDS = (NUMBER, NAME, VALUE, COPIED, FAILED)
_SLOT = re.compile(r"\$([ENRKS])\d+")


def word(message: str) -> str:
    """The refusal's word from the check's message (`SlotTable.check`'s ``reason``)."""
    text = str(message or "")
    if text.startswith("unknown slot"):
        kinds = set(_SLOT.findall(text))
        return NUMBER if "N" in kinds else NAME if "E" in kinds else VALUE
    return COPIED if text.startswith("copied instead of a slot") else FAILED


def reason(e: BaseException) -> str:
    """The record's reason for an error the seat raised: a slot refusal's word, else ``emit_error: <the error>``."""
    from .slots import SlotRefused
    return word(str(e)) if isinstance(e, SlotRefused) else f"emit_error: {str(e)[:120]}"
