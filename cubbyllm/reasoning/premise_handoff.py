"""cubbyllm/reasoning/premise_handoff.py -- a premise the store confirms hands the turn only its question (order 0137).

``CB_PREMISE_HANDOFF=1``, read only with ``CB_PREMISE_CHECK=1`` (order 0135); off by default, and off every turn is
what it is today. When 0135's check finds the premise agrees, the turn reads only the question its reader parsed (what
follows the premise), with S as the check resolved it: the store's own wording of S stands for the words the asker
used. On the board's path a namesake the asker chose stays chosen: the check runs pinned to it, and the question is
asked with it. The turn's record keeps ``premise``: ``{"verdict": "agreed", "text": <the premise as said>, "x",
"subj", "rel"}``.

A question that does not read on its own ("what did she write?") gets what it would get asked bare: nothing here
answers; the hand-off only takes the premise away.

Wired: WIRED (``premise.turn``; ``CubbyBrain._turn``, the harness's path; ``cubby_serve/post._board_rec``, the ask
loop's).
"""
from __future__ import annotations

import os
import re

__wiring__ = "WIRED"

FLAG = "CB_PREMISE_HANDOFF"


def on() -> bool:
    from . import premise
    return premise.on() and os.environ.get(FLAG, "") == "1"


def question(res: dict) -> str:
    """The question after the premise, S as the check resolved it in place of the words the asker used."""
    q, said, subj = res["question"], res.get("subj_said") or "", res.get("subj") or ""
    if said and subj and said != subj:
        q = re.sub(r"(?<!\w)" + re.escape(said) + r"(?!\w)", lambda _m: subj, q, flags=re.I)
    return q


def agreed(res: dict, text: str) -> dict:
    """The hand-off for an agreeing premise: ``{"handoff": True, "question", "premise"}``."""
    cut = text.rfind(res["question"])
    said = text[:cut].strip().rstrip(",").strip() if cut > 0 else text.strip()
    return {"handoff": True, "question": question(res),
            "premise": {"verdict": "agreed", "text": said, "x": res["x"], "subj": res["subj"], "rel": res["rel"]}}


__all__ = ["FLAG", "agreed", "on", "question"]
