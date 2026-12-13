"""plan_turn -- order 0120's ``plans`` item: a word problem solved step by step in the VM (H-E19's step loop), spoken
only under order 0078's vote (k tries; said when at least m of them land on the same VM value, else refused).

The k tries run in lockstep, as 0078's read ran them (`validation/exp_0078_dev_read.py`): each try keeps its own slot
table, the live tries that share a prompt are sampled in one batched decode (`emit_samples`, temperature 0.7, top-k
40), and each step is slot-checked, filled and run in the VM. Every value is the VM's; a try that is refused counts as
a try, never as a vote (`speak_vote.vote`). Two savings change no outcome:
- a filled step the VM already ran for this question is not run again (the VM is deterministic): tries that agree
  cost one run a step, not k;
- the vote is settled as soon as it is decided: refused once no value can still reach m votes, spoken once a value
  has m votes and m is over half of k (no other value can then reach m, so no tie).

Every VM run goes through ``emit.format.vm_run``, the door the harness counts and caps (a frame's tool calls), and
the samples through the seat's ``emit_samples`` (the harness charges its tokens). Run out of either and the frame is
exhausted: a refusal, never a guess.

``CB_PLANS_K`` (default 8) and ``CB_PLANS_M`` (default 8): 0078 chose k 8, m 8 for S0, the programs adapter served
today, and k 8, m 7 for S1, on dev's 209 (`docs/orders/0078-gsm8k-solved-and-checked.md`).

Wired: WIRED (`cubbyllm/brain.py` runs it for a route with ``plan``; only `think_route.item_route` makes one, behind
``CB_THINK=1``).
"""
from __future__ import annotations

import os

from .slots import Span, canon, extract, num_value
from .step_loop import MAX_STEPS, PROMPT_HEAD, PROMPT_TAIL, derivation, parse_emission, render_step, wrap_step

__wiring__ = "WIRED"
__all__ = ["k_m", "has_quantities", "solve", "programs_seat", "answer"]

TEMPERATURE, TOP_K, MAX_NEW = 0.7, 40, 96


def k_m() -> tuple[int, int]:
    k = int(os.environ.get("CB_PLANS_K", "8") or 8)
    m = int(os.environ.get("CB_PLANS_M", "8") or 8)
    if not 1 <= m <= k:
        raise ValueError(f"CB_PLANS_M={m} must be between 1 and CB_PLANS_K={k}")
    return k, m


def has_quantities(text: str) -> bool:
    """A word problem states at least two quantities (the host's own slot reading; no model)."""
    return sum(1 for s in extract(text, words=True).spans if s.kind == "N") >= 2


class _Try:
    """One try: its own slot table, stepped by the emission it is handed (0078's ``Chain``)."""

    def __init__(self, question: str, constants):
        self.table = extract(question, constants=constants)
        self.k, self.answer, self.refused, self.done = 0, None, None, False

    def prompt(self) -> str:
        return PROMPT_HEAD + self.table.annotate().strip() + PROMPT_TAIL

    def step(self, raw: str, run, max_steps: int) -> None:
        kind, what = parse_emission(raw)
        if kind == "stop":
            s = self.table.get(what)
            self.done = True
            self.answer, self.refused = (num_value(s.filled), None) if s is not None else (None, f"stop on {what}")
            return
        if kind != "step":
            self.refused, self.done = "malformed step", True
            return
        block = render_step(self.k, what.ops)
        verdict = self.table.check(block)
        if not verdict.ok:
            self.refused, self.done = verdict.reason, True
            return
        v = run(wrap_step(self.table.fill(block)))
        if v is None:
            self.refused, self.done = "vm: the step did not run", True
            return
        self.k += 1
        self.table.spans.append(Span(f"$S{self.k}", derivation(what.ops).replace("$", ""), -1, -1, "S", canon(v)))
        if self.k > max_steps:
            self.refused, self.done = f"no stop within {max_steps} steps", True


def _settled(tries: list, k: int, m: int) -> str | None:
    """'refuse' when no value can still reach m votes; 'speak' when one has m and m is over half of k; else None."""
    from .speak_vote import same
    alive = sum(1 for t in tries if not t.done)
    groups: list[list[float]] = []
    for t in tries:
        if t.done and t.answer is not None:
            g = next((g for g in groups if same(t.answer, g[0])), None)
            (groups.append([t.answer]) if g is None else g.append(t.answer))
    top = max((len(g) for g in groups), default=0)
    if top >= m and 2 * m > k:
        return "speak"
    if max(top, 0) + alive < m:
        return "refuse"
    return None


def solve(question: str, seat, k: int = 8, m: int = 8, vm=None, world=None, max_steps: int = MAX_STEPS,
          max_new_tokens: int = MAX_NEW, seed: int = 0) -> dict:
    """k lockstep tries -> {"answer": the value said or None, "why", "votes", "values", "vm_runs", "samples"}."""
    from ..emit.format import vm_run
    from .speak_vote import vote
    vm = vm or vm_run
    constants = world.constants(question) if world is not None else None
    tries = [_Try(question, constants) for _ in range(k)]
    memo: dict = {}

    def run(program: str):
        if program not in memo:
            ok, result = vm(program)
            memo[program] = num_value(result) if ok else None
        return memo[program]

    samples, early = 0, None
    for step in range(max_steps + 2):
        early = _settled(tries, k, m)
        live = [t for t in tries if not t.done]
        if early or not live:
            break
        groups: dict = {}
        for t in live:
            groups.setdefault(t.prompt(), []).append(t)
        for gi, (prompt, ts) in enumerate(groups.items()):
            raws = seat.emit_samples(prompt, len(ts), max_new_tokens=max_new_tokens, temperature=TEMPERATURE,
                                     top_k=TOP_K, seed=(seed * 100 + step) * 100 + gi)
            samples += len(ts)
            for t, raw in zip(ts, raws):
                t.step(raw, run, max_steps)
    values = [t.answer if t.done else None for t in tries]
    v = vote(values, m)
    return {"answer": v["answer"], "why": v["why"], "votes": v["votes"], "k": k, "m": m,
            "values": [None if x is None else canon(x) for x in values], "vm_runs": len(memo), "samples": samples,
            "settled_early": early}


def programs_seat(emitter):
    """The seat that samples programs: under the served ``ContextualEmitter`` (``adapters["programs"]``) and its
    ``SlotEmitter`` (``inner``), unwrapped to the bottom first: the wrappers' own ``emit_samples`` route by role with
    the talk seat's arguments. None when the bottom does not sample."""
    for _ in range(4):
        adapters = getattr(emitter, "adapters", None)
        below = (adapters.get("programs") if isinstance(adapters, dict) and "programs" in adapters
                 else getattr(emitter, "inner", None))
        if below is None:
            break
        emitter = below
    return emitter if emitter is not None and hasattr(emitter, "emit_samples") else None


def answer(brain, question: str) -> dict:
    """The ``plans`` turn's task record (the shape ``task_answer`` returns, so the turn speaks it the same way)."""
    from .arith_world import ArithmeticWorld
    k, m = k_m()
    seat = programs_seat(brain.emitter)
    if seat is None:
        return {"speak_ok": False, "vm_answer": None, "verdict": "no seat samples here", "plan": None, "facts": []}
    got = solve(question, seat, k=k, m=m, world=ArithmeticWorld())
    said = canon(got["answer"]) if got["answer"] is not None else None
    return {"speak_ok": said is not None, "vm_answer": said, "verdict": got["why"] or "agreed", "plan": got,
            "facts": []}
