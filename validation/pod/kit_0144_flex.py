"""The kit's ``flex`` phase, between ``rate`` and ``pair``: flex attention against the reference, on the box's card
(order 0144; Cowork 2026-12-31 06:26, 0161's ruling 11, after the g6e's rate showed the approved shape fits the L40S only
with flex on; Nick: "with flex attention is the way I think"). It runs ``flex_check_0144.py`` once at the rate's first
shape (the approved one) with the plan's base and fixed keys, and records what it wrote in the state (``flex``) and in
``runs/flex.json``.

It is a check, not a gate: it never stops the session. A session whose rate has no flex shape that benched records
why it is skipped; a check that fails or finds no S that fits is recorded as that, and ``pair`` goes on (the pair runs
with ``CB_NO_FLEX=1``, as every plan's base holds it). Done once a session, like any phase.
"""
from __future__ import annotations

import json
import os
import sys

import pod_phases as P
from kit_0144_train import env_for
from pod_remote import write_state

SCRIPT = "validation/pod/flex_check_0144.py"


def flex(ctx) -> None:
    rate = ctx.state.get("rate") or {}
    flexed = [n for n, r in rate.items() if isinstance(r, dict) and "micro" in r and n.endswith("_flex")]
    shapes = (ctx.plan.get("rate") or {}).get("shapes") or {}
    if not flexed or not shapes:
        ctx.state["flex"] = {"skipped": "this session's rate has no flex shape that benched"}
        P.say(ctx, "flex: skipped (no flex shape benched in rate)")
        write_state(ctx.remote, ctx.work, ctx.state)
        return
    first = next(iter(shapes))
    out = os.path.join(ctx.runs, "flex.json")
    env = env_for(ctx, "flex_check", shapes[first])
    env.pop("CB_NO_FLEX", None)                          # the script sets it per pass
    code = P.run(ctx, [sys.executable, "-u", SCRIPT, "--out", out], env, "flex_check.log", check=False)
    rec = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
    rec.update(shape=first, flex_shape=flexed[0], exit=code, card=rec.get("card") or rate.get("card"))
    if code not in (0, 3):
        rec["failed"] = f"flex_check_0144.py exited {code}: logs/flex_check.log says why"
    json.dump(rec, open(out, "w", encoding="utf-8"), indent=1)
    ctx.remote.put(out, "runs/flex.json")
    ctx.state["flex"] = {k: rec.get(k) for k in ("shape", "S", "did_not_fit", "flex_calls", "reference_flex_calls",
                                                 "attn_max_abs", "attn_rel", "attn_worst_layer", "loss_flex",
                                                 "loss_reference", "loss_diff", "finite", "exit", "failed") if k in rec}
    P.say(ctx, f"flex: {json.dumps(ctx.state['flex'])[:400]}")
    write_state(ctx.remote, ctx.work, ctx.state)


__wiring__ = "WIRED"
