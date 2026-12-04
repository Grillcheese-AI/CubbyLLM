"""chat_conv_0079 -- a drafted conversation's state, and what the step tool does to it after a reply: the checks
(`chat_gate_0079`), a refused reply written again, and `regate` (split out of `chat_step_0079.py`, at its 300 lines).

Nick, 2026-11-28 ("more turns and avoid the small 1 turn ones"), the end of order 0079:
- **A refused reply is written again,** up to twice (`MAX_TRIES` in all), before the conversation is cut; each
  refused try stays with the turn (`rejected`), so the one that passed and the ones that did not are a chosen /
  rejected pair for the preference pass.
- **`regate`** runs today's checks over every kept turn. A cut that no longer holds (the reply passes now, or it was
  cut on fewer than `MAX_TRIES` tries) comes back: a passing reply is kept and the conversation goes on; a still
  refused one comes out, into the turn's `rejected`, and the user's turn is pending again, for the next session.
- **`relength`** draws 8 to 14 Cubby turns for every plan not yet done, and for the open conversations, keeping what
  is drafted and the fact plans' asks; the kind's turn and a second subject about halfway are drawn inside it.
- **A closing exchange ends it** (Cowork, 2026-11-28: 00194, 00220, 00221, 00222 stayed open after a goodbye inside
  the "may close now" window): a passing reply to a user's goodbye (`closing`, or `_BYE`) in the last two planned
  turns makes the conversation DONE; `close` does it for the conversations already left that way.

Wired: STANDALONE (`chat_step_0079.py reply | regate | relength`).
"""
from __future__ import annotations

import collections
import json
import pathlib
import random
import re

from cubbyllm.speech import cubby_record
from validation.sft import chat_gate_0079 as G
from validation.sft.chat_rows_0079 import Stop, _read, _write, facts_before

__wiring__ = "STANDALONE"

MAX_TRIES = 3
WORK = pathlib.Path(".")
_WORDS: tuple | None = None


def _p(*parts) -> pathlib.Path:
    return WORK.joinpath(*parts)


def plans() -> dict:
    return {p["id"]: p for p in _read(_p("plans.json"), [])}


def batch_of(cid: str) -> dict:
    for f in sorted(_p("batches").glob("b*.json")):
        b = _read(f)
        if cid in b["ids"]:
            return b
    raise Stop(f"{cid} is in no batch")


def conv_path(cid: str) -> pathlib.Path:
    return _p("convs", cid.replace(":", "_") + ".json")


def load(cid: str) -> dict:
    c = _read(conv_path(cid))
    if c is None:
        plan = plans().get(cid)
        if plan is None:
            raise Stop(f"no plan {cid}")
        c = {"id": cid, "plan": plan, "turns": [], "pending": None, "cut": None, "done": False}
    return c


def about_cubby(text: str) -> bool:
    return cubby_record.is_about_cubby(text) or bool(re.search(r"\b(are you|es-tu|tu es)\b", text, re.I))


def persona_words() -> tuple:
    """The run's persona word counts, and what Cubby says anyway in each language (frozen from the drafted replies on
    first use; by language since 2026-12-03, so a French everyday word, "journée", counts among French replies)."""
    global _WORDS
    if _WORDS is None:
        from validation.sft import chat_persona_0079 as L
        f = _p("persona_background_lang.json")
        if not f.exists():
            convs = [_read(g) for g in sorted(_p("convs").glob("*.json"))]
            _write(f, {lang: L.background([t["cubby"] for c in convs if c["plan"]["lang"] == lang for t in c["turns"]])
                       for lang in ("en", "fr")})
        _WORDS = (L.counts([p["persona"] for p in plans().values()]), _read(f))
    return _WORDS


def persona_of(plan: dict) -> tuple:
    """What the persona check needs for a conversation: its persona, the run's counts, its language's background."""
    df, by_lang = persona_words()
    return plan["persona"], df, by_lang.get(plan["lang"], {})


FACT_ROUTES = ("a request to look something up", "the fact grammar parses it", "a question about the world",
               "a yes to the offer to look it up", "details for the lookup", "a question after a greeting")


def needs_fact(t: dict) -> bool:
    """The turn needs a fact (Nick, 2026-12-03): the router's fact route (recorded since that day; from the route's
    reason before it), or a question asking for one (`fact_kinds.asks_fact`)."""
    from cubbyllm.speech import fact_kinds
    routed = t["needs_facts"] if "needs_facts" in t else t.get("route") in FACT_ROUTES
    return bool(routed) or fact_kinds.asks_fact(t["user"])


def check(t: dict, prior: list[dict], plan: dict) -> tuple[str | None, list[str]]:
    """The gate on a reply. The persona check runs on the agent sessions' rows only: the driver's Cubby side never
    sees the persona, so a persona word there is a coincidence (Cowork, 2026-12-03: 7 of 7 in the API test). A turn
    whose prompt showed Nick's rows (`examples`) is refused when it copies one (`chat_nick_0079.copies`). After the API
    run of 460: an offer to look it up whose subject the router cannot keep, and, with the driver's `--words` and
    `--ceiling` (the turn's `budget`, `ceiling`), a reply over them (`chat_held_0079.too_long`); both held, never cut."""
    context = t["facts"] + [x for u in prior for x in (u["user"], u["cubby"])]
    why, ran = G.gate(t["cubby"], t["user"], context, t["mood"], about_cubby(t["user"]), plan["lang"],
                      tuple(plan["persona"].get("places") or ()), tuple(u["user"] for u in prior),
                      None if plan.get("run") == "api" else persona_of(plan), tuple(u["cubby"] for u in prior),
                      t["facts"], needs_fact(t))
    if not why and t.get("examples"):                  # Nick's rows shown in its prompt: their wording is not copied
        from validation.sft.chat_nick_0079 import copies
        why, ran = copies(t["cubby"], t["examples"], [t["user"], *t["facts"]]), ran + ["copies an example"]
    if not why:                                        # test40: a checked fact stays for the conversation
        why, ran = G.disowns(t["cubby"], facts_before(prior, t["facts"])), ran + ["disowns"]
    if not why:                                        # run460: an offer names its subject; the driver's word budget
        why = G.offer_unnamed(t["cubby"], t["user"]) or G.too_long(t["cubby"], t["user"], t.get("budget"), t.get("ceiling"))
        ran = ran + ["offer named", "length"]
    return why, ran


def _try(why: str, reply: str, ran: list[str]) -> dict:
    return {"cubby": reply, "why": why, "checks": ran}


_BYE = re.compile(r"\b(?:bye|goodbye|good night|goodnight|see you|see ya|talk (?:to you )?(?:later|soon)|gotta go|take care|"
                  r"au revoir|à plus|a plus|à bientôt|a bientot|bonne (?:soirée|nuit|journée)|salut[ !.]*$|ciao|tchao)\b",
                  re.I)


def closes(c: dict, t: dict) -> bool:
    """A goodbye in the last two planned turns, answered: the conversation is DONE."""
    return len(c["turns"]) >= c["plan"]["length"] - 2 and bool(t.get("closing") or _BYE.search(t.get("user") or ""))


def cmd_close() -> str:
    """The open conversations whose last exchange is a passing goodbye after at least 8 Cubby turns (the plans'
    floor; the sessions wrote some a turn or two before the window): marked DONE."""
    out = []
    for f in sorted(_p("convs").glob("*.json")):
        c = _read(f)
        if c["done"] or c["cut"] or c.get("pending") or not c["turns"]:
            continue
        if len(c["turns"]) >= 8 and _BYE.search(c["turns"][-1]["user"]) and c["turns"][-1].get("gate") == "ok":
            c["done"] = True
            _write(f, c)
            out.append(c["id"])
    return json.dumps({"closed": out})


CUTS = ("d:", "h:", "claims a body", "speaks of a past", "names a place", "knows the persona", "empty")


def soft(why: str | None) -> bool:
    """A refusal that holds the reply out of the rows after its tries and lets the conversation go on: every style
    check (Cowork, 2026-12-03: a repeated phrase after the first API test; after test40, a feeling not backed, an
    emoji, the perspective, g and the rest). Only a fact or a self claim (d, h), a body or a past, and what the user
    has not said (a place, the persona) cut (`CUTS`), and an empty reply."""
    return bool(why) and not why.startswith(CUTS)


def cmd_reply(cid: str, text: str, meta: dict | None = None) -> str:
    c = load(cid)
    if c["cut"] or c["done"] or not c["pending"]:
        raise Stop("no user turn is waiting for a reply" if not c["pending"] else f"finished ({c['cut']})")
    tries = list(c["pending"].get("rejected") or [])
    t = {**{k: v for k, v in c["pending"].items() if k != "rejected"}, **(meta or {}), "cubby": text.strip()}
    why, ran = check(t, c["turns"], c["plan"])
    if why and len(tries) + 1 < MAX_TRIES:
        c["pending"]["rejected"] = tries + [_try(why, t["cubby"], ran)]
        _write(conv_path(cid), c)
        return (f"REFUSED: {why}. Write Cubby's reply to the same user turn again, avoiding that "
                f"(try {len(tries) + 2} of {MAX_TRIES}), and send it with: reply")
    held = soft(why)
    closing = (not why or held) and closes(c, t)
    c["turns"].append({**t, "gate": why or "ok", "checks": ran, "rejected": tries})
    c["pending"] = None
    if why and not held:
        c["cut"] = why
    elif len(c["turns"]) >= c["plan"]["length"] or closing:
        c["done"] = True
    _write(conv_path(cid), c)
    if why and not held:
        return f"CUT: {why} ({MAX_TRIES} tries). The turns before it are kept; go to the next conversation."
    if c["done"]:
        return "DONE: this conversation is complete. Go to the next one."
    if held:
        return (f"HELD: {why} ({MAX_TRIES} tries); the reply stays in the conversation and gives no row. Write the "
                f"user's next message (turn).")
    return f"OK ({len(c['turns'])} of {c['plan']['length']} Cubby turns). Write the user's next message (turn)."


def id_range(ids: str) -> set[str]:
    """"540-999,1003" -> the conversation ids (the driver's `--ids` form)."""
    out = set()
    for part in ids.split(","):
        lo, _, hi = part.strip().partition("-")
        num = lambda s: int(s.split(":")[-1])  # noqa: E731
        out |= {f"c0079f:{k:05d}" for k in range(num(lo), num(hi or lo) + 1)}
    return out


def cmd_regate(ids: set[str] | None = None) -> str:
    """Every conversation (or those of `ids`: after the run of 460, `--ids 540-999` leaves the first 500's persona
    failures as they are) through today's checks: a cut that no longer holds reopens the conversation."""
    counts = collections.Counter()
    for f in sorted(_p("convs").glob("*.json")):
        c = _read(f)
        if ids is not None and c["id"] not in ids:
            continue
        if c.get("pending"):                             # a session is on it: left as it is
            counts["left: a turn pending"] += 1
            continue
        state = "kept"
        for k, t in enumerate(c["turns"]):
            why, ran = check(t, c["turns"][:k], c["plan"])
            t.update(gate=why or "ok", checks=ran)
            tries = list(t.get("rejected") or [])
            if not why or soft(why):
                continue                                 # passing, or held (a repeated phrase): the conversation goes on
            c["turns"], c["done"] = c["turns"][:k], False
            if len(tries) + 1 < MAX_TRIES:               # the cut no longer holds: the reply comes out, the turn waits
                pend = {x: v for x, v in t.items() if x not in ("cubby", "gate", "checks", "rejected")}
                c["pending"], c["cut"] = {**pend, "rejected": tries + [_try(why, t["cubby"], ran)]}, None
                state = "back to pending"
            else:
                c["turns"].append(t)
                c["cut"], state = why, "cut"
            break
        else:                                            # every turn passes: a finished one stays finished (a goodbye
            was = c.get("cut")                           # before the planned length; 92 of run460's reopened before)
            c["cut"], c["done"] = None, bool(c.get("done") or len(c["turns"]) >= c["plan"]["length"]
                                             or (c["turns"] and closes(c, c["turns"][-1])))
            state = "reopened" if was else ("done" if c["done"] else "open")
        counts[state] += 1
        _write(f, c)
    return json.dumps(dict(counts))


def _draw(rng: random.Random, have: int, plan: dict) -> dict:
    """8 to 14 Cubby turns, more than `have` already drafted; the kind's turn and the second subject inside it."""
    length = max(rng.randint(8, 14), have + 2)
    out = {"length": length}
    if plan.get("kind_turn", 0) >= have:               # the kind's turn not yet reached: drawn again
        out["kind_turn"] = rng.randint(max(1, have), length - 2)
    half = length // 2
    second = half if half != out.get("kind_turn", plan.get("kind_turn")) else half + 1
    out["second_turn"] = max(second, have)
    return out


def cmd_relength(seed: int = 79) -> str:
    """Every plan not yet done, and every open conversation, drawn again at 8 to 14 Cubby turns."""
    allp = _read(_p("plans.json"))
    counts = collections.Counter()
    for p in allp:
        c = _read(conv_path(p["id"]))
        rng = random.Random(f"0079:relength:{seed}:{p['id']}")
        if c is None:
            p.update(_draw(rng, 0, p))
            counts["plans"] += 1
        elif not (c["done"] or c["cut"]):
            have = len(c["turns"]) + bool(c.get("pending"))
            c["plan"].update(_draw(rng, have, c["plan"]))
            p.update({k: c["plan"][k] for k in ("length", "kind_turn", "second_turn")})
            _write(conv_path(p["id"]), c)
            counts["open conversations"] += 1
    _write(_p("plans.json"), allp)
    return json.dumps(dict(counts))
