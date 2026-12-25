"""kit_0146_qfhrr -- the rented session's 0146 phase (``qfhrr``), after the pair: the plan's ``qfhrr_0146`` block
(approved by Cowork 2026-12-25 with four changes; the order's "Amended 2026-12-25").

- **The steps,** decided once and kept by a restarted box: the trainer's bench at the block's shape (as the pair's),
  then ``CB_STEPS`` = the block's minutes a run at the bench's rate, and the bench's micro. Every run takes them, so
  every arm reads the same tokens a seed. A run on the pair's tied trunk (a ``shape`` of its own) takes the pair's
  micro instead.
- **The runs,** one at a time in the block's order, each skipped when its final is there (a rerun resumes).
  - The placeholders resolve on the box: ``<X's final checkpoint>`` is run X's final file; ``<the pair's tied arm's
    final checkpoint>`` is the tied arm's; ``<lambda_u>`` is arm U's λ; the targets are the inputs' copy of item 3.
  - A run marked ``read_only`` trains nothing: its checkpoint is read.
- **Arm U's λ:** the better of 0.1 and 0.3 by the mean of the two seeds' block agreement on dev (the reads of
  ``q_p01_s*`` and ``q_p03_s*``); a tie, or a missing read, takes 0.3, and the state says which.
- **The block's time:** past the block's hours (from its first run), arm U's seed 1 is dropped first, then its
  seed 0. The state lists what was dropped, so the report says so.
- **The reads,** after each run, on its final checkpoint: ``read_0146.py`` on dev and on held-out (the same
  mentions every run) and ``read_0146_bpc.py``. Each read's seconds are kept, and the outputs go to the remote.
- **Whose seen a read takes** (Cowork 2026-12-25, 07:13; ``source``): a run that trains a head, its own count (in its
  checkpoint); a run with ``seen_from``, that run's; a control, its seed's first run that trains a head at the block's
  shape. A read waits for its source's final, so a control is read after that run. A read whose source never trained
  takes the build's seen, and the state lists it (``seen_fallback``).
- **The seen's hash** (the read's ``seen.sha``) is kept a run. Two runs of one seed at one shape draw the same windows,
  so their hashes should agree; when they don't, the kit says so and the state lists them (``seen_differs``).
- **Skipped,** in words, when the plan has no block or the inputs have no item 3.

Wired: WIRED (``kit_0144.py``).
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

import pod_phases as P
from pod_remote import write_state

__wiring__ = "WIRED"
TIE = 0.3


def final(ctx, name: str) -> str:
    return os.path.join(ctx.run_dir(name), f"k0144_{name}_final.pt")


def resolve(ctx, value: str, q: dict) -> str:
    if value == "<lambda_u>":
        return str(q["lambda_u"]["value"])
    if value == "<the box's copy of item 3's folder>":
        return ctx.path("qfhrr_targets")
    if value == "<the pair's tied arm's final checkpoint>":
        return final(ctx, "tied")
    m = re.fullmatch(r"<(\w+)'s final checkpoint>", value)
    return final(ctx, m.group(1)) if m else value


def settings(ctx, spec: dict) -> dict:
    import kit_0144_train as KT
    fixed = {k: resolve(ctx, v, {}) for k, v in spec["fixed"].items()}
    b = P.bench_arm(ctx, "q_bench", KT.env_for(ctx, "q_bench", spec["shape"], fixed))
    tps = int(spec["fixed"]["CB_TOKENS_PER_STEP"])
    steps = int(spec.get("steps_fixed") or max(int(spec["minutes_each"] * 60 * b["tok_s"] / tps), 1))
    return {"CB_STEPS": str(steps), "CB_MICRO": str(b["micro"]), "tok_s": b["tok_s"], "tokens_each": steps * tps,
            "decided": time.strftime("%F %T")}


def lambda_u(ctx) -> dict:
    """Arm U's λ from the dev reads: the mean of the two seeds' block agreement on the line's mentions."""
    means = {}
    for lam, tag in ((0.1, "p01"), (0.3, "p03")):
        vals = []
        for s in (0, 1):
            try:
                r = json.load(open(os.path.join(ctx.run_dir(f"q_{tag}_s{s}"), "read_dev.json"), encoding="utf-8"))
                vals.append(float(r["by_group"]["line/all"]["block_agreement"]))
            except (OSError, ValueError, KeyError, TypeError):
                pass
        means[str(lam)] = round(sum(vals) / len(vals), 4) if len(vals) == 2 else None
    a, b = means["0.1"], means["0.3"]
    value = TIE if a is None or b is None or a == b else (0.1 if a > b else 0.3)
    why = "a read is missing: the tie's 0.3" if a is None or b is None else "a tie: 0.3" if a == b else "the better"
    return {"value": value, "dev_block_agreement": means, "why": why}


def source(spec: dict, run: dict) -> str | None:
    """Whose count a run's read takes: None for its own (a run that trains a head), else a run's name."""
    head = lambda r: bool((r.get("env") or {}).get("CB_QFHRR_HEAD")) and not r.get("read_only")  # noqa: E731
    if run.get("seen_from"):
        return run["seen_from"]
    if head(run):
        return None
    return next((r["name"] for r in spec["runs"] if head(r) and not r.get("shape")
                 and r.get("seed", 0) == run.get("seed", 0)), None)


def reads(ctx, spec: dict, name: str, ckpt: str, env: dict, seen_from: str | None = None) -> dict:
    """The run's three reads into its folder, each kept once made; their seconds; the outputs to the remote."""
    folder, corpus = ctx.run_dir(name), ctx.path("corpus")
    tail = json.load(open(os.path.join(corpus, "_holdout.json"), encoding="utf-8"))["entities"]
    rd = spec.get("read_args") or {}
    jobs = {f"read_{s}.json": ["validation/read_0146.py", "--targets", ctx.path("qfhrr_targets"),
                                "--shard", os.path.join(corpus, "entities.u32"), "--tail", str(tail), "--split", s,
                                "--max", str(rd.get("max", 20000)), "--max-shared", str(rd.get("max_shared", 1000)),
                                "--max-unseen", str(rd.get("max_unseen", 1000)), "--seq", str(rd.get("seq", 2048)),
                                *(["--seen-from", seen_from] if seen_from else [])]
            for s in ("dev", "held")}
    jobs["bpc.json"] = ["validation/read_0146_bpc.py", "--corpus", corpus, "--seq", str(rd.get("seq", 2048))] + (
        ["--tokenizer", ctx.path("tokenizer")] if ctx.manifest["named"].get("tokenizer") else [])
    took = {}
    for out, cmd in jobs.items():
        path = os.path.join(folder, out)
        if not os.path.exists(path):
            t = time.time()
            P.run(ctx, [sys.executable, "-u", cmd[0], "--ckpt", ckpt, "--out", path, *cmd[1:]], env,
                  f"{name}_{out[:-5]}.log", check=False)
            took[out] = round(time.time() - t, 1)
        if os.path.exists(path):
            ctx.remote.put(path, f"runs/{name}/{out}")
    return took


def qfhrr(ctx) -> bool:
    import kit_0144_train as KT
    spec = ctx.plan.get("qfhrr_0146")
    if not spec or "qfhrr_targets" not in ctx.manifest["named"]:
        P.say(ctx, "qfhrr: " + ("the plan has no qfhrr_0146 block" if not spec else
                                "the inputs carry no item 3 folder (qfhrr_targets)") + "; 0146's block is skipped")
        ctx.state["qfhrr"] = {"skipped": True}
        return True
    q = ctx.state.setdefault("qfhrr", {})
    if "settings" not in q:
        q["settings"] = settings(ctx, spec)
        P.say(ctx, f"qfhrr: {q['settings']['CB_STEPS']} steps a run at micro {q['settings']['CB_MICRO']} "
                   f"({q['settings']['tokens_each'] / 1e6:.0f}M tokens a run at {q['settings']['tok_s']:,.0f} tok/s)")
    q.setdefault("start", time.time())
    write_state(ctx.remote, ctx.work, ctx.state)
    end, per = q["start"] + float(spec["hours"]) * 3600, float(spec["minutes_each"]) * 60
    done, dropped, secs = q.setdefault("done", []), q.setdefault("dropped", []), q.setdefault("read_s", {})
    trained = q.setdefault("trained", [])
    for i, run in enumerate(spec["runs"]):
        name = run["name"]
        if name in trained or name in done or name in dropped:
            continue
        if name.startswith("q_u_"):
            if "lambda_u" not in q:
                q["lambda_u"] = lambda_u(ctx)
                P.say(ctx, f"qfhrr: arm U's lambda {q['lambda_u']['value']} ({q['lambda_u']['why']}: "
                           f"{q['lambda_u']['dev_block_agreement']})")
            left = [r["name"] for r in spec["runs"][i:] if r["name"].startswith("q_u_") and r["name"] not in done]
            while left and time.time() + per * len(left) > end:
                dropped.append(left.pop())                   # seed 1 first, then seed 0
                P.say(ctx, f"qfhrr: past the block's {spec['hours']} h, {dropped[-1]} is dropped")
            if name in dropped:
                write_state(ctx.remote, ctx.work, ctx.state)
                continue
        ctx.state["arm"] = name
        write_state(ctx.remote, ctx.work, ctx.state)
        if not run.get("read_only") and not KT.train_one(ctx, name, run_env(ctx, spec, run, q)):
            return False
        trained.append(name)
        if not read_waiting(ctx, spec, q, last=False):
            return False
        ctx.clock.tick()
        write_state(ctx.remote, ctx.work, ctx.state)
    ok = read_waiting(ctx, spec, q, last=True)
    write_state(ctx.remote, ctx.work, ctx.state)
    return ok


def run_env(ctx, spec: dict, run: dict, q: dict) -> dict:
    import kit_0144_train as KT
    shape = run.get("shape") or spec["shape"]
    micro = (ctx.state.get("pair") or {}).get("settings", {}).get("CB_MICRO") if run.get("shape") else None
    extra = {**spec["fixed"], "CB_STEPS": q["settings"]["CB_STEPS"], "CB_MICRO": micro or q["settings"]["CB_MICRO"],
             "CB_SEED": str(run.get("seed", 0)), **run.get("env", {}),
             "CB_WALL_H": f"{max(ctx.clock.left_h(), 0.01):.4f}"}
    return KT.env_for(ctx, run["name"], shape, {k: resolve(ctx, v, q) for k, v in extra.items()})


def read_waiting(ctx, spec: dict, q: dict, last: bool) -> bool:
    """Read each trained run whose source has trained; at the block's end (``last``), the rest by the build's seen."""
    done, secs = q["done"], q["read_s"]
    for run in spec["runs"]:
        name, src = run["name"], source(spec, run)
        if name not in q["trained"] or name in done or (src and src not in q["trained"] and not last):
            continue
        ckpt = resolve(ctx, run["read_only"], q) if run.get("read_only") else final(ctx, name)
        if not os.path.exists(ckpt):
            P.say(ctx, f"qfhrr: {name} has no checkpoint to read ({os.path.basename(ckpt)})")
            return False
        if src and src not in q["trained"]:
            q.setdefault("seen_fallback", []).append(name)
            P.say(ctx, f"qfhrr: {name}'s seen source {src} never trained; it is read by the build's seen")
            src = None
        secs[name] = reads(ctx, spec, name, ckpt, run_env(ctx, spec, run, q), final(ctx, src) if src else None)
        done.append(name)
        check_seen(ctx, spec, q, run)
    return True


def check_seen(ctx, spec: dict, q: dict, run: dict) -> None:
    """The run's seen hash, and a note when it differs from another run's of its seed and shape."""
    try:
        got = json.load(open(os.path.join(ctx.run_dir(run["name"]), "read_dev.json"), encoding="utf-8"))["seen"]
    except (OSError, ValueError, KeyError, TypeError):
        return
    hashes = q.setdefault("seen_sha", {})
    hashes[run["name"]] = got.get("sha")
    if source(spec, run) is not None:                # another run's count: equal to it by construction
        return
    group = lambda r: (r.get("seed", 0), json.dumps(r.get("shape") or {}, sort_keys=True))  # noqa: E731
    by = {r["name"]: r for r in spec["runs"]}
    for other, sha in hashes.items():
        if (other != run["name"] and source(spec, by[other]) is None and group(by[other]) == group(run)
                and sha != hashes[run["name"]]):
            q.setdefault("seen_differs", []).append([other, run["name"]])
            P.say(ctx, f"qfhrr: {run['name']}'s seen ({hashes[run['name']]}) differs from {other}'s ({sha})")


def smoke_block() -> dict:
    """The block at the smoke's tiny shape: one seed's control (read by arm C's count), arm C, arm F on it, a read-only
    read of the pair's tied arm (by arm F's count), and arm U (its λ from missing reads: the tie's)."""
    c = {"CB_QFHRR_HEAD": "C", "CB_QFHRR_LAMBDA": "0.3"}
    return {"hours": 1.0, "minutes_each": 0.1, "steps_fixed": 6, "shape": {},
            "fixed": {"CB_S": "16", "CB_TOKENS_PER_STEP": "64", "CB_COMPILE": "0",
                      "CB_QFHRR_TARGETS": "<the box's copy of item 3's folder>"},
            "read_args": {"max": 40, "seq": 16},
            "runs": [{"name": "q_ctl_s0", "seed": 0, "env": {}}, {"name": "q_c03_s0", "seed": 0, "env": c},
                     {"name": "q_fc_s0", "seed": 0, "env": {**c, "CB_QFHRR_FREEZE": "1",
                                                            "CB_INIT_FROM": "<q_ctl_s0's final checkpoint>"}},
                     {"name": "q_read_tied", "read_only": "<the pair's tied arm's final checkpoint>",
                      "seen_from": "q_fc_s0"},
                     {"name": "q_u_s0", "seed": 0, "env": {"CB_QFHRR_HEAD": "P", "CB_QFHRR_LAMBDA": "<lambda_u>",
                                                           "CB_QFHRR_UNIF": "0.05"}}]}


def smoke_targets(folder: str, n_tokens: int, tail: int) -> None:
    """Item 3's files for the smoke's entities shard: a mention every 7 tokens, the tail's split dev and held-out, with
    arm B's two (a fact mention's property of four, and its subject)."""
    import numpy as np
    from cubbyllm.model.heads.qfhrr_codes import entity_bins
    os.makedirs(folder, exist_ok=True)
    rng = np.random.default_rng(146)
    pos = np.arange(3, n_tokens - 2, 7, dtype=np.uint32)
    held = pos >= n_tokens - tail
    split = np.where(held, 1 + (np.arange(len(pos)) % 2), 0).astype(np.uint8)
    arrays = {"pos.u32": pos, "item.i32": rng.integers(0, 50, len(pos)).astype(np.int32),
              "kind.u8": rng.integers(0, 6, len(pos)).astype(np.uint8), "len.u8": np.ones(len(pos), np.uint8),
              "split.u8": split, "shared.u8": np.zeros(len(pos), np.uint8)}
    arrays["prop.u8"] = np.where(arrays["kind.u8"] >= 4, rng.integers(0, 4, len(pos)), 255).astype(np.uint8)
    arrays["subj.i32"] = rng.integers(0, 50, len(pos)).astype(np.int32)
    for name, a in arrays.items():
        a.tofile(os.path.join(folder, f"entities.qfhrr.{name}"))
    np.stack([entity_bins(f"Q{i}") for i in range(50)]).tofile(os.path.join(folder, "pool.codes.u8"))
    np.ones(50, np.uint8).tofile(os.path.join(folder, "pool.seen.u8"))
    json.dump({"date": "smoke", "pool": 50, "kept": int(len(pos)), "target": "T2", "props": [31, 106, 27, 19]},
              open(os.path.join(folder, "meta.json"), "w", encoding="utf-8"))


__all__ = ["final", "lambda_u", "qfhrr", "reads", "resolve", "settings", "smoke_block", "smoke_targets"]
