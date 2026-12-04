"""exp_0092_profile -- the talk seat's decode on the card, timed (order 0092, addendum steps 6 and 7; nothing changed).

- ``batch_steps``: a step's time at batch 1 and batch 4 (the four samples 0079's item 5 draws in one decode), from
  grilly2's streamer (one ``put`` for the prompt, then one a step): the prefill (the prompt read and the first
  token) apart from the steps after it.
- ``same_rows``: greedy, the four rows of a batch against the row decoded alone (the batch changes no number); sampled,
  the same seed twice gives the same four rows.
- ``profile``: one decode step's parts -- the embedding, the context read, the layers (MinGRU and attention apart),
  the adapter, the 128,000-wide output projection, the sampling kernel, the read-back of the drawn ids -- each part
  wrapped on the live model for the run, then put back. The parts' sum against the step's time says whether the
  card's ops wait for their result (eager: the parts are what they cost) or queue (the time lands on the read-back).

Wired: STANDALONE (order 0092's read; ``exp_0092_addendum --arm chat`` runs it after the conversations).
"""
from __future__ import annotations

import collections
import statistics
import time

__wiring__ = "STANDALONE"


class Steps:
    """grilly2's streamer: when each ``put`` came."""

    def __init__(self):
        self.t = []

    def put(self, _x):
        self.t.append(time.perf_counter())

    def end(self):
        pass


def _cut(row: list, eos: int) -> list:
    return row[:row.index(eos) + 1] if eos in row else row


def batch_steps(trunk, ids: list, n_new: int = 64, reps: int = 5, sizes: tuple = (1, 4)) -> dict:
    out = {}
    for b in sizes:
        runs = []
        for r in range(reps):
            st = Steps()
            trunk.generate("talk", [ids] * b, n_new, temperature=0.7, seed=100 + r, streamer=st)
            steps = len(st.t) - 1
            runs.append({"steps": steps, "prefill_s": st.t[1] - st.t[0],
                         "step_ms": 1000 * (st.t[-1] - st.t[1]) / max(1, steps - 1)})
        out[f"batch {b}"] = {"step_ms_median": round(statistics.median(x["step_ms"] for x in runs), 2),
                             "prefill_s_median": round(statistics.median(x["prefill_s"] for x in runs), 3),
                             "steps": [x["steps"] for x in runs]}
    if sizes != (1, 4):                                  # addendum 2's read: the step at each batch size alone
        return out
    one, four = out["batch 1"], out["batch 4"]
    out["batch 4 over batch 1"] = round(four["step_ms_median"] / one["step_ms_median"], 2) if one["step_ms_median"] else 0.0
    n = statistics.median(four["steps"])                 # four samples of n tokens: one batch, or four decodes of one
    out["four samples of the median length (s)"] = {
        "one batch": round(four["prefill_s_median"] + n * four["step_ms_median"] / 1000, 2),
        "four decodes": round(4 * (one["prefill_s_median"] + n * one["step_ms_median"] / 1000), 2)}
    return out


def same_rows(trunk, ids: list, n_new: int = 48) -> dict:
    eos = trunk.eos
    alone = _cut(trunk.generate("talk", [ids], n_new)[0], eos)
    batch = [_cut(r, eos) for r in trunk.generate("talk", [ids] * 4, n_new)]
    s1 = [_cut(r, eos) for r in trunk.generate("talk", [ids] * 4, n_new, temperature=0.7, seed=5)]
    s2 = [_cut(r, eos) for r in trunk.generate("talk", [ids] * 4, n_new, temperature=0.7, seed=5)]
    return {"greedy: each batch row = the row alone": all(r == alone for r in batch),
            "sampled: the same seed, the same four rows": s1 == s2,
            "sampled: the four rows differ from each other": len({tuple(r) for r in s1}) > 1}


def _wrap(obj, name: str, label: str, acc: dict, phase: list, undo: list) -> None:
    orig = getattr(obj, name)

    def timed(*a, **k):
        t = time.perf_counter()
        try:
            return orig(*a, **k)
        finally:
            acc[phase[0]][label] += time.perf_counter() - t
            acc[phase[0]][label + " #"] += 1
    had = name in vars(obj)
    object.__setattr__(obj, name, timed)
    undo.append(lambda: object.__setattr__(obj, name, orig) if had else object.__delattr__(obj, name))


def profile(trunk, ids: list, n_new: int = 64, reps: int = 5) -> dict:
    from cubbyllm.ops.grilly_seats import grilly
    g = grilly()
    from grilly.infer import sampling                     # noqa: E402 -- validation reads grilly2's parts directly
    trunk.use("talk")
    model = trunk._model
    acc = {"prefill": collections.Counter(), "steps": collections.Counter(), "-": collections.Counter()}
    phase, undo = ["-"], []
    _wrap(model.model, "embed_tokens", "embedding", acc, phase, undo)
    _wrap(model, "context", "context read", acc, phase, undo)
    for i, layer in enumerate(model.model.layers):
        kind = "attention layers" if model.config.is_attention(i) else "MinGRU layers"
        _wrap(layer, "step", kind, acc, phase, undo)
    _wrap(model.model, "adapter", "adapter", acc, phase, undo)
    _wrap(model, "lm_head", "output projection (128k)", acc, phase, undo)
    _wrap(sampling, "next_token", "sampling", acc, phase, undo)
    tcls = type(g.tensor([1]))
    orig_tolist = tcls.tolist

    def tolist(self):
        t = time.perf_counter()
        try:
            return orig_tolist(self)
        finally:
            acc[phase[0]]["read-back"] += time.perf_counter() - t
            acc[phase[0]]["read-back #"] += 1
    tcls.tolist = tolist
    undo.append(lambda: setattr(tcls, "tolist", orig_tolist))

    class Phases(Steps):
        def put(self, x):
            super().put(x)
            phase[0] = "prefill" if len(self.t) == 1 else "steps"

        def end(self):                                   # the rows' read-back after the loop is not a step's
            phase[0] = "-"

    steps_s, n_steps = 0.0, 0
    try:
        for r in range(reps):
            st = Phases()
            trunk.generate("talk", [ids], n_new, temperature=0.7, seed=200 + r, streamer=st)
            phase[0] = "-"
            steps_s += st.t[-1] - st.t[1]
            n_steps += len(st.t) - 2
    finally:
        for u in reversed(undo):
            u()
    per = {k: round(1000 * v / n_steps, 3) for k, v in acc["steps"].items() if not k.endswith("#")}
    calls = {k[:-2]: round(v / n_steps, 2) for k, v in acc["steps"].items() if k.endswith("#")}
    parts = sum(per.values())
    step_ms = 1000 * steps_s / n_steps
    return {"steps": n_steps, "step_ms": round(step_ms, 2), "parts_ms": per, "calls_per_step": calls,
            "parts_sum_ms": round(parts, 2), "python and the rest ms": round(step_ms - parts, 2),
            "prefill_ms": {k: round(1000 * v / reps, 2) for k, v in acc["prefill"].items() if not k.endswith("#")}}
