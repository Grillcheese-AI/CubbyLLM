"""cubby_serve/doors.py -- one door (order 0140, step 1): every route that answers a user goes through the harness
when one is mounted (``--harness``), whatever the door: each turn gets its frame, its budget and its ledger row.

0130's 5-turn check (``ba95e01``) found the board's chat (``post._board_turn`` -> ``loop.ask``) outside the harness:
a question asked there had no frame, no budget and no row, so a ledger that missed a door proved nothing.

    through(brain, door, text, body)   no harness mounted: ``body(None)``, exactly as before (the served preset mounts
                                       none). Mounted: ``harness.turn(text, body=body, door=door)``: the harness routes
                                       (or takes the door's ``route``), frames, runs ``body(frame)`` inside the frame in
                                       place of the brain's own turn, judges, and writes the row with the door's name.
    loop_judge(rec)                    a door that runs the ask loop is judged by the loop's own record (an answer it
                                       gave, a ``clarify`` that asks back), set on the frame by the body
                                       (``mark_loop``: ``frame.door_judge``).

DOORS names every route that answers; ``tests/serve/test_doors_0140.py`` fails on a call that answers a user from
anywhere else, so a new door can't be added unwrapped.

Wired: WIRED (``cubby_serve/post.py``).
"""
from __future__ import annotations

__wiring__ = "WIRED"

DOORS = {
    "turn": "POST /turn: the chat's turn (post._turn; the harness's own turn)",
    "board": "POST /turn with use_ask: the board's chat (post._board_turn), its ask, link and talk branches",
    "ask": "POST /ask: the panel's ask box",
    "pac": "POST /pac/say: the maze's coach (--pacman)",
    "watch": "POST /turn 'watch <file>': the eye's line (CB_EYE=1)",
    "lab": "POST /lab/api/turn: the Lab's turn (CB_LAB=1, owner only), the board's path under the Lab's settings",
}

ASK_ROUTE = {"cortex": "reasoning", "door": "ask"}        # /ask is the loop by name: a task frame, nothing sensed
TALK_ROUTE = {"cortex": "talk"}                           # a fixed line (the eye, the coach): a chat frame


def through(brain, door: str, text: str, body, feedback: str | None = None, route: dict | None = None) -> dict:
    """``body(frame) -> rec``, behind the harness when one is mounted; ``body(None)`` when none is."""
    if door not in DOORS:
        raise KeyError(f"unknown door {door!r}: name it in cubby_serve.doors.DOORS")
    harness = getattr(brain, "harness", None)
    if harness is None:
        return body(None)
    return harness.turn(text, feedback=feedback, body=body, door=door, route=route)


def loop_judge(rec: dict) -> str:
    """The frame's status for an ask-loop record: it asks back (``clarify``), it answered (an ``answer`` the loop
    gave: a certified fact, a profile from the store, a line about itself), or it refused (no answer: a refusal's
    line may still be said). The host's reading of the loop's record, never the model's."""
    if rec.get("clarify"):
        return "asked"
    return "answered" if rec.get("answer") and not rec.get("dont_know") else "refused"


def mark_loop(frame) -> None:
    """The body ran the ask loop: judge its record by the loop's verdict."""
    if frame is not None:
        frame.door_judge = loop_judge
