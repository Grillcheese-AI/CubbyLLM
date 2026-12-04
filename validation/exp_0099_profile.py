"""exp_0099_profile -- order 0099, Part A: where a decode step's time goes, from grilly2's profiler (nothing changed).

The talk seat alone (the base export and the talk adapter, ``Cubby450mTrunk``; no brain), on the warm prompt,
sampled as served (temperature 0.7, top-k 40), ``</s>`` suppressed so every decode is ``--new`` steps. For 1, 2, 3
and 4 rows:
- **timed:** ``--reps`` decodes without the profiler, a step's time from grilly2's streamer (as 0092's read);
- **profiled:** one decode with ``grilly.profiler`` on, every part of the model labelled (MinGRU, CubbyAttention,
  CubbyMLP, CubbyAdapter, CubbyRouter, CubbyMemory, the embedding, the head; the rest of the generation loop, its
  sampling among it, is "loop"). A step is the commands between two downloads of the drawn ids; the first is the
  prefill and is reported apart. Per step: each part's dispatches, the host's time recording them and the card's
  time running them; the submits' hand-over and wait; the download's host time; and per shader the card's time.
Then the greedy one-row decode with and without the shortlist head (``CB_HEAD_SHORTLIST``, order 0068; 0071's 22 ms
a token was read on it), timed.

Needs grilly2 with ``grilly.profiler`` (0099's branch) first on the path:

  PYTHONPATH=<the grilly2 branch>/python <grilly2's python> validation/exp_0099_profile.py

Writes ``validation/logs/exp_0099_profile_<date>.json`` (numbers only).

Wired: STANDALONE (order 0099, Part A).
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import datetime
import json
import os
import pathlib
import statistics
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
PARTS = ("MinGRU", "CubbyAttention", "CubbyMLP", "CubbyAdapter", "CubbyRouter", "CubbyMemory", "CubbyLayer")


class Steps:
    def __init__(self):
        self.t = []

    def put(self, _x):
        self.t.append(time.perf_counter())

    def end(self):
        pass


def trunk_of(models: str):
    from cubbyllm.emit.seats_450m import Cubby450mTrunk
    base = f"{models}/base450m_cont/grilly"
    t = Cubby450mTrunk(base, os.path.join(base, "tokenizer.json"), {"talk": f"{models}/base450m_cont/talk_v3a"})
    t.use("talk")
    return t


@contextlib.contextmanager
def labelled(model):
    """Each part's ``forward`` and ``step`` inside ``record_function(<part>)``; the head as "lm_head", the embedding
    as "embed"."""
    from grilly import profiler
    patched = []
    for name, mod in model.named_modules():
        label = ("lm_head" if name == "lm_head" else "embed" if name.endswith("embed_tokens")
                 else type(mod).__name__ if type(mod).__name__ in PARTS else None)
        if not label:
            continue
        for meth in ("forward", "step"):                 # a decode step calls a layer's ``step``, not its ``forward``
            if not hasattr(mod, meth) or meth in vars(mod):
                continue

            def wrapped(*a, _f=getattr(mod, meth), _l=label, **k):
                with profiler.record_function(_l):
                    return _f(*a, **k)
            setattr(mod, meth, wrapped)
            patched.append((mod, meth))
    try:
        with profiler.record_function("loop"):
            yield
    finally:
        for mod, meth in patched:
            delattr(mod, meth)


def decode(trunk, ids, rows, n_new, seed, temperature=0.7, streamer=None, suppress=True):
    from cubbyllm.ops import grilly_seats as ops
    hook = {"logits_processor": [ops.suppress_processor([trunk.eos])]} if suppress else {}
    if streamer is not None:
        hook["streamer"] = streamer
    return ops.generate(trunk._model, [ids] * rows, n_new, trunk.eos, temperature=temperature, seed=seed,
                        g=trunk._grilly, **hook)


def timed(trunk, ids, rows, n_new, reps, **kw) -> dict:
    runs = []
    for r in range(reps):
        st = Steps()
        decode(trunk, ids, rows, n_new, 100 + r, streamer=st, **kw)
        runs.append({"prefill_s": st.t[1] - st.t[0], "step_ms": 1000 * (st.t[-1] - st.t[1]) / max(1, len(st.t) - 2)})
    return {"step_ms_median": round(statistics.median(x["step_ms"] for x in runs), 2),
            "prefill_s_median": round(statistics.median(x["prefill_s"] for x in runs), 4)}


def split_steps(events: list) -> list:
    """The events cut after each run of downloads (a step reads the drawn ids and a flag back, one after the
    other): [prefill, step 1, step 2, ...]."""
    out, cur = [], []
    for i, e in enumerate(events):
        cur.append(e)
        nxt = events[i + 1] if i + 1 < len(events) else None
        if e.kind == "download" and (nxt is None or nxt.kind != "download"):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def summarize(steps: list) -> dict:
    """Per step, the median over steps: each label's dispatches, record and card ms; the submits, the download."""
    labs = sorted({e.label for s in steps for e in s})
    per = collections.defaultdict(list)
    for s in steps:
        rec = [e for e in s if e.kind in ("dispatch", "copy", "fill", "upload")]
        per["dispatches"].append(sum(e.kind == "dispatch" for e in rec))
        per["record_ms"].append(sum(e.host_ns for e in rec) / 1e6)
        per["gpu_ms"].append(sum(e.gpu_ns or 0 for e in rec) / 1e6)
        sub = [e for e in s if e.kind == "submit"]
        per["submits"].append(len(sub))
        per["submit_ms"].append(sum(e.host_ns for e in sub) / 1e6)
        per["wait_ms"].append(sum(e.wait_ns for e in sub) / 1e6)
        dl = [e for e in s if e.kind == "download"]
        per["download_ms"].append(sum(e.host_ns for e in dl) / 1e6)
        per["span_ms"].append((s[-1].t_ns + s[-1].host_ns - s[0].t_ns) / 1e6)
        per["host_rest_ms"].append(per["span_ms"][-1] - per["wait_ms"][-1] - per["submit_ms"][-1] - per["download_ms"][-1])
        for lab in labs:
            le = [e for e in rec if e.label == lab]
            per[f"{lab or '-'}|dispatches"].append(sum(e.kind == "dispatch" for e in le))
            per[f"{lab or '-'}|record_ms"].append(sum(e.host_ns for e in le) / 1e6)
            per[f"{lab or '-'}|gpu_ms"].append(sum(e.gpu_ns or 0 for e in le) / 1e6)
    return {k: round(statistics.median(v), 4) for k, v in per.items()}


def shaders(steps: list) -> dict:
    acc = collections.defaultdict(lambda: [0, 0.0, 0.0])
    for s in steps:
        for e in s:
            if e.kind == "dispatch":
                a = acc[f"{e.label or '-'}|{e.name}"]
                a[0] += 1
                a[1] += (e.gpu_ns or 0) / 1e6
                a[2] += e.host_ns / 1e6
    n = max(1, len(steps))
    rows = {k: {"dispatches_a_step": round(v[0] / n, 2), "gpu_ms_a_step": round(v[1] / n, 4),
                "record_ms_a_step": round(v[2] / n, 4)} for k, v in acc.items()}
    return dict(sorted(rows.items(), key=lambda kv: -kv[1]["gpu_ms_a_step"])[:40])


def profiled(trunk, ids, rows, n_new) -> dict:
    from grilly import profiler
    with profiler.profile() as prof, labelled(trunk._model):
        decode(trunk, ids, rows, n_new, 7)
    steps = split_steps(prof.events)
    body = steps[1:-1] if len(steps) > 2 else steps          # the prefill apart, and a trailing partial
    return {"gpu_timestamps": prof.gpu, "untimed": prof.untimed, "events": len(prof.events), "steps": len(body),
            "prefill": summarize(steps[:1]), "step": summarize(body), "shaders": shaders(body),
            "regions_host_ms": {k: {"calls": v.calls, "ms": round(v.host_ns / 1e6, 3)} for k, v in prof.regions.items()}}


def bare(trunk, ids, a) -> dict:
    """The base export alone, no adapter wrapped (0071's setup: greedy, batch 1), timed and profiled, beside the
    talk seat's greedy one-row step; then the talk seat's step on 0071's 32-token prompt length."""
    from cubbyllm.ops import grilly_seats as ops
    trunk._model, talk = ops.load_export(trunk.export_dir)[0], trunk._model
    try:
        out = {"timed": timed(trunk, ids, 1, a.new, a.reps, temperature=0.0, suppress=False)}
        out["profiled"] = profiled(trunk, ids, 1, a.new)["step"]
        out["timed_32_prompt"] = timed(trunk, ids[:32], 1, a.new, a.reps, temperature=0.0, suppress=False)
    finally:
        trunk._model = talk
    out["talk_timed_32_prompt"] = timed(trunk, ids[:32], 1, a.new, a.reps, temperature=0.0, suppress=False)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="1,2,3,4")
    ap.add_argument("--new", type=int, default=64)
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--out", default=None)
    ap.add_argument("--bare", action="store_true", help="also the base without the adapter (question 4)")
    a = ap.parse_args()
    import grilly
    from cubby_serve import warm
    from cubbyllm.emit.talk import talk_prompt
    from cubbyllm.local_paths import expand
    trunk = trunk_of(expand("$CUBBY_MODELS"))
    ids = trunk.tokenizer.encode(talk_prompt(warm.TALK_PROMPT, dict(warm.TALK_CONTEXT))).ids
    decode(trunk, ids, 1, 8, 1)                               # pipelines built, buffers pooled
    rep = {"order": "0099", "part": "A", "date": datetime.date.today().isoformat(), "prompt_tokens": len(ids),
           "new": a.new, "grilly": str(pathlib.Path(grilly.__file__).parent.parent.name), "rows": {}}
    for b in [int(x) for x in a.rows.split(",")]:
        decode(trunk, ids, b, 8, 2)
        rep["rows"][str(b)] = {"timed": timed(trunk, ids, b, a.new, a.reps), "profiled": profiled(trunk, ids, b, a.new)}
        print(b, json.dumps(rep["rows"][str(b)]["timed"]), json.dumps(rep["rows"][str(b)]["profiled"]["step"]), flush=True)
    greedy = {"full head": timed(trunk, ids, 1, a.new, a.reps, temperature=0.0, suppress=False)}
    from cubbyllm.ops import grilly_seats as ops
    from cubbyllm.emit.seats_450m import route_index
    os.environ["CB_HEAD_SHORTLIST"] = "1"
    index = route_index(trunk.export_dir)
    if index:
        trunk.route = ops.attach_route(trunk._model, index)
        greedy["shortlist head"] = timed(trunk, ids, 1, a.new, a.reps, temperature=0.0, suppress=False)
    else:
        greedy["shortlist head"] = "no route index for this export"
    rep["greedy_one_row"] = greedy
    if a.bare:                                                # question 4: 0071's 22 ms was the base alone
        rep["bare_base"] = bare(trunk, ids, a)
        print(json.dumps(rep["bare_base"]), flush=True)
    print(json.dumps(greedy), flush=True)
    path = pathlib.Path(a.out or LOGS / f"exp_0099_profile_{rep['date']}.json")
    path.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print("->", path)


if __name__ == "__main__":
    main()
