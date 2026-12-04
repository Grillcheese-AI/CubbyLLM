"""cubbyllm/speech/talk_cap.py -- order 0092, addendum 2: the talk decode follows the sheet's length.

- ``CB_TALK_CAP=1`` (step 10, off by default): the chat turn's drafts are capped at ``CAP`` new tokens, ``CAP_MORE`` when
  the user's turn asks for an explanation (to explain, to tell more, how or why: the test 0079's length check uses,
  ``validation/sft/chat_held_0079._MORE``). A row that reaches its cap without ending is cut back to its last full
  sentence (``cut_back``); with none it is not a candidate. If no row is left, one more draw at the larger cap.
- ``CB_TALK_EARLY=1`` (step 11, read only with step 10): the batch stops once two rows have ended and pass the guards
  and the checks; the reply is chosen between those two as today. The seat ends the other rows with ``</s>``
  (``cubbyllm.ops.grilly_seats.early_stop_processor``) and drops them: they were cut, not ended.

Off: the cap is the chat's own (200) and nothing here is called.

Wired: WIRED (``cubbyllm/speech/chat.py``'s drafts; ``cubbyllm/emit/talk.py``'s ``emit_samples``).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

CAP = 64                  # Cowork's: a reply is usually under 30 words (0079's sheet)
CAP_MORE = 160            # an explanation: at most 90 words
NEED = 2                  # step 11: two rows that pass are a choice

MORE = re.compile(r"\b(?:tell me (?:more|everything|all)|more about|in (?:more )?detail|explain|walk me through|step by "
                  r"step|elaborate|go on|the whole|long version|dis[- ]m['’]en plus|explique|en détail|raconte)\b|"
                  r"\b(?:how|why|comment|pourquoi)\b[^.!?\n]*\?", re.I)
_END = re.compile(r"[.!?…]+[\"'’”»)\]]*(?=\s|$)")


def on() -> bool:
    return os.environ.get("CB_TALK_CAP") == "1"


def early() -> bool:
    """Step 11 is read with step 10: the early stop without the cap is not an arm."""
    return on() and os.environ.get("CB_TALK_EARLY") == "1"


def asks_more(user_text: str) -> bool:
    return bool(MORE.search(user_text or ""))


def cap_for(user_text: str) -> int:
    return CAP_MORE if asks_more(user_text) else CAP


def larger(cap: int, default: int) -> int:
    """The one more draw's cap: the explanation's, else the chat's own."""
    return CAP_MORE if cap < CAP_MORE else max(cap, default)


def cut_back(text: str) -> str | None:
    """The text up to its last full sentence (an end mark, its closing quote or bracket, then a space or the end), or
    None when it holds none."""
    ends = list(_END.finditer(text or ""))
    if not ends:
        return None
    out = text[:ends[-1].end()].strip()
    return out or None
