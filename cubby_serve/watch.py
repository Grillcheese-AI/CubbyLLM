"""cubby_serve/watch.py -- how a video reaches Cubby's eye (order 0096, behind ``CB_EYE=1``): a file on the machine,
from the owner (the audit audience), inside the folders the local config allows (``CUBBY_EYE_ALLOW``).

    POST /watch {"path": ...}     starts a watch beside the chat -> 202 {"id", "status": "watching"}
    GET  /watch/<id>              the watch: "watching", then "done" (with its `Watch:` lines) or "failed"
    "watch <file>" / "regarde <file>" in the chat (POST /turn): the same, answered with a line at once

The chat keeps answering while a watch runs (a thread). When it ends, the record reaches the chat
(`chat.watch`, `chat.watch_lines`: the talk seat's `Watch:` lines and the eye's guard) and the mood
(`cubbyllm.eye.react`, capped as a turn is). Under ``CB_API_ROLES=1`` it waits for the turn lock first, so the
record reaches the owner's own chat and mood, never a session's turn that is running (order 0172).

Wired: WIRED (`cubby_serve.post`, `cubby_serve.get`).
"""
from __future__ import annotations

import re
import threading
import uuid

__wiring__ = "WIRED"

ASKED = re.compile(r"^\s*(?:watch|regarde)\s+[\"']?(.+?)[\"']?\s*$", re.I)
SAY = {"watching": "I'm watching it now. Ask me about it in a moment.",
       "not connected": "My eye is not connected.",
       "not allowed": "That file is not in the folders I may watch.",
       "not owner": "I only watch a file my owner gives me.",
       "failed": "I could not watch that file."}
_LOCK = threading.Lock()


def on() -> bool:
    from cubbyllm.bridges.eye_client import on as eye_on
    return eye_on()


def _jobs(brain) -> dict:
    if not hasattr(brain, "watches"):
        brain.watches = {}
    return brain.watches


def _finish(brain, job: dict, path: str, watch_fn) -> None:
    from cubbyllm.eye.lines import lines
    from cubbyllm.eye.react import react
    try:
        got = watch_fn(path)
    except Exception as e:                                       # a watch must not take the server down
        got = {"ok": False, "error": f"could not watch: {type(e).__name__}"}
    if not got.get("ok"):
        job.update(status="failed", error=got.get("error"))
        return
    rec, chat = got["record"], getattr(brain, "chat", None)
    moved = {}
    from contextlib import nullcontext
    from cubby_serve import rule_api
    with (rule_api.store_of(brain).turn_lock if rule_api.on() else nullcontext()), _LOCK:
        if chat is not None and getattr(chat, "chem", None) is not None and not got.get("cached"):
            moved = react(chat.chem, rec)["moved"]
            chat.state = chat._hormones() if hasattr(chat, "_hormones") else getattr(chat, "state", None)
        said = lines(rec, moved)
        if chat is not None:
            chat.watch, chat.watch_lines = rec, said
    job.update(status="done", lines=said, moved=moved, cached=bool(got.get("cached")), sha256=rec["sha256"])


def start(brain, path: str, watch_fn=None, wait: bool = False) -> dict:
    """A watch of `path` beside the chat -> its job ({"id", "status", ...}). `watch_fn` is `cubbyllm.eye.watch.watch`
    unless a test hands in its own; `wait` runs it here (tests)."""
    from cubbyllm.eye import watch as W
    if W.store() is None and watch_fn is None:
        return {"status": "failed", "error": "not connected"}
    if not W.allowed(path):
        return {"status": "failed", "error": "not allowed"}
    job = {"id": uuid.uuid4().hex[:12], "status": "watching"}
    _jobs(brain)[job["id"]] = job
    args = (brain, job, path, watch_fn or W.watch)
    if wait:
        _finish(*args)
    else:
        threading.Thread(target=_finish, args=args, daemon=True, name=f"watch-{job['id']}").start()
    return job


def chat_turn(h, brain, text: str) -> dict | None:
    """'watch <file>' in the chat -> the turn's record (the line said at once, the job), or None when the text is not
    one (the chat goes on as usual)."""
    m = ASKED.match(text or "")
    if not on() or not m:
        return None
    if h._who() != "audit":
        return {"reply": SAY["not owner"], "kind": "watch"}
    job = start(brain, m.group(1))
    err = job.get("error") or ""
    key = "watching" if job["status"] == "watching" else ("not connected" if "not connected" in err
                                                           else "not allowed" if err == "not allowed" else "failed")
    return {"reply": SAY[key], "kind": "watch", "watch": dict(job)}


def post(h, brain, body: dict) -> tuple[int, dict]:
    if not on():
        return 404, {"error": "the eye is off (CB_EYE)"}
    if h._who() != "audit":
        return 403, {"error": "owner only"}
    job = start(brain, str(body.get("path") or ""))
    if job["status"] == "failed":
        return (503 if job.get("error") == "not connected" else 400), job
    return 202, dict(job)


def get(h, brain, wid: str) -> tuple[int, dict]:
    if not on():
        return 404, {"error": "the eye is off (CB_EYE)"}
    if h._who() != "audit":
        return 403, {"error": "owner only"}
    job = _jobs(brain).get(wid)
    return (200, dict(job)) if job else (404, {"error": "no such watch"})
