"""Order 0121: TinyGSM's programs as constraint rows, converted by rule (`cubbyllm.reasoning.constraints`).

Each row is one of 0078's kept TinyGSM programs (`$CUBBY_DATA/tinygsm_0078_nop6/tinygsm_s<k>.jsonl`: MIT, the five
filters, every program already run whole in the VM), put in slot form (`emitter_data.slot_record` with the arithmetic
world, so a unit fact the question implies is the host's ``$K`` slot, as GSM8K's rows and 0078's read have it) and
converted by
rule (`constraints.from_program`: one equation a block, the returned register asked). **Every row is solved by 0119's
Z3 helper (its sandboxed worker) and certified by the VM** (every equation holds in the VM's integers, the set shown
unique); a row whose certified answer differs from the program's gold is dropped and counted, as is every row the
chain refuses, with its cause and the first ids. One document a problem: the question with its slots after
``Question:``, then ``Constraints:``, then what the emitter writes (`constraints.render`).

The eval questions stay out twice: 0078's filter dropped them at conversion, and every record is checked again against
the same 10-word runs (`tinygsm_all.eval_banned`: v12e val = GSM8K dev, the program-first 236, GSM8K test and dev).
A tail of whole problems is ``val`` (SHA-256 of ``0121:<id>`` starts ``00``), for the trainer's own loss read.

    python validation/builders/constraints_0121.py --parts 0 --out <$CUBBY_DATA/constraints_0121.jsonl> \\
        [--limit N] [--workers 5] [--log validation/logs/constraints_0121_<date>.json]

Wired: STANDALONE (order 0121's data build).
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import pathlib
import sys
import time
from collections import Counter
from fractions import Fraction
from multiprocessing import Pool

ROOT = pathlib.Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "validation", ROOT / "validation" / "sft"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

__wiring__ = "STANDALONE"

_W: dict = {}


def values(spans: list[dict]) -> dict:
    """slot id (no ``$``) -> the number the host fills it with."""
    from cubbyllm.reasoning.slots import num_value
    return {s["id"][1:]: num_value(s["value"] if s.get("value") is not None else s["text"]) for s in spans}


def prompt_of(slot_prompt: str) -> str | None:
    """`slot_record`'s ``Question: ... Program:`` frame -> ``Question: ... Constraints:``."""
    from cubbyllm.reasoning.constraints import TAIL
    from cubbyllm.reasoning.step_loop import PROMPT_TAIL
    return slot_prompt[: -len(PROMPT_TAIL)] + TAIL if slot_prompt.endswith(PROMPT_TAIL) else None


def convert(rec: dict, helper, vm) -> tuple[dict | None, str]:
    """One kept record -> (its row, "kept") or (None, why it was dropped)."""
    from emitter_data import slot_record
    from cubbyllm.reasoning import constraints as K
    from cubbyllm.reasoning.arith_world import ArithmeticWorld
    s = slot_record(rec, world=ArithmeticWorld())
    if s is None:
        return None, "not slotted"
    form, prompt = K.from_program(s["program"]), prompt_of(s["prompt"])
    if form is None or prompt is None:
        return None, "no form"
    filled = K.fill(form, values(s["spans"]))
    if filled is None:
        return None, "a slot the host cannot fill"
    got = helper.propose(K.ROUTE + filled)
    if not got.get("ok"):
        return None, f"Z3: {str(got.get('why'))[:60]}"
    if not got.get("sat"):
        return None, "Z3: no solution"
    sys_, asked = K.system(filled)
    v, how = K.certify(vm, sys_, got["model"], asked)
    if v is None:
        return None, f"VM: {how.split(':')[0]}"
    if v != rec["gold"]:
        g = float(rec["gold"])
        close = abs(float(Fraction(got["model"][asked])) - g) <= 1e-6 * max(1.0, abs(g))
        return None, "the VM's answer differs from the program's" + (": a float's rounding in its gold" if close else "")
    split = "val" if hashlib.sha256(f"0121:{rec['id']}".encode()).hexdigest().startswith("00") else "train"
    return {"id": rec["id"], "task": "constraints", "subtype": f"unknowns={len(form.unknowns)}", "split": split,
            "source": "tinygsm", "prompt": prompt, "program": K.render(form), "gold": rec["gold"],
            "question": rec["prompt"], "spans": s["spans"], "constants_left": s["stats"].get("constants_left", 0),
            "unique": how}, "kept"


def _init():
    from cubbyllm.bridges import cubelang_client as cc
    from cubbyllm.reasoning.math_helper import MathHelper
    from cubbyllm.reasoning.math_turn import session_vm
    _W["session"] = cc.CubelangSession()
    _W["vm"], _W["helper"] = session_vm(_W["session"]), MathHelper()


def _one(line: str):
    rec = json.loads(line)
    if _W["ban"] and _W["shingles"](rec["prompt"]) & _W["ban"]:
        return rec["id"], None, "overlaps an eval question"
    try:
        row, why = convert(rec, _W["helper"], _W["vm"])
    except Exception as e:                                 # noqa: BLE001 -- a crash is a drop, counted
        row, why = None, f"error: {type(e).__name__}"
    return rec["id"], row, why


def _init_with(ban):
    from validation.sft.import_tinygsm import shingles
    _W["ban"], _W["shingles"] = ban, shingles
    _init()


def lines(paths: list[str], limit: int):
    n = 0
    for p in paths:
        for line in open(p, encoding="utf-8"):
            if limit and n >= limit:
                return
            n += 1
            yield line


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--parts", type=int, nargs="+", default=[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--src", default="", help="0078's folder (default $CUBBY_DATA/tinygsm_0078_nop6)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=5, help="processes, each with its VM session and Z3 worker")
    ap.add_argument("--log", default="")
    a = ap.parse_args(argv)
    from cubbyllm import local_paths
    from cubbyllm.bridges import vm_identity
    from tinygsm_all import eval_banned
    data = local_paths.value("CUBBY_DATA") or str(ROOT / "standin" / "data" / "out")
    datasets = local_paths.value("CUBBY_DATASETS") or "."
    src = pathlib.Path(a.src or os.path.join(data, "tinygsm_0078_nop6"))
    paths = [str(src / f"tinygsm_s{k}.jsonl") for k in a.parts]
    ban, eval_counts = eval_banned(data, datasets)
    n, first, t0 = Counter(), {}, time.time()
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    with open(out, "w", encoding="utf-8", newline="\n") as fh, Pool(a.workers, initializer=_init_with, initargs=(ban,)) as pool:
        for rid, row, why in pool.imap(_one, lines(paths, a.limit), chunksize=64):
            n["read"] += 1
            n[why] += 1
            if row is None:
                first.setdefault(why, [])
                if len(first[why]) < 5:
                    first[why].append(rid)
                continue
            n[f"split={row['split']}"] += 1
            n[row["subtype"]] += 1
            n["with a written constant" if row["constants_left"] else "every number a slot"] += 1
            n[f"unique: {'defined in order' if row['unique'] == 'defined in order' else 'determinant'}"] += 1
            line = json.dumps(row, ensure_ascii=False) + "\n"
            h.update(line.encode("utf-8"))
            fh.write(line)
    meta = {"order": "0121", "date": _dt.date.today().isoformat(), "parts": a.parts, "counts": dict(sorted(n.items())),
            "dropped_first_ids": first, "eval_questions": eval_counts, "vm": vm_identity.identity(),
            "out_sha256": h.hexdigest(), "workers": a.workers, "wall_s": round(time.time() - t0, 1),
            "license": "MIT (TinyGSM, arXiv 2312.09241)"}
    try:
        import z3
        meta["z3"] = z3.get_version_string()
    except ImportError:
        meta["z3"] = None
    log = a.log or str(ROOT / "validation" / "logs" / f"constraints_0121_{meta['date']}.json")
    pathlib.Path(log).write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(meta["counts"]), meta["wall_s"], "s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
