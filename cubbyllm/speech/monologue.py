"""cubbyllm/speech/monologue.py -- order 0132 step 3: Cubby thinks out loud in a turn (``CB_MONOLOGUE=1``, off by default).

Once a turn's answer is settled, the host writes a short thought **from the record, in fixed sentences** (Nick,
2026-12-14, "Fixed sentences from the record"): what was asked, which way the turn went (the thalamus's route, or in
think mode 0120's proposal), and what the check said (the answer it certified, that it certified none, or that no
check ran). English or French, as the question. No decode: the talk seat writes nothing here (the order's probe,
2026-12-13: it wrote no usable thought, and once an untrue one). The board shows it before the answer, folded.

**It is grounded as replies are:** each sentence still passes ``grounded_prose`` against the question and the turn's
certified record (the certified answer, the store's facts the turn offered, Cubby's own name), read through the opener
view (a sentence's forced capital and the pronoun I are no names), or it is said as "I'm not sure." instead. **What
it says about the check is what the check said**, by construction: the one sentence about it is built from the
certified answer alone, so a refused answer is never in the thought. **The answer is still the VM's:** the thought is
written after the turn and nothing in the record is touched, so what is said, certified or refused is the same on and
off.

Wired: WIRED (``cubby_serve/talk_turn.py``: every ``/turn``).
"""
from __future__ import annotations

import os
import re
import time

__wiring__ = "WIRED"

FLAG = "CB_MONOLOGUE"
SELF = "Cubby"
UNSURE = {"en": "I'm not sure.", "fr": "Je ne suis pas sûr."}
_FACTS = {"en": "check the facts", "fr": "vérifier les faits"}
_TALK = {"en": "just talk", "fr": "simplement discuter"}
_MEMORY = {"en": "look in my memory", "fr": "chercher dans ma mémoire"}
WAYS = {"en": {"reasoning": _FACTS["en"], "facts": _FACTS["en"], "task": _FACTS["en"], "ask": _FACTS["en"],
               "math": "work it out", "plans": "make a plan", "web": "look it up on the web",
               "record": "look in the record", "talk": _TALK["en"], "chat": _TALK["en"], "memory": _MEMORY["en"],
               "learn": _MEMORY["en"], "help": "show what I can do"},
        "fr": {"reasoning": _FACTS["fr"], "facts": _FACTS["fr"], "task": _FACTS["fr"], "ask": _FACTS["fr"],
               "math": "faire le calcul", "plans": "faire un plan", "web": "chercher sur le web",
               "record": "regarder dans le registre", "talk": _TALK["fr"], "chat": _TALK["fr"],
               "memory": _MEMORY["fr"], "learn": _MEMORY["fr"], "help": "montrer ce que je sais faire"}}
OTHER = {"en": "take care of it", "fr": "m'en occuper"}            # a plugin's cortex: no name of its own here
SAY = {"en": {"asked": "You asked: {q}", "way": "I'll {way}.", "then": ", then ", "found": "What I found: {said}.",
              "none": "I couldn't confirm an answer.", "nocheck": "There is nothing to check here."},
       "fr": {"asked": "Tu demandes : {q}", "way": "Je vais {way}.", "then": ", puis ",
              "found": "Ce que j'ai trouvé : {said}.", "none": "Je n'ai pas pu confirmer de réponse.",
              "nocheck": "Il n'y a rien à vérifier ici."}}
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
    """What the thought may draw on: ``route`` (the way's words), ``said`` (the certified answer; ``""`` when no check
    ran, None when the check certified none), ``grounds`` (every string a name or number in the thought must occur in:
    the question, the certified answer, the offered store facts, Cubby)."""
    from .turn_lang import of as guess_lang  # order 0173 (CB_TALK_ROUTE=1): the turn's characters; off, guess_lang
    lang = "fr" if guess_lang(question) == "fr" else "en"
    words = WAYS[lang]
    items = [i for i in (proposal or []) if i]
    route = (rec.get("route") or {}).get("cortex") if isinstance(rec.get("route"), dict) else None
    keys = items or [route or rec.get("kind") or "chat"]
    way = SAY[lang]["then"].join(dict.fromkeys(words.get(k, OTHER[lang]) for k in keys))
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
    return {"lang": lang, "route": way, "said": said, "grounds": grounds, "answered": bool(said)}


def written(question: str, info: dict) -> list[str]:
    """The thought's fixed sentences: asked, the way, what the check said."""
    say = SAY[info["lang"]]
    q = " ".join((question or "").split())
    q = q if q[-1:] in ".?!" else q + "."
    if info["said"]:
        check = say["found"].format(said=info["said"].strip().rstrip("."))
    else:
        check = say["nocheck"] if info["said"] == "" else say["none"]
    return [say["asked"].format(q=q), say["way"].format(way=info["route"]), check]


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


def think(question: str, rec: dict, proposal: list | None = None) -> dict | None:
    """The turn's thought: ``{"text", "route", "said", "sentences", "unsure", "ms"}``, or None (an empty question)."""
    if not (question or "").strip():
        return None
    t0 = time.perf_counter()
    info = certified(question, rec, proposal)
    said, n, unsure = ground(" ".join(written(question, info)), info)
    return {"text": said, "route": info["route"], "said": info["said"], "sentences": n, "unsure": unsure,
            "ms": round(1000 * (time.perf_counter() - t0), 3)}


__all__ = ["FLAG", "SAY", "UNSURE", "WAYS", "certified", "ground", "on", "think", "written"]
