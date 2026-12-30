"""serve_post -- every POST route of the stand-in server (split out of serve_api.py, order 0030): the board's
plugin actions, /ask/feedback, /turn, /ask, /pac/say, /watch (order 0096, CB_EYE=1); with CB_API_ROLES=1, /turn's roles and sessions and /rules/
(`cubby_serve/rule_api.py`, order 0067). `handle_post(h, brain)` runs on the request handler `h`. Every route that
answers a user goes through `cubby_serve.doors` (order 0140): behind the harness when one is mounted, as before when not.

Wired: WIRED (cubby_serve.api's handler).
"""
from __future__ import annotations

import json

from cubby_serve.events import _json_safe

__wiring__ = "WIRED"


def handle_post(h, brain) -> None:
    """With sessions (``CB_API_ROLES=1``), every POST runs under the one turn lock (order 0172, reopened): a shared
    object's per-call record (a source's ``last``, a seat's) is written and read inside one request, and never reaches
    another session's record, whatever the door. Without sessions, as before: nothing is locked."""
    from cubby_serve import rule_api
    from cubby_serve.naps_mount import touch      # order 0132: a request stops a nap (none: nothing); before the lock,
    touch(brain)                                  # so a nap step in flight ends at its next token while this one waits
    if not rule_api.on():
        return _handle(h, brain)
    with rule_api.store_of(brain).turn_lock:
        return _handle(h, brain)


def _handle(h, brain) -> None:
    if h.path.startswith("/lab") and _lab(h, brain):                  # order 0133 (CB_LAB=1): the Lab, owner only
        return
    if h.path.split("?", 1)[0] == "/board/chat/clear" and getattr(brain, "board", False):
        store = getattr(brain, "board_chat", None)
        retired = store.clear(getattr(brain, "chat", None)) if store is not None else None
        from cubby_serve import talk_turn               # order 0118 (CB_TALK_MODE): a new conversation, the default mode
        talk_turn.reset(getattr(brain, "chat", None))
        h._send(200, {"cleared": True, "archived": retired})
        return
    if h.path.startswith("/board/plugins/") and getattr(brain, "board", False):   # order 0028: approve / pin
        from cubby_serve.plugins import board_post
        n = int(h.headers.get("Content-Length", 0) or 0)
        try:
            body = json.loads(h.rfile.read(n) or b"{}") if n else {}
        except ValueError:
            body = {}
        h._send(*board_post(brain, h.path.split("?", 1)[0], h._who(), body))
        return
    if h.path == "/ask/feedback":             # the asker on one of the loop's records (AskLoop.feedback)
        loop = getattr(brain, "ask_loop", None)
        if loop is None:
            h._send(503, {"error": "no ask loop mounted: start serve_api with --ask"})
            return
        try:
            n = int(h.headers.get("Content-Length", 0))
            req = json.loads(h.rfile.read(n) or b"{}")
            from cubby_serve import rule_api              # order 0172 (CB_API_ROLES=1): the caller's session's records only
            if rule_api.on():
                h._send(*rule_api.feedback(h, brain, loop, req))
                return
            h._send(200, loop.feedback(str(req.get("id") or ""), verdict=req.get("verdict") or None,
                                          relation=req.get("relation") or None,
                                          asker=(str(req.get("asker")) if req.get("asker") else None)))
        except ValueError as e:
            h._send(400, {"error": str(e)[:300]})
        except Exception as e:
            h._send(500, {"error": str(e)[:300]})
        return
    if h.path == "/watch":                    # order 0096 (CB_EYE=1): a video file from the owner, watched beside the chat
        from cubby_serve import watch
        n = int(h.headers.get("Content-Length", 0) or 0)
        try:
            body = json.loads(h.rfile.read(n) or b"{}") if n else {}
        except ValueError:
            body = {}
        h._send(*watch.post(h, brain, body if isinstance(body, dict) else {}))
        return
    from cubby_serve import rule_api
    roles = rule_api.on() and (h.path == "/turn" or h.path.startswith("/rules/"))   # order 0067 (CB_API_ROLES=1)
    if h.path not in ("/turn", "/ask", "/pac/say") and not roles:
        h._send(404, {"error": "unknown path"})
        return
    from cubbyllm.speech.audience import for_user
    from cubby_serve import doors, talk_turn             # order 0118 (CB_TALK_MODE): unset, each turn as before
    try:
        n = int(h.headers.get("Content-Length", 0))
        req = json.loads(h.rfile.read(n) or b"{}")
        if roles:                                 # roles, sessions and system prompts; the turn itself unchanged
            run_turn = ((lambda t: _board_turn(h, brain, t, req)) if (req.get("use_ask") and hasattr(brain, "route"))
                        else (lambda t: talk_turn.run(brain, t, lambda u: _turn(h, brain, u, req))))
            code, out = (rule_api.turn(h, brain, req, run_turn) if h.path == "/turn"
                         else rule_api.rules_post(h, brain, h.path.split("?", 1)[0], req))
            h._send(code, _json_safe(out if code != 200 or h._who() == "audit" or "reply" not in out else for_user(out)))
            return
        text = str(req.get("text", "")).strip()
        if not text:
            h._send(400, {"error": "empty text"})
            return
        if h.path == "/pac/say":              # somebody at the side of the maze (standin/pacman.py
            live = getattr(brain, "pac_live", None)   # LivePac.say): straight to the coach, no routing
            if live is None:
                h._send(404, {"error": "no pac maze mounted (start with --pacman)"})
                return
            h._send(200, _json_safe(doors.through(brain, "pac", text, lambda fr: live.say(text), route=doors.TALK_ROUTE)))
            return
        if h.path == "/ask":                  # the verified-program loop on one natural question (standin/ask.py);
            loop = getattr(brain, "ask_loop", None)   # every step streams to /loop/stream -> the panel
            if loop is None:
                h._send(503, {"error": "no ask loop mounted: start serve_api with --ask"})
                return
            rec = doors.through(brain, "ask", text, lambda fr: _ask_rec(brain, loop, text, req, fr), route=doors.ASK_ROUTE)
            h._send(200, _json_safe(rec if h._who() == "audit" else for_user(rec)))   # sources stay internal
            return
        from cubby_serve import watch                  # order 0096 (CB_EYE=1): "watch <file>" starts a watch
        said = watch.chat_turn(h, brain, text) if h.path == "/turn" else None
        if said is not None:
            h._send(200, _json_safe(doors.through(brain, "watch", text, lambda fr: said, route=doors.TALK_ROUTE)))
            return
        if req.get("use_ask") and hasattr(brain, "route"):   # unified board chat: casual -> CubbyChat, facts -> AskLoop
            rec = _board_turn(h, brain, text, req)
            h._send(200, _json_safe(rec if h._who() == "audit" else for_user(rec)))
            return
        rec = talk_turn.run(brain, text, lambda t: _turn(h, brain, t, req))
        h._send(200, _json_safe(rec if h._who() == "audit" else for_user(rec)))
    except Exception as e:
        h._send(500, {"error": str(e)[:300]})


def _lab(h, brain) -> bool:
    from cubby_serve import lab
    if not (lab.on() and lab.mine(h.path.split("?", 1)[0])):            # off: /lab is answered as before
        return False
    n = int(h.headers.get("Content-Length", 0) or 0)
    try:
        req = json.loads(h.rfile.read(n) or b"{}") if n else {}
    except ValueError:
        req = {}
    return lab.handle_post(h, brain, h._who(), req if isinstance(req, dict) else {})


def _ask_rec(brain, loop, text: str, req: dict, frame=None) -> dict:
    """POST /ask's work: the verified-program loop on one natural question (inside the harness's frame when one is
    mounted, order 0140)."""
    from cubby_serve import doors
    doors.mark_loop(frame)
    if getattr(brain, "plugins", None) is not None:      # order 0028: wake what the question needs
        from cubby_serve.plugins import on_question
        on_question(brain, text)
    from cubbyllm.snn import inlet                 # order 0097 (CB_SNN_INPUT): the input fires the neurons first
    fired = inlet.sense(brain, text).record if inlet.on() else None
    from cubbyllm.reasoning import ask_budget     # order 0092 (CB_ASK_BUDGET): "yes": true lets the web run
    with ask_budget.yes(bool(req.get("yes"))):
        rec = loop.ask(text, item=(str(req.get("item")) if req.get("item") else None),
                       asker=(str(req.get("asker")) if req.get("asker") else None), choose=req.get("choose") or None)
    if fired is not None:
        rec = {**rec, "afferent": fired}
    if getattr(brain, "plugins", None) is not None:
        from cubby_serve.plugins import on_question
        on_question(brain, text, rec)
    return rec


def _board_turn(h, brain, text: str, req: dict) -> dict:
    """Unified Control Board chat turn: sense + thalamus route; factual questions go to AskLoop (full journey/audit)
    when mounted, and casual chat / help / memory / plugins go through CubbyBrain.turn(). In the conversation's talk
    mode (order 0118, ``CB_TALK_MODE``); the turn kept in the board's chat. Behind the harness when one is mounted
    (order 0140): it senses and routes, the board's branches run in its frame, the stress axes read the judged record."""
    from cubby_serve import talk_turn
    rec = talk_turn.run(brain, text, lambda t: _board_door(h, brain, t, req))
    store = getattr(brain, "board_chat", None)
    if store is not None:
        try:
            store.append(text, rec)
        except Exception as e:
            print(f"  board_chat: not saved: {type(e).__name__}: {e}", flush=True)
    return rec


def _board_door(h, brain, text: str, req: dict, door: str = "board") -> dict:
    """The board's path as a door (order 0140): ``_board_rec`` behind the harness when one is mounted (the Lab's turn
    too, ``door="lab"``); the stress axes read the record once the harness judged it."""
    from cubby_serve import doors
    rec = doors.through(brain, door, text, lambda fr: _board_rec(h, brain, text, req) if fr is None    # none: as before
                        else _board_rec(h, brain, text, req, frame=fr), feedback=req.get("feedback"))
    if getattr(brain, "harness", None) is not None:
        from cubbyllm.affect import stress_axis           # order 0130 (CB_HPA=1): a caught program or a timeout raises
        stress_axis.after_turn(getattr(getattr(brain, "chat", None), "chem", None), rec)   # the axes
    return rec


def _board_rec(h, brain, text: str, req: dict, frame=None) -> dict:
    if frame is not None:                                 # order 0140: the harness sensed and routed (once)
        route = frame.route
    else:
        if hasattr(brain, "sense"):
            brain.sense(text)
        route = brain.route(text)
    loop = getattr(brain, "ask_loop", None)
    from cubby_serve import doors, link_turn
    if loop is not None and link_turn.wants(text):        # order 0093 (CB_WEB_REPORT=1): a link the user gives
        doors.mark_loop(frame)
        rec = dict(link_turn.turn(loop, text), route=route)
    elif route.get("cortex") == "reasoning" and loop is not None:
        doors.mark_loop(frame)
        if getattr(brain, "plugins", None) is not None:
            from cubby_serve.plugins import on_question
            on_question(brain, text)
        from cubbyllm.reasoning import ask_budget, premise
        from cubbyllm.reasoning.ask_namesakes import seed_for
        # order 0135 (CB_PREMISE_CHECK=1): a premise the loop's world does not confirm is refused before the loop asks
        item = str(req.get("item")) if req.get("item") else None
        pin = (lambda s: seed_for(loop, s, item)) if item else None   # 0137: a namesake the asker chose stays chosen
        held = premise.turn(brain, text, route, world=loop.world, pin=pin) if premise.on() else None
        from cubbyllm.reasoning import claim_turn       # order 0017 (CB_CLAIM_CHECK=1): a claim, the loop's verdict on it
        held = held or (claim_turn.turn(brain, text, route, None, None, world=loop.world,
                                        ask=loop.ask, pin=pin) if claim_turn.on() else None)
        asked = route.get("ask") or text
        agreed = held if held is not None and held.get("handoff") else None     # 0137 (CB_PREMISE_HANDOFF=1): the
        if agreed is not None:                                                   # premise agrees; the loop asks only
            held, asked = None, agreed["question"]                               # its question
        with ask_budget.yes(bool(route.get("ask"))):     # a yes to 0079's offer asks the offer's question (it asked
            rec = held or loop.ask(asked, item=item,
                                   asker=(str(req.get("asker")) if req.get("asker") else None),   # "yes" itself before,
                                   choose=req.get("choose") or None)             # 2026-12-03); the web may then run (0092)
        if getattr(brain, "plugins", None) is not None:
            from cubby_serve.plugins import on_question
            on_question(brain, text, rec)
        rec = dict(rec)
        if agreed is not None:
            rec["premise"] = agreed["premise"]
        rec.setdefault("kind", "ask")
        rec["route"] = route
        rec["emotion"] = getattr(getattr(brain, "chat", None), "emotion", None)
        if frame is None:                                 # behind the harness: read once the harness judged it
            from cubbyllm.affect import stress_axis       # order 0130 (CB_HPA=1): a caught program or a timeout raises
            stress_axis.after_turn(getattr(getattr(brain, "chat", None), "chem", None), rec)   # the axes
    else:
        rec = _turn(h, brain, text, req, route=route, sensed=hasattr(brain, "sense"), frame=frame)
    return rec


def _turn(h, brain, text: str, req: dict, route: dict | None = None, sensed: bool = False, frame=None) -> dict:
    """One chat turn, as the server runs it: the plugins woken, the harness if mounted, the raw output dropped.
    `frame`: already inside a door's frame (order 0140): the harness's routed brain turns, in that frame."""
    harness = getattr(brain, "harness", None)       # --harness: the turn is a frame, a budget and a ledger row
    woke = []
    if getattr(brain, "plugins", None) is not None:  # order 0028: a turn's plugins (the talk role) first
        from cubby_serve.plugins import on_question
        woke = on_question(brain, text)
    if frame is not None:
        rec = harness.brain.turn(text, req.get("feedback"), frame=frame)
    elif harness is not None:
        rec = harness.turn(text, feedback=req.get("feedback"), door="turn")   # order 0140: the row names its door
        from cubbyllm.affect import stress_axis       # order 0130 (CB_HPA=1): the harness's wall time ran out: a timeout
        stress_axis.after_turn(getattr(getattr(brain, "chat", None), "chem", None), rec)
    elif route is not None or sensed:
        rec = brain.turn(text, feedback=req.get("feedback"), route=route, sensed=sensed)
    else:
        rec = brain.turn(text, feedback=req.get("feedback"))
    rec.pop("raw", None)
    if woke:
        rec["plugins"] = [f"plugin:{n}" for n in woke]
    return rec
