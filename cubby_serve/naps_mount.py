"""cubby_serve/naps_mount.py -- order 0132: the server's downtime (``CB_NAPS=1``; off, nothing is mounted).

``mount(brain, args)`` starts a `Napper` (`cubbyllm/reasoning/naps.py`) behind the served ask loop:
- **a nap's work** is practice (`cubbyllm/reasoning/practice.py`) over today's refused asks in the ask history
  (``--history``), each question once a day. Certified tries go to ``practice.jsonl`` beside the history, each
  item's tries to ``inner_dialogue.jsonl`` (the owner's audit view; never shown to another user). The asker's
  rewordings come from the talk seat when ``CB_PRACTICE_REWORD=1`` (off by default: a rewording is the seat's
  guess, and only the VM's marks count either way);
- **the night** (``CB_NIGHT_AT=HH:MM``) is the harness's night when it has one (the next generation beside the one
  serving, behind its gate), else ``sleep.py``'s cycle over the history and the practice log into the sleep folder
  (beside ``--learned``), as ``python -m cubbyllm.reasoning.sleep`` runs it by hand;
- **a turn**: every POST calls ``touch(brain)``, which stops a nap at its next step or token;
- **the warm-up** (step 1b, ``CB_NAP_WARMUP=1``; off, the boot is unchanged): one short sampled decode on the programs
  seat before the napper starts (``cubbyllm/reasoning/nap_warmup.py``), so the first nap does not pay the first
  decode's one-time costs while a turn waits.

Wired: WIRED (``cubby_serve.cli`` mounts it; ``cubby_serve.post.handle_post`` touches it).
"""
from __future__ import annotations

import json
import os
import pathlib
import time

from cubby_serve.learned_scope import shared_record

__wiring__ = "WIRED"


def touch(brain) -> None:
    n = getattr(brain, "napper", None)
    if n is not None:
        n.touch()


def today(history: pathlib.Path, day: str | None = None) -> list[dict]:
    """The history's records of ``day`` (default today, local time), read line by line; unreadable lines skipped."""
    day = day or time.strftime("%Y-%m-%d")
    out = []
    try:
        with history.open(encoding="utf-8") as f:
            for line in f:
                if f'"ts": "{day}' not in line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return []
    return out


def mount(brain, args, log=print):
    from cubbyllm.reasoning import naps
    if not naps.on():
        return None
    loop = getattr(brain, "ask_loop", None)
    if loop is None or not getattr(args, "history", None):
        log("naps: CB_NAPS=1 but no ask loop or no --history: nothing to practise, no naps")
        return None
    from cubbyllm.reasoning.practice import Practice, reword_with, seat
    history = pathlib.Path(args.history)
    plog = history.with_name("practice.jsonl")
    reword = reword_with(seat(brain.emitter, "talk")) if os.environ.get("CB_PRACTICE_REWORD") == "1" else None
    pr = Practice(loop, reword=reword, log_path=plog, dialogue_path=history.with_name("inner_dialogue.jsonl"))
    state = {"day": time.strftime("%Y-%m-%d")}

    def work():
        if state["day"] != time.strftime("%Y-%m-%d"):         # a new day: yesterday's practised set is closed
            state["day"] = time.strftime("%Y-%m-%d")
            pr.done.clear()
        return pr.work([r for r in today(history) if shared_record(r)])   # order 0172: no session's question

    def night():
        h = getattr(brain, "harness", None)
        if h is not None and getattr(h, "night_fn", None) is not None:
            return h.night()
        from cubbyllm.reasoning import sleep
        day = [p for p in (history, plog) if p.exists()]
        if not day:
            return {"skipped": "no records"}
        out = pathlib.Path(args.learned).parent if getattr(args, "learned", None) else history.with_name("sleep")
        return sleep.sleep(day, out, keep=shared_record)

    from cubbyllm.reasoning import nap_warmup
    if nap_warmup.on():                                 # step 1b (CB_NAP_WARMUP=1): the first nap stops like the others
        w = nap_warmup.run(loop.emitter)
        log(f"naps: warm-up at boot, {w['rows']} rows x {w['tokens']} tokens in {w['s']:.2f}s" if w
            else "naps: CB_NAP_WARMUP=1 but the programs seat does not sample: no warm-up")
    from cubby_serve import rule_api
    guard = (lambda: rule_api.store_of(brain).turn_lock) if rule_api.on() else None   # order 0172: one at a time
    brain.napper = naps.Napper(work=work, night=night, guard=guard).start()
    brain.practice = pr
    at = naps.night_at()
    log(f"naps ON (CB_NAPS=1): practice after {naps.idle_s() / 60:g} idle minutes when the card is free; the night "
        + (f"at {at[0]:02d}:{at[1]:02d}" if at else "off (CB_NIGHT_AT unset)"))
    return brain.napper
