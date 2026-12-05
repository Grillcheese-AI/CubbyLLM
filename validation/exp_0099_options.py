"""exp_0099_options -- order 0099, Part B: the step with grilly2's decode options, each alone and together.

The talk seat (the base export and the talk adapter), the warm prompt, sampled as served, ``</s>`` suppressed so every
decode is ``--new`` steps; a step's time from grilly2's streamer, the median of ``--reps`` decodes, at each row count
in ``--rows``. Arms: ``off`` (every option off), each option alone, and ``all``; the arms alternate decode by decode so
a drift on the card falls on every arm alike.

Options (grilly2's ``docs/decode.md``):
- ``shape``: ``linear``'s kernel by rows and shape (``grilly._C.gemv_by_shape``);
- ``graph``: the one-token step captured once and replayed (``generate(graph_steps=True)``);
- ``fused``: each LoRA layer in two launches (``grilly.infer.lora.fused_lora``);
- ``all``: the three through the seam's flag, ``CB_FAST_DECODE=1`` (Part C), the path the brain takes.
A decode's steps include its first two (eager, then recorded), so a replayed arm's median carries them.

Needs grilly2 with the options (0099's branch) first on the path:

  PYTHONPATH=<the grilly2 branch>/python <grilly2's python> validation/exp_0099_options.py

Writes ``validation/logs/exp_0099_options_<date>.json`` (numbers only).

Wired: STANDALONE (order 0099, Part B).
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import statistics
import sys

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"


def options(model) -> dict:
    """{name: setter(on)}, for the options this grilly2 has."""
    import functools
    from grilly import _C
    from grilly.infer import lora
    out = {}
    if hasattr(_C, "gemv_by_shape"):
        out["shape"] = _C.gemv_by_shape
    if getattr(model, "supports_graph_steps", False):
        plain = model.generate

        def graph(on):
            model.generate = functools.partial(plain, graph_steps=True) if on else plain
        out["graph"] = graph
    if hasattr(lora, "fused_lora"):
        out["fused"] = lora.fused_lora
    return out


def set_arm(arm: str, opts: dict) -> None:
    import os
    for name, setter in opts.items():
        setter(arm == name)
    if arm == "all":
        os.environ["CB_FAST_DECODE"] = "1"
    else:
        os.environ.pop("CB_FAST_DECODE", None)


def step_ms(trunk, ids, rows, n_new, seed) -> float:
    from exp_0099_profile import Steps, decode
    st = Steps()
    decode(trunk, ids, rows, n_new, seed, streamer=st)
    return 1000 * (st.t[-1] - st.t[1]) / max(1, len(st.t) - 2)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", default="1,4")
    ap.add_argument("--new", type=int, default=64)
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--arms", default=None, help="comma list; default off, each option, all")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    from cubby_serve import warm
    from cubbyllm.emit.talk import talk_prompt
    from cubbyllm.local_paths import expand
    from exp_0099_profile import decode, trunk_of
    trunk = trunk_of(expand("$CUBBY_MODELS"))
    opts = options(trunk._model)
    arms = a.arms.split(",") if a.arms else ["off", *opts, *(["all"] if len(opts) == 3 else [])]
    ids = trunk.tokenizer.encode(talk_prompt(warm.TALK_PROMPT, dict(warm.TALK_CONTEXT))).ids
    rep = {"order": "0099", "part": "B", "date": datetime.date.today().isoformat(), "new": a.new, "reps": a.reps,
           "prompt_tokens": len(ids), "options": sorted(opts), "rows": {}}
    for rows in [int(x) for x in a.rows.split(",")]:
        for arm in arms:                                   # warm each arm's kernels at this row count
            set_arm(arm, opts)
            decode(trunk, ids, rows, 8, 1)
        times = {arm: [] for arm in arms}
        for r in range(a.reps):
            for arm in arms:
                set_arm(arm, opts)
                times[arm].append(step_ms(trunk, ids, rows, a.new, 100 + r))
        set_arm("off", opts)
        rep["rows"][str(rows)] = {arm: {"step_ms_median": round(statistics.median(t), 2),
                                        "step_ms_min": round(min(t), 2), "step_ms_max": round(max(t), 2)}
                                  for arm, t in times.items()}
        print(rows, json.dumps(rep["rows"][str(rows)]), flush=True)
    path = pathlib.Path(a.out or LOGS / f"exp_0099_options_{rep['date']}.json")
    path.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print("->", path)


if __name__ == "__main__":
    main()
