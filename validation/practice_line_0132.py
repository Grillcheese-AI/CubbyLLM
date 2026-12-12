"""Order 0132 step 2's line (H-A22): practice in downtime, on a replay of 0054's day.

0054's arm C refused 10,492 turns on SimpleQA, NQ, WebQ and AA. Each is dev or gate by its id's hash (0122's split);
a seeded sample of each half (``--per-half``, 100 by default: the whole dev half is days of card time) is the day.

  pick      the sample, with its golds (off the repo: ``validation/logs/_practice_0132/items.jsonl``).
  today     the served brain (0118's ``cubby`` preset, ``--web off``) with the hippocampus mounted on a fresh folder
            (``CB_ASK_MEMORY=1``, ``CB_ASK_MEMORY_WRITE=1``: the served preset mounts none, and without it nothing a
            nap certifies is there tomorrow). Every item is asked as served ("today"); the dev items refused today are
            then practised with no time limit (``reasoning/practice.py``: the loop, the programs seat's samples, the
            math helper when on), resumable item by item.
  tomorrow  a fresh boot on the same folder asks every item again. Per item: today's and tomorrow's verdicts against
            the golds (0054's grader), and for a practised one, the voice that certified it.
  read      the line: of the practised refusals (dev, refused today), at least 10% right tomorrow, and none of today's
            refusals answered wrong (unmatched) tomorrow; the gate half on the same terms (transfer); which voice
            certified; the practice's total time. Counts and times only.

  <grilly2's python> validation/practice_line_0132.py pick
  <grilly2's python> validation/practice_line_0132.py today --chunk 25
  <grilly2's python> validation/practice_line_0132.py tomorrow --chunk 50
  python validation/practice_line_0132.py read --out validation/logs/practice_line_0132_<date>.json

Wired: STANDALONE (a measurement).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import random
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "validation"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

__wiring__ = "STANDALONE"

OUT = ROOT / "validation" / "logs" / "_practice_0132"
BENCHES = ("simpleqa", "nq", "webq", "aa")
LINE = 0.10


def split_of(tid: str) -> str:
    return "dev" if int(hashlib.sha1(tid.encode()).hexdigest(), 16) % 2 == 0 else "gate"


def pick(per_half: int, seed: int) -> list[dict]:
    from cubbyllm.local_paths import data_dir
    rows = []
    for b in BENCHES:
        for line in open(data_dir("system_eval", "run_0054", f"c_{b}.jsonl"), encoding="utf-8"):
            r = json.loads(line)
            if r.get("verdict") == "refused" and r.get("question"):
                rows.append({"id": r["id"], "bench": b, "question": r["question"], "golds": r.get("golds") or [],
                             "half": split_of(r["id"])})
    rng = random.Random(seed)
    out = []
    for h in ("dev", "gate"):
        half = [r for r in rows if r["half"] == h]
        out += rng.sample(half, min(per_half, len(half)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "items.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out), encoding="utf-8")
    print(f"picked {len(out)} of {len(rows)} refusals (seed {seed})", flush=True)
    return out


def boot():
    import talk_modes_0118 as T
    from cubby_serve import cli
    from cubbyllm.local_paths import value
    os.environ.update(T.PRESET_ENV, CB_ASK_MEMORY="1", CB_ASK_MEMORY_WRITE="1")
    (OUT / "memory").mkdir(parents=True, exist_ok=True)
    ap = cli.parser()
    args = ap.parse_args([a.replace("{models}", str(value("CUBBY_MODELS"))) for a in T.PRESET_ARGS]
                         + ["--web", "off", "--memory", str(OUT / "memory"), "--history", ""])
    brain = cli.boot(args, ap)
    return brain, T.instrument(brain)


def ask(brain, n, it: dict) -> dict:
    import talk_modes_0118 as T
    from system_eval.grade import verdict
    got = T.one_turn(brain, it["question"], "unset", n)
    return {"verdict": verdict(got["verified"], got["answer"], it["golds"], it["bench"]), "t_s": got["t_s"]}


def _done(path: pathlib.Path) -> dict:
    return {json.loads(x)["id"]: json.loads(x) for x in open(path, encoding="utf-8")} if path.exists() else {}


def _save_memory(brain) -> None:
    """0083's live write keeps episodes in the loop only: save them where the next boot's mount reads them."""
    loop = brain.ask_loop
    if loop.hippocampus is not None:
        loop.hippocampus.save(OUT / "memory" / "hippocampus.jsonl")
    if loop.striatum is not None:
        loop.striatum.save(OUT / "memory" / "striatum.json")


def today(chunk: int, k: int) -> None:
    items = [json.loads(x) for x in open(OUT / "items.jsonl", encoding="utf-8")]
    asked, practised = _done(OUT / "today.jsonl"), _done(OUT / "practised.jsonl")
    todo_ask = [it for it in items if it["id"] not in asked][:chunk]
    todo_pr = [] if todo_ask else [it for it in items if it["half"] == "dev" and it["id"] not in practised
                                   and asked[it["id"]]["verdict"] == "refused"][:chunk]
    if not (todo_ask or todo_pr):
        print("today: all asked and practised", flush=True)
        return
    t0 = time.perf_counter()
    brain, n = boot()
    if todo_ask:
        with open(OUT / "today.jsonl", "a", encoding="utf-8") as f:
            for it in todo_ask:
                f.write(json.dumps({"id": it["id"], **ask(brain, n, it)}) + "\n")
                f.flush()
        print(f"today: asked {len(todo_ask)} in {time.perf_counter() - t0:.0f}s", flush=True)
        _save_memory(brain)
        return
    from cubbyllm.reasoning.practice import Practice
    pr = Practice(brain.ask_loop, k=k)
    with open(OUT / "practised.jsonl", "a", encoding="utf-8") as f:
        for it in todo_pr:
            t = time.perf_counter()
            for step in pr.work([{"id": it["id"], "question": it["question"], "verified": False, "answer": None}]):
                step()
            last = pr.log[-1] if pr.log else {}
            f.write(json.dumps({"id": it["id"], "s": round(time.perf_counter() - t, 2), "tries": len(last.get("tries") or []),
                                "voice": (last.get("certified") or {}).get("voice")}) + "\n")
            f.flush()
            _save_memory(brain)
    print(f"today: practised {len(todo_pr)} in {time.perf_counter() - t0:.0f}s", flush=True)


def tomorrow(chunk: int) -> None:
    items = [json.loads(x) for x in open(OUT / "items.jsonl", encoding="utf-8")]
    done = _done(OUT / "tomorrow.jsonl")
    todo = [it for it in items if it["id"] not in done][:chunk]
    if not todo:
        print("tomorrow: all asked", flush=True)
        return
    t0 = time.perf_counter()
    brain, n = boot()
    with open(OUT / "tomorrow.jsonl", "a", encoding="utf-8") as f:
        for it in todo:
            f.write(json.dumps({"id": it["id"], **ask(brain, n, it)}) + "\n")
            f.flush()
    print(f"tomorrow: asked {len(todo)} in {time.perf_counter() - t0:.0f}s", flush=True)


def read(out: str) -> dict:
    items = {json.loads(x)["id"]: json.loads(x) for x in open(OUT / "items.jsonl", encoding="utf-8")}
    t0, pr, t1 = _done(OUT / "today.jsonl"), _done(OUT / "practised.jsonl"), _done(OUT / "tomorrow.jsonl")
    res = {"order": "0132", "step": 2, "hypothesis": "H-A22", "what": "practice in downtime on a replay of 0054's day",
           "date": time.strftime("%Y-%m-%d"), "items": len(items), "halves": {}}
    for h in ("dev", "gate"):
        ids = [i for i, it in items.items() if it["half"] == h and i in t0 and i in t1]
        refused = [i for i in ids if t0[i]["verdict"] == "refused"]
        mine = [i for i in refused if i in pr] if h == "dev" else refused
        now = [t1[i]["verdict"] for i in mine]
        res["halves"][h] = {"asked": len(ids), "refused_today": len(refused), "practised": len(mine) if h == "dev" else 0,
                            "right_tomorrow": now.count("right"), "unmatched_tomorrow": now.count("unmatched"),
                            "share_right": round(now.count("right") / max(1, len(mine)), 4),
                            "today_right": sum(t0[i]["verdict"] == "right" for i in ids)}
    voices = [pr[i]["voice"] for i in pr]
    res["certified_by"] = {v: voices.count(v) for v in sorted(set(voices), key=str)}
    res["practice_s"] = round(sum(pr[i]["s"] for i in pr), 1)
    d = res["halves"]["dev"]
    res["kill"] = d["share_right"] < LINE or d["unmatched_tomorrow"] > 0 or res["halves"]["gate"]["unmatched_tomorrow"] > 0
    res["line"] = not res["kill"]
    pathlib.Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("pick", "today", "tomorrow", "read"))
    ap.add_argument("--per-half", type=int, default=100)
    ap.add_argument("--seed", type=int, default=132)
    ap.add_argument("--chunk", type=int, default=25)
    ap.add_argument("--k", type=int, default=32)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    from cubbyllm.card_lock import hold
    if a.step in ("today", "tomorrow"):
        with hold(f"exp_0132_practice_{a.step}"):       # the card's lock: no served nap starts meanwhile
            today(a.chunk, a.k) if a.step == "today" else tomorrow(a.chunk)
        return
    pick(a.per_half, a.seed) if a.step == "pick" else read(a.out)


if __name__ == "__main__":
    main()
