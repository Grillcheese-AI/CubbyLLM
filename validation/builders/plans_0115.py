"""Order 0115: TinyGSM's plans as the emitter's own step rows, one shard `plans` for the base's continuation.

Each plan is one of 0078's kept TinyGSM programs (`$CUBBY_DATA/tinygsm_0078_nop6/tinygsm_s<k>.jsonl`: MIT, the five
filters, every program already run whole in the VM), put in slot form and re-cut into step rows exactly as S1's set
was (`build_s1._write_rows`: `emitter_data.slot_record`, then `step_loop.recut`). **Each document is one step row as
the emitter is prompted at serve**: the question with its slots, the `So far:` lines, `Program:` and the block (or the
stop), then `</s>`.

**Every value in a `So far:` line is the VM's:** each step's block is filled from its row's slots, wrapped as the loop
wraps it (`step_loop.wrap_step`), run in one resident VM session (`CubelangSession`), and its value must print as the
row's (`canon`); a plan with any step the VM does not agree with is dropped whole and counted (with the first ids):
a step that does not run (a negative value written back is no literal of the step dialect) or one whose value drifts
from the exact one (a value written back rounded to 10 places, as the loop writes it, carried into a later step).
The stop row needs no run: `recut` keeps a plan only when its last step's value is the gold.

The eval questions stay out twice: 0078's filter (v12e val, the program-first file, GSM8K test and dev) dropped them
at conversion, and this build checks every plan again against the same 10-word runs (`tinygsm_all.eval_banned`).
Written through `shard_0109.write` with the shard `plans`: the held-out tail is whole plans (SHA-256 of
`0109:plans:<plan id>` starts `00`), after the training documents. The tokens are measured: `--share-tokens` (174M,
5% of the continuation's 3.47B) over the training tokens gives the passes.

  python validation/builders/plans_0115.py --parts 0 --out <dir> [--limit N] [--log validation/logs/plans_0115_<date>.json]
  then: python validation/add_shards_0109.py --cache <token_cache_c3> <dir>

Wired: STANDALONE (order 0115's data build).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import pathlib
import sys
import time
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "validation", ROOT / "validation" / "sft"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

__wiring__ = "STANDALONE"

SHARE_TOKENS = 174_000_000          # 5% of the continuation's 3.47B tokens (the order's item 3)


def text(row: dict) -> str:
    """The document: the row's prompt as the seat reads it, then what the seat writes."""
    return row["prompt"] + row["program"]


def step_value(session, row: dict):
    """The VM's value for one step row's block, filled from its slots as the loop fills it; None if it did not run."""
    from cubbyllm.emit.format import answer_fn, shim_isolver
    from cubbyllm.reasoning.slots import SlotTable, Span, num_value
    from cubbyllm.reasoning.step_loop import wrap_step
    spans = [Span(s["id"], s["text"], s["start"], s["end"], s["kind"], s.get("value")) for s in row["spans"]]
    src = shim_isolver(wrap_step(SlotTable(row.get("question") or "", spans).fill(row["program"])))
    try:
        out = session.run(src, fn=answer_fn(src))
    except Exception:                                 # noqa: BLE001 -- a VM stop is a disagreement, counted
        return None
    return num_value(str(out.get("result"))) if out.get("ok") else None


def plan_rows(rec: dict, session, n: Counter, bad: list) -> list[dict] | None:
    """One kept TinyGSM record -> its step rows, every step's value the VM's; None (counted) otherwise."""
    from cubbyllm.reasoning.slots import canon
    from cubbyllm.reasoning.step_loop import recut
    from emitter_data import slot_record
    s = slot_record(rec)
    rows = recut(s) if s else []
    if not rows:
        n["not_slotted" if not s else "not_recut"] += 1
        return None
    for row in rows:
        if row["subtype"].startswith("stop"):
            continue
        v = step_value(session, row)
        n["vm_runs"] += 1
        if v is None or canon(v) != row["gold"]:
            n["vm_disagrees"] += 1
            n["vm_disagrees: did not run" if v is None else "vm_disagrees: another value"] += 1
            if len(bad) < 20:
                bad.append({"id": row["id"], "row": row["gold"], "vm": None if v is None else canon(v)})
            return None
    return rows


def docs(paths: list[str], session, ban: set, n: Counter, bad: list, limit: int = 0):
    """(plan id, document) for every step row of every plan kept, part by part."""
    from validation.sft.import_tinygsm import shingles
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if limit and n["plans_read"] >= limit:
                return
            rec = json.loads(line)
            n["plans_read"] += 1
            if ban and shingles(rec["prompt"]) & ban:
                n["overlaps_an_eval_question"] += 1
                continue
            rows = plan_rows(rec, session, n, bad)
            if rows is None:
                continue
            n["plans"] += 1
            n["step_rows"] += len(rows)
            n[f"steps={len(rows) - 1}"] += 1
            for row in rows:
                yield rec["id"], text(row)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--parts", type=int, nargs="+", default=[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--src", default="", help="0078's folder (default $CUBBY_DATA/tinygsm_0078_nop6)")
    ap.add_argument("--limit", type=int, default=0, help="at most N plans read (0: all)")
    ap.add_argument("--tokenizer", default="")
    ap.add_argument("--share-tokens", type=int, default=SHARE_TOKENS)
    ap.add_argument("--log", default="")
    a = ap.parse_args(argv)
    os.environ.setdefault("RAYON_NUM_THREADS", "6")
    from tokenizers import Tokenizer
    from cubbyllm import local_paths
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.bridges import vm_identity
    from cubbyllm.local_paths import expand
    from tinygsm_all import eval_banned
    from validation.builders.shard_0109 import HELD, write
    data, datasets = local_paths.value("CUBBY_DATA") or str(ROOT / "standin" / "data" / "out"), \
        local_paths.value("CUBBY_DATASETS") or "."
    src = pathlib.Path(a.src or os.path.join(data, "tinygsm_0078_nop6"))
    paths = [str(src / f"tinygsm_s{k}.jsonl") for k in a.parts]
    tk = Tokenizer.from_file(a.tokenizer or expand(r"$CUBBY_MODELS\base450m\grilly\tokenizer.json"))
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ban, eval_counts = eval_banned(data, datasets)
    n, bad, t0 = Counter(), [], time.time()
    shard_n = {"rows": 0, "left_out": 0, "train_docs": 0}
    session = cc.CubelangSession()
    try:
        meta = write("plans", docs(paths, session, ban, n, bad, a.limit), out, 1 << 62, tk, shard_n)
    finally:
        session.close()
    meta.update({"order": "0115", "parts": a.parts, "counts": dict(sorted(n.items())), "vm_disagreements_first": bad,
                 "eval_questions": eval_counts, "vm": vm_identity.identity(),
                 "share_tokens": a.share_tokens, "passes_at_share": round(a.share_tokens / max(meta["train_tokens"], 1), 3),
                 "tokens_per_plan": round((meta["train_tokens"] + meta["held_out_tokens"]) / max(n["plans"], 1), 1),
                 "held_out_rule": f"SHA-256 of 0109:plans:<plan id> starts {HELD} (whole plans)",
                 "wall_s": round(time.time() - t0, 1), "license": "MIT (TinyGSM, arXiv 2312.09241)"})
    (out / "plans_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    log = a.log or str(ROOT / "validation" / "logs" / f"plans_0115_{_dt.date.today().isoformat()}.json")
    pathlib.Path(log).write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: meta[k] for k in ("train_tokens", "held_out_tokens", "passes_at_share", "tokens_per_plan")}),
          json.dumps(meta["counts"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
