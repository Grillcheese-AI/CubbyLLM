"""cubbyllm/reasoning/practice.py -- order 0132 step 2: practice in downtime, the inner dialogue (run by naps and the
night, ``reasoning/naps.py``; nothing here runs in a turn).

**The agenda** (``agenda``): the day's refused asks (no answer spoken), each question once, not practised before,
ranked by the surprise its refusal caused (0127's ``mood.surprise`` when the record carries it, else 0), then by how
often its group recurs. The group is the caller's key (0126's form keys when probes are mounted), else the striatum's
question shape.

**Three voices, each a part that exists:**
- **the asker** puts the question back as recorded, then in the rewordings ``reword(question)`` gives (the talk seat's,
  practice prompts only, never facts; none when no rewording is given);
- **the answerer** tries again with no turn budget, one step an attempt:
  1. the ask loop as served (its proposers, the hippocampus when mounted, its lookups through the host's fetch rule),
     with no deadline (``ask_budget.unbounded``);
  2. ``k`` sampled plans from the programs seat in one batched decode (``emit_samples``, k up to 32), each plan then
     walked and gated as the loop walks its own;
  3. 0119's math helper, for a question the grammar reads as mathematics (``math_turn``), when the helper is on for
     turns (``CB_MATH_HELPER=1``): a certified answer a turn cannot give tomorrow is not practice;
- **the critic** is the VM, through the loop's gate: ``verified`` on the record. Nothing else judges.

The first certified try ends the item. **A certified try** leaves what the loop's own path leaves (0083's live write
keeps the hippocampus episode when ``CB_ASK_MEMORY_WRITE=1``) and a line in the practice log, which the night's
``sleep.py`` reads as a day file (trusted facts consolidate, skills mine, as for any record). **A refused try** goes to
0049's ``MistakeMemory`` with its reason. No weights change here.

**The inner-dialogue record** (``log``, and ``dialogue_path`` on disk): each item's questions, tries, verdicts and
times, for the owner's audit view only. The practice log (``log_path``) holds the certified records alone, so the
night reads it as a day file.

Each try runs on its own copy of the loop (the served loop is shared with turns): the copy keeps the world, the source,
the hippocampus and the gate, writes no turn history, and speaks in direct mode (no paraphrase is computed).

Wired: WIRED (``cubby_serve`` hands ``Practice(...).work`` to the ``Napper`` when ``naps.on()``).
"""
from __future__ import annotations

import copy
import json
import pathlib
import time
from collections import Counter
from dataclasses import dataclass, field

__wiring__ = "WIRED"

K = 32                   # sampled plans a try, at most


@dataclass
class Item:
    id: str                  # the day's record that asked it first
    norm: str                # the question, normalized: what "practised before" and the mistake memory key on
    question: str
    key: str
    surprise: float = 0.0
    reason: str | None = None
    tries: list = field(default_factory=list)
    certified: dict | None = None


def refused(rec: dict) -> bool:
    return bool(rec.get("question")) and not rec.get("verified") and rec.get("answer") is None


def norm(q: str) -> str:
    from .planner import normalize
    return normalize(" ".join(str(q or "").split()))


def agenda(records: list[dict], done=frozenset(), key=None) -> list[Item]:
    """The refused questions in ``records``, each once, none whose normalized question is in ``done``."""
    from .striatum import question_shape
    key = key or question_shape
    seen, items = set(done), []
    for r in records:
        q = " ".join(str(r.get("question") or "").split())
        n = norm(q)
        if not refused(r) or n in seen:
            continue
        seen.add(n)
        items.append(Item(str(r.get("id") or n), n, q, key(q), float((r.get("mood") or {}).get("surprise") or 0.0),
                          r.get("reason")))
    counts = Counter(i.key for i in items)
    return sorted(items, key=lambda i: (-i.surprise, -counts[i.key]))   # stable: the day's order breaks ties


def seat(emitter, role: str):
    """The seat behind ``emitter`` for ``role`` (a `ContextualEmitter`'s adapter), else the emitter itself."""
    return (getattr(emitter, "adapters", None) or {}).get(role, emitter)


def reword_with(talk, n: int = 3):
    """The asker's rewordings from the talk seat (``emit_samples``): up to ``n`` distinct questions, each a practice
    prompt only (the VM still marks every try on it). None without a talk seat that samples."""
    if not hasattr(talk, "emit_samples"):
        return None

    def reword(q: str) -> list[str]:
        out = []
        for r in talk.emit_samples(f"Ask this question again in other words, as one question: {q}", n,
                                   max_new_tokens=48):
            r = " ".join(str(r).split())
            if r.endswith("?") and r.lower() != q.lower() and r not in out:
                out.append(r)
        return out
    return reword


class _Fixed:
    """An emitter that writes one given plan (a sampled one), for the loop to walk and gate."""
    name = "practice:sample"

    def __init__(self, raw: str) -> None:
        self.raw = raw

    def emit(self, prompt, **kw):
        return self.raw


class Practice:
    def __init__(self, loop, *, k: int = K, reword=None, mistakes=None, log_path=None, dialogue_path=None,
                 clock=time.time) -> None:
        self.loop, self.k, self.reword, self.clock = loop, max(0, min(int(k), K)), reword, clock
        from ..selfimprove.mistakes import MistakeMemory
        self.mistakes = mistakes if mistakes is not None else MistakeMemory()
        self.log_path = pathlib.Path(log_path) if log_path else None
        self.dialogue_path = pathlib.Path(dialogue_path) if dialogue_path else None
        self.log: list[dict] = []
        self.done: set[str] = set()

    # -- one try ---------------------------------------------------------------------------------------------------
    def _copy(self, emitter=None):
        lp = copy.copy(self.loop)
        lp.history, lp.history_path = [], None
        if isinstance(getattr(lp, "calls", None), dict):
            lp.calls = dict(lp.calls)                       # the served loop's counters stay the turns' own
        if emitter is not None:
            lp.emitter = emitter
        return lp

    def _ask(self, lp, question: str) -> dict:
        from ..speech import talk_mode
        from . import ask_budget
        with talk_mode.during(talk_mode.DIRECT), ask_budget.unbounded():
            return lp.ask(question)

    def _mark(self, item: Item, voice: str, question: str, rec: dict, t0: float) -> bool:
        ok = bool(rec.get("verified")) and rec.get("answer") is not None
        item.tries.append({"voice": voice, "asked": question, "verified": ok, "reason": rec.get("reason"),
                           "s": round(self.clock() - t0, 3)})
        if ok:
            item.certified = {"voice": voice, "asked": question}
            self._write(dict(rec, practice={"item": item.id, "voice": voice}))
        else:
            self.mistakes.attempt(item.norm, item.key, str(rec.get("plan") or rec.get("reason") or ""), False,
                                  str(rec.get("reason") or ""))
        return ok

    def _write(self, rec: dict, path: pathlib.Path | None = None) -> None:
        path = path or self.log_path
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")

    # -- the voices, as steps ----------------------------------------------------------------------------------------
    def steps(self, item: Item):
        """The item's tries, one callable a step; a step after a certified try does nothing."""
        asks = [item.question] + [q for q in (self.reword(item.question) if self.reword else []) if q != item.question]
        for q in asks:
            yield lambda q=q: item.certified or self._try_loop(item, q)
            yield lambda q=q: item.certified or self._try_samples(item, q)
        yield lambda: item.certified or self._try_math(item)

    def _try_loop(self, item: Item, q: str) -> None:
        t0 = self.clock()
        self._mark(item, "loop", q, self._ask(self._copy(), q), t0)

    def _try_samples(self, item: Item, q: str) -> None:
        from .naps import stopping
        from .ask_words import strip_as_of
        sample = getattr(seat(self.loop.emitter, "programs"), "emit_samples", None)
        if sample is None or self.k == 0:
            return
        t0 = self.clock()
        raws = sample(strip_as_of(q)[0], self.k, max_new_tokens=getattr(self.loop, "max_new", 96))
        for raw in dict.fromkeys(raws):                         # each distinct plan once, in the order sampled
            if stopping() or self._mark(item, "samples", q, self._ask(self._copy(_Fixed(raw)), q), t0):
                return

    def _try_math(self, item: Item) -> None:
        from . import math_turn
        if not math_turn.on():
            return
        t0 = self.clock()
        got = math_turn.answer(item.question)
        if got is None:
            return
        said = math_turn.line(got)
        self._mark(item, "math", item.question, {"verified": said is not None, "answer": said,
                                                 "reason": None if said else got.get("how"), "math": got}, t0)

    # -- a nap's work ------------------------------------------------------------------------------------------------
    def work(self, records: list[dict], key=None):
        """The steps for the agenda over ``records`` (for ``Napper(work=...)``); each item's record goes to ``log``."""
        for item in agenda(records, self.done, key):
            t0 = self.clock()
            yield from self.steps(item)
            self.done.add(item.norm)
            self.log.append({"item": item.id, "question": item.question, "key": item.key, "surprise": item.surprise,
                             "tries": item.tries, "certified": item.certified, "s": round(self.clock() - t0, 3),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%S")})
            if self.dialogue_path is not None:
                self._write(self.log[-1], self.dialogue_path)
