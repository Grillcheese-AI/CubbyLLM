"""cubbyllm/speech/monologue.py -- order 0132 step 3: Cubby thinks out loud in a turn (``CB_MONOLOGUE=1``, off by default).

Once a turn's answer is settled, the talk seat writes a short thinking stream: what was asked, which way the turn went
(the thalamus's route, or in think mode 0120's proposal), and what the check said (the VM's answer, that it certified
none, or that no check ran). The board shows it before the answer, folded.

**It is grounded as replies are:** each sentence passes ``grounded_prose`` against the question and the turn's certified
record (the VM's answer when it was spoken, the store's facts the turn offered, Cubby's own name), read through the
opener view (a sentence's forced capital and the pronoun I are no names), or it is said as "I'm not sure." instead. **The answer is still the VM's:** the thought is written after the turn, greedily, outside the
turn's budget, and nothing in the record is touched, so what is said, certified or refused is the same on and off.
No talk seat (a programs-only emitter, the stand-in), or the seat fails: no thought, and the turn is as it was.

Wired: WIRED (``cubby_serve/talk_turn.py``: every ``/turn``).
"""
from __future__ import annotations

import os
import re
import time

__wiring__ = "WIRED"

FLAG = "CB_MONOLOGUE"
MAX_TOKENS = 64
SELF = "Cubby"
UNSURE = {"en": "I'm not sure.", "fr": "Je ne suis pas sûr."}
ROUTES = {"en": {"reasoning": "a fact check", "facts": "a fact check", "task": "a fact check", "ask": "a fact check",
                 "math": "the math", "plans": "a plan", "talk": "a chat", "chat": "a chat", "memory": "my memory",
                 "learn": "my memory", "help": "help"},
          "fr": {"reasoning": "une vérification", "facts": "une vérification", "task": "une vérification",
                 "ask": "une vérification", "math": "le calcul", "plans": "un plan", "talk": "une conversation",
                 "chat": "une conversation", "memory": "ma mémoire", "learn": "ma mémoire", "help": "l'aide"}}
_SENT = re.compile(r"(?<=[.!?])\s+")


def on() -> bool:
    return os.environ.get(FLAG, "") == "1"


def _strs(v) -> list[str]:
    if v is None or v is False:
        return []
    if isinstance(v, dict):
        return [s for x in v.values() for s in _strs(x)]
    if isinstance(v, (list, tuple, set)):
        return [s for x in v for s in _strs(x)]
    return [str(v)]


def certified(question: str, rec: dict, proposal: list | None = None) -> dict:
    """What the thought may draw on: ``route`` (its words), ``said`` (what the check said), ``grounds`` (every string a
    name or number in the thought must occur in: the question, the certified answer, the offered store facts, Cubby)."""
    from .identity import guess_lang
    lang = "fr" if guess_lang(question) == "fr" else "en"
    words = ROUTES[lang]
    items = [i for i in (proposal or []) if i]
    route = (rec.get("route") or {}).get("cortex") if isinstance(rec.get("route"), dict) else None
    way = ", ".join(words.get(i, str(i)) for i in items) if items else words.get(route or rec.get("kind") or "", "a chat")
    grounds, said = [question, SELF], None
    task = rec.get("task") if isinstance(rec.get("task"), dict) else None
    if task is not None:                                 # the brain's reasoning or math path: the VM's own answer
        grounds += _strs(task.get("facts"))
        if task.get("speak_ok") and task.get("vm_answer") is not None:
            said = str(task["vm_answer"])
    elif "verified" in rec:                              # the ask loop: its answer, when it certified one
        if rec.get("verified") and rec.get("answer"):
            said = "; ".join(_strs(rec["answer"]))
    else:                                                # a chat, help or memory turn: no check ran
        said = ""
    if said:
        grounds.append(said)
    none = {"en": ("no check ran", "the check certified no answer"), "fr": ("aucune vérification", "aucune réponse vérifiée")}
    told = said if said else none[lang][0 if said == "" else 1]
    return {"lang": lang, "route": way, "said": told, "grounds": grounds, "answered": bool(said)}


def prompt(question: str, info: dict) -> tuple[str, dict]:
    lines = [f"asked: {question}", f"way: {info['route']}", f"the check: {info['said']}"]
    text = ("About this turn:\n" + "\n".join(f"- {l}" for l in lines) +
            "\n\nThink out loud in one or two short sentences, in the first person: what was asked, which way you are "
            "taking, and what the check said. Use ONLY these lines; every NAME and NUMBER must appear exactly as given.")
    ctx = {"role": "talk", "facts": [("this turn", "asked", question), ("this turn", "way", info["route"]),
                                     ("this turn", "the check", info["said"])],
           "question": "What are you thinking?" if info["lang"] == "en" else "À quoi penses-tu ?"}
    return text, ctx


def ground(text: str, info: dict) -> tuple[str, int, int]:
    """Each sentence kept if grounded, else "I'm not sure." (once in a row). -> (thought, sentences, unsure)."""
    from cubbyllm.reasoning.ask_words import grounded_prose
    from cubbyllm.reasoning.opener_view import opener_view   # a sentence's opener and "I" are no names (as replies read)
    sents = [s for s in _SENT.split(" ".join((text or "").split())) if s.strip()]
    out, unsure = [], 0
    for s in sents:
        if grounded_prose(opener_view(s), info["grounds"], "")[0]:
            out.append(s)
            continue
        unsure += 1
        if not out or out[-1] != UNSURE[info["lang"]]:
            out.append(UNSURE[info["lang"]])
    return " ".join(out), len(sents), unsure


def seat(brain):
    """The talk seat, as the profile's paraphrase finds it: a split emitter with a ``talk`` role; else None."""
    e = getattr(brain, "emitter", None)
    adapters = getattr(e, "adapters", None)
    return e if isinstance(adapters, dict) and "talk" in adapters and getattr(e, "is_split", False) else None


def think(talk, question: str, rec: dict, proposal: list | None = None) -> dict | None:
    """The turn's thought: ``{"text", "route", "sentences", "unsure", "ms"}``, or None (no seat, or it failed)."""
    if talk is None:
        return None
    from cubbyllm.emit.base import clean_reply
    from cubbyllm.reasoning.ask_forms import PARAPHRASE_SYSTEM
    info = certified(question, rec, proposal)
    text, ctx = prompt(question, info)
    t0 = time.perf_counter()
    try:
        raw = talk.emit(text, max_new_tokens=MAX_TOKENS, context=ctx, temperature=0.0, system=PARAPHRASE_SYSTEM)
    except Exception:                                    # noqa: BLE001 -- no thought; the turn is as it was
        return None
    said, n, unsure = ground(clean_reply(raw), info)
    if not said:
        return None
    return {"text": said, "route": info["route"], "sentences": n, "unsure": unsure,
            "ms": round(1000 * (time.perf_counter() - t0))}


__all__ = ["FLAG", "MAX_TOKENS", "UNSURE", "certified", "ground", "on", "prompt", "seat", "think"]
