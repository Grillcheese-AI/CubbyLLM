"""exp_0120_read -- order 0120's read, on the local card: arms T (today's thalamus), P (one proposed route) and P+R
(proposed, with retries), through the harness the server runs.

``--mixed``: the mixed held set, in Cowork's fixed proportions (2026-12-12): facts 100, talk 100, memory 50, plans 50,
drawn from `route_rows_0120.py`'s held sets (never trained on), each with its gold looked up in its source (gen 3's
answer, WebQuestions' and NQ's answer lists, GSM8K's ``#### n``). Written beside the held sets as ``mixed_0120.jsonl``.

``--route``: the route read, on every held set: the share of turns each arm sends to the set's item (T: the
thalamus's route as a menu item; P: the seat's first proposed item). 0119's helper is on for it, so ``math`` is a
served item to propose.

``--run``: one boot behind the harness (the cubby preset, as 0092's reads boot it; ``CB_THINK=1`` and
``CB_THINK_ADAPTER`` at boot, so the seat is loaded), then each mixed turn under each arm, the arms' order rotating
turn by turn; the conversation is emptied before every turn. One row a turn and arm (untracked).

``--report``: per arm, right / spoken wrong / refused, overall and per item, as Cowork accepted the measures: facts
and plans right when the spoken reply holds the gold (WebQuestions' matcher; a number within 0.01), spoken wrong when
it does not; memory right when the turn kept the statement; talk right when it spoke. Then the order's line (P+R
right at least T's + 5 points, spoken wrong not above T's, median added time at most 300 ms) and its kill (spoken
wrong above T's, or right not above T's), and what the order asks reported: rescues, rejected routes, the proposer's
time.

    <python> validation/exp_0120_read.py --mixed
    <python> validation/exp_0120_read.py --route [--arms T,P]
    <python> validation/exp_0120_read.py --run [--arms T,P,PR] [--limit N]
    <python> validation/exp_0120_read.py --report

Wired: STANDALONE (order 0120).
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import pathlib
import random
import re
import statistics
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

__wiring__ = "STANDALONE"
LOGS = HERE / "logs"
ROWS = LOGS / "_exp_0120_read.rows.jsonl"
ROUTE_ROWS = LOGS / "_exp_0120_route.rows.jsonl"
MIX = {"facts": 100, "talk": 100, "memory": 50, "plans": 50}
ITEMS = ("facts", "plans", "math", "talk", "memory")
ARMS = {"T": {}, "P": {"CB_THINK": "1", "CB_THINK_ROUTES": "1"}, "PR": {"CB_THINK": "1"}}


def held_dir() -> pathlib.Path:
    from cubbyllm.local_paths import expand
    return pathlib.Path(expand("$CUBBY_DATASETS")) / "route_0120"


def golds() -> dict:
    """Held text -> its gold answers (a list), from each source."""
    import pyarrow.parquet as pq
    from cubbyllm.local_paths import data_dir, expand
    out = {}
    for r in map(json.loads, open(data_dir("gen3_free_text.jsonl"), encoding="utf-8")):
        if r["task"] == "plan" and r["split"] == "held":
            out[r["prompt"].split("\n", 1)[0].strip()] = [r["gold"]]
    wq = pathlib.Path(expand("$CUBBY_DATASETS")) / "webquestions"
    for f, col in (("test.parquet", "answers"), ("nq_validation.parquet", "answer")):
        for r in pq.read_table(wq / f, columns=["question", col]).to_pylist():
            v = r[col]
            out[r["question"].strip()] = list(ast.literal_eval(v) if isinstance(v, str) else v)
    for r in map(json.loads, open(pathlib.Path(expand("$CUBBY_DATASETS")) / "gsm8k" / "train.jsonl", encoding="utf-8")):
        if r.get("dev"):
            out[r["question"].strip()] = [r["answer"].rsplit("####", 1)[1].strip().replace(",", "")]
    return out


def mixed(seed: int = 120) -> list[dict]:
    rng, g, rows = random.Random(seed), golds(), []
    for item, n in MIX.items():
        held = [json.loads(x) for x in open(held_dir() / f"held_{item}.jsonl", encoding="utf-8")]
        for r in rng.sample(held, n):
            gold = g.get(r["text"]) if item in ("facts", "plans") else None
            if item in ("facts", "plans") and not gold:
                raise SystemExit(f"no gold for a held {item} turn: {r['text'][:80]}")
            rows.append({"item": item, "source": r["source"], "text": r["text"], "gold": gold})
    rng.shuffle(rows)
    for i, r in enumerate(rows):
        r["i"] = i
    with open(held_dir() / "mixed_0120.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    return rows


def numbers(text: str) -> list[float]:
    return [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*(?:\.\d+)?", text or "")]


def outcome(row: dict) -> str:
    """right / wrong / refused / other for one turn's row (the measures Cowork accepted, 2026-12-12)."""
    from exp_everyday_webq import matches
    if not row.get("reply") or row.get("dont_know"):
        return "refused"
    item, reply = row["item"], row["reply"]
    if item == "facts":
        return "right" if matches(reply, row["gold"]) else "wrong"
    if item == "plans":
        gold = float(row["gold"][0])
        return "right" if any(abs(x - gold) <= 0.01 for x in numbers(reply)) else "wrong"
    if item == "memory":
        return "right" if row.get("kind") == "learn" else "other"
    return "right"


def apply_arm(arm: str) -> None:
    for k in ("CB_THINK", "CB_THINK_ROUTES"):
        os.environ.pop(k, None)
    os.environ.update(ARMS[arm])


def boot_harness(seat: bool = True):
    """One boot behind the harness. ``seat``: CB_THINK=1 at boot, so build.py adds the route role and the wiring hands
    the harness its proposer (the T arm alone needs neither)."""
    from exp_0092_serving import boot
    if seat:
        if not os.environ.get("CB_THINK_ADAPTER"):
            raise SystemExit("CB_THINK_ADAPTER: the route LoRA's folder (the P and P+R arms need the seat)")
        os.environ["CB_THINK"] = "1"
    cache = LOGS / f"_0120_cache_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    import cubby_serve.ledger as ledger                  # the read's own ledger: nothing is written under the data
    ledger.DEFAULT_DB = LOGS / "_0120_ledger.sqlite"     # root, which other sessions share (history, chat store: off)
    brain, boot_s, _ = boot(argparse.Namespace(arm="off", web="off"), cache, extra=("--harness",))
    h = getattr(brain, "harness", None)
    if h is None or (seat and getattr(h, "proposer", None) is None):
        raise SystemExit("the harness or its proposer did not come up")
    return brain, h, boot_s


def forget(brain) -> None:
    hist = getattr(getattr(brain, "chat", None), "history", None)
    if isinstance(hist, list):
        hist.clear()


def run(a) -> None:
    rows = [json.loads(x) for x in open(held_dir() / "mixed_0120.jsonl", encoding="utf-8")][: a.limit or None]
    arms = a.arms.split(",")
    brain, h, boot_s = boot_harness(seat=arms != ["T"])
    done = {(r["i"], r["arm"]) for r in map(json.loads, ROWS.open(encoding="utf-8"))} if ROWS.exists() else set()
    print(json.dumps({"boot_s": round(boot_s, 1), "turns": len(rows), "arms": arms, "done": len(done)}), flush=True)
    with ROWS.open("a", encoding="utf-8") as f:
        for t in rows:
            k = t["i"] % len(arms)
            for arm in arms[k:] + arms[:k]:
                if (t["i"], arm) in done:
                    continue
                apply_arm(arm)
                forget(brain)
                t0 = time.perf_counter()
                rec = h.turn(t["text"])
                ms = round(1000 * (time.perf_counter() - t0))
                row = {**t, "arm": arm, "ms": ms, "status": rec.get("status"), "reply": rec.get("reply"),
                       "dont_know": bool(rec.get("dont_know")), "kind": rec.get("kind"),
                       "think": (h.turns.get(rec.get("turn_id"), {}).get("row") or {}).get("think")}
                row["outcome"] = outcome(row)
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
                f.flush()
                print(f"{t['i']:3d} {arm:2s} {t['item']:6s} {row['outcome']:7s} {ms:6d}ms {t['text'][:50]}", flush=True)


def route(a) -> None:
    from cubbyllm.affect.neurochem import Neurochemistry
    from cubbyllm.reasoning import think_route as TR
    os.environ["CB_MATH_HELPER"] = "1"
    brain, h, _ = boot_harness(seat="P" in a.arms)
    with ROUTE_ROWS.open("w", encoding="utf-8") as f:
        for item in ITEMS:
            for r in map(json.loads, open(held_dir() / f"held_{item}.jsonl", encoding="utf-8")):
                row = {"item": item, "text": r["text"]}
                if "T" in a.arms:                        # neutral hormones a text, as 0097's read: no drift
                    brain.chat.chem, brain.lookup_offer = Neurochemistry(), None
                    row["T"] = TR.thalamus_item(h.brain.route(r["text"]))
                if "P" in a.arms:
                    got = h.proposer.propose(r["text"])
                    row.update(P=(got["items"] or [None])[0], P_rejected=got["rejected"], P_ms=got["ms"])
                f.write(json.dumps(row, ensure_ascii=False) + "\n")


def report(a) -> dict:
    from exp_0120_report import summarize
    rep = summarize([json.loads(x) for x in ROWS.open(encoding="utf-8")] if ROWS.exists() else [],
                    [json.loads(x) for x in ROUTE_ROWS.open(encoding="utf-8")] if ROUTE_ROWS.exists() else [])
    out = LOGS / f"exp_0120_read_{time.strftime('%Y-%m-%d')}.json"
    out.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(rep.get("line"), indent=1), "->", out)
    return rep


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mixed", action="store_true")
    ap.add_argument("--route", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--arms", default=None)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    if a.mixed:
        rows = mixed()
        print({k: sum(r["item"] == k for r in rows) for k in MIX}, "->", held_dir() / "mixed_0120.jsonl")
    if a.route:
        a.arms = a.arms or "T,P"
        route(a)
    if a.run:
        a.arms = a.arms or "T,P,PR"
        run(a)
    if a.report:
        report(a)


if __name__ == "__main__":
    main()
