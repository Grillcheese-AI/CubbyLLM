"""exp_0132_monologue -- order 0132 step 3's pins: the turn's thought (``CB_MONOLOGUE=1``) on 0118's set A and 0104's
development turns, through the board's ``/turn`` (``post._board_turn`` with ``use_ask``), as served.

    <python> validation/exp_0132_monologue.py --run --arm off   # one boot, the flag off (the card)
    <python> validation/exp_0132_monologue.py --run --arm on    # one boot, the flag on (the card)
    <python> validation/exp_0132_monologue.py --report          # the pins (CPU)

**One boot an arm** (0092's boot of the cubby preset, as 0135's and 0137's reads: ``--web off``, its own empty fetch
cache, no history, no chat store, so nothing is written under the shared data root). Each arm plays the same sequence
from the same start: set A's 200 questions (0118's draw, seed 118: redrawn here and checked against its sha), each a
turn from an empty conversation, then 0104's 40 development conversations (150 turns), each from an empty one. The
thought is written after the turn, so a turn on is its off twin plus the thought.

**The pins** (the order's, pre-registered): no name or number in a thought outside the question or the turn's
certified record (each kept sentence read again through ``grounded_prose`` and the opener view against the record as
``monologue.certified`` reads it); **no sentence about the check that differs from what the check said** (Nick,
2026-12-14; what the check said is read here from the record itself, not through ``monologue``: the VM's answer when
``speak_ok``, the ask loop's when ``verified``, else none, or no check on a chat); right, wrong and refused unchanged
(set A by 0118's grader; 0104's turns by what is said, byte for byte); **the kill:** an ungrounded name or number
kept. **Reported:** the time a thought adds (the host writes it: no decode), the share of sentences said as "I'm not
sure."

The rows (with texts) stay in untracked ``_`` files; the committed log holds counts and times only.

Wired: STANDALONE (order 0132 step 3).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import random
import statistics
import sys
import time
import types

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

__wiring__ = "STANDALONE"
LOGS = HERE / "logs"
SET_A_SHA = "258f7cdecaa81f26"                           # talk_modes_0118_sets_2026-12-10.json


def sha(x) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]


def set_a() -> list[dict]:
    import talk_modes_0118 as T
    from system_eval import bench
    a = []
    for i, b in enumerate(T.BENCHES):
        a += [{"id": r["id"], "bench": b, "question": r["question"], "golds": r["golds"]}
              for r in random.Random(T.SEED + i).sample(bench.load(b), 50)]
    if T.sha(a) != SET_A_SHA:
        raise SystemExit(f"set A redrawn as {T.sha(a)}, not 0118's {SET_A_SHA}")
    return a


def dev_convs() -> list[dict]:
    from cubbyllm.local_paths import data_dir
    rows = [json.loads(l) for l in open(data_dir("chat_0079_dev/dev_set.jsonl"), encoding="utf-8") if l.strip()]
    return [{"id": r["id"], "users": [t["text"] for t in sorted(r["turns"], key=lambda t: t["n"])]} for r in rows]


def fresh(brain) -> None:
    from cubby_serve import talk_turn
    chat = getattr(brain, "chat", None)
    if chat is not None and isinstance(getattr(chat, "history", None), list):
        chat.history.clear()
    talk_turn.reset(chat)


def what_the_check_said(rec: dict):
    """From the record alone: the certified answer, None (the check certified none) or "" (no check ran)."""
    task = rec.get("task") if isinstance(rec.get("task"), dict) else None
    if task is not None:
        return str(task["vm_answer"]) if task.get("speak_ok") and task.get("vm_answer") is not None else None
    if "verified" in rec:
        ans = rec.get("answer")
        ans = "; ".join(map(str, ans)) if isinstance(ans, list) else ans
        return str(ans) if rec.get("verified") and ans else None
    return ""


def check(question: str, rec: dict, thought: dict | None) -> dict | None:
    """The pins, read again on the thought as it stands: each sentence that is not "I'm not sure." against the record;
    the sentence about the check against what the check said (``differs``)."""
    if not thought:
        return None
    from cubbyllm.reasoning.ask_words import grounded_prose
    from cubbyllm.reasoning.opener_view import opener_view
    from cubbyllm.speech import monologue as M
    base = {k: v for k, v in rec.items() if k != "monologue"}
    info = M.certified(question, base)
    bad = []
    for s in M._SENT.split(thought["text"]):
        if s.strip() and s.strip() not in M.UNSURE.values():
            bad += grounded_prose(opener_view(s), info["grounds"], "")[1]
    said, say = what_the_check_said(base), M.SAY[info["lang"]]
    want = say["found"].format(said=said.strip().rstrip(".")) if said else say["nocheck" if said == "" else "none"]
    differs = not thought["text"].endswith(want)
    return {"ok": not bad and not differs, "bad": bad, "differs": differs}


def one(brain, text: str) -> tuple[dict, dict]:
    from cubby_serve import post
    from cubbyllm.speech.audience import for_user
    t0 = time.perf_counter()
    rec = post._board_turn(types.SimpleNamespace(), brain, text, {"use_ask": True})
    took = time.perf_counter() - t0
    shown = for_user(json.loads(json.dumps(rec, default=str)))
    said = shown.get("reply") or shown.get("answer")
    task = rec.get("task") or {}
    m = rec.get("monologue")
    row = {"t_s": round(took, 4), "kind": rec.get("kind"), "route": (rec.get("route") or {}).get("cortex"),
           "said_sha": sha(said), "said": said,
           "cert": sha([rec.get("verified"), rec.get("reason"), rec.get("answer"), task.get("speak_ok"), task.get("vm_answer")]),
           "monologue": m, "check": check(text, rec, m)}
    return row, rec


def run(a) -> None:
    from exp_0092_serving import boot
    os.environ.pop("CB_MONOLOGUE", None)
    qs, convs = set_a(), dev_convs()
    cache = LOGS / f"_0132_cache_{a.arm}_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    out = LOGS / f"_exp_0132_{a.arm}_{time.strftime('%Y-%m-%d')}.jsonl"
    brain, boot_s, _ = boot(argparse.Namespace(arm="off", web="off"), cache, log=out)
    if a.arm == "on":
        os.environ["CB_MONOLOGUE"] = "1"                 # read at each turn (talk_turn.run)
    from system_eval.grade import verdict
    print(json.dumps({"arm": a.arm, "boot_s": round(boot_s, 1), "set_a": len(qs), "dev": len(convs)}), flush=True)
    with out.open("w", encoding="utf-8") as f:
        for q in qs[: a.first or None]:
            fresh(brain)
            row, rec = one(brain, q["question"])
            ans = rec.get("answer")
            ans = "; ".join(map(str, ans)) if isinstance(ans, list) else ans
            row.update(set="a", id=q["id"], bench=q["bench"],
                       verdict=verdict(bool(rec.get("verified")), ans, q["golds"], q["bench"]))
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            f.flush()
            print(f"a {q['id']:16s} {row['verdict']:9s} {row['t_s']:6.2f}s {bool(row['monologue'])}", flush=True)
        for c in convs[: a.first or None]:
            fresh(brain)
            for n, text in enumerate(c["users"]):
                row, _rec = one(brain, text)
                row.update(set="dev", id=f"{c['id']}.{n}")
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
                f.flush()
                print(f"dev {row['id']:12s} {row['kind'] or '':6s} {row['t_s']:6.2f}s {bool(row['monologue'])}", flush=True)


def _p95(xs):
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(0.95 * len(xs)))], 3) if xs else None


def report(a) -> None:
    day = a.day or time.strftime("%Y-%m-%d")
    load = lambda arm: {(r["set"], r["id"]): r for r in map(json.loads, open(LOGS / f"_exp_0132_{arm}_{day}.jsonl",
                                                                              encoding="utf-8"))}
    off, on = load("off"), load("on")
    import served_preset
    out = {"order": "0132", "step": 3, "date": day, "set_a_sha": SET_A_SHA,
           "booted": {arm: served_preset.booted(LOGS / f"_exp_0132_{arm}_{day}.jsonl") for arm in ("off", "on")}}
    for s in ("a", "dev"):
        keys = [k for k in off if k[0] == s and k in on]
        same_said = sum(off[k]["said_sha"] == on[k]["said_sha"] for k in keys)
        th = [on[k]["monologue"] for k in keys if on[k]["monologue"]]
        bad = [b for k in keys if on[k]["check"] for b in on[k]["check"]["bad"]]
        differs = sum(bool(on[k]["check"] and on[k]["check"].get("differs")) for k in keys)
        part = {"turns": len(keys), "said_same": f"{same_said} of {len(keys)}", "thoughts": len(th),
                "ungrounded_kept": len(bad), "check_differs": differs, "sentences": sum(t["sentences"] for t in th),
                "unsure": sum(t["unsure"] for t in th),
                "thought_ms_mean": round(statistics.mean(t["ms"] for t in th), 3) if th else None,
                "thought_ms_p95": _p95([t["ms"] for t in th]),
                "turn_s_mean": {"off": round(statistics.mean(off[k]["t_s"] for k in keys), 3),
                                "on": round(statistics.mean(on[k]["t_s"] for k in keys), 3)},
                "turn_s_p95": {"off": _p95([off[k]["t_s"] for k in keys]), "on": _p95([on[k]["t_s"] for k in keys])}}
        if s == "a":
            part["verdict_same"] = f"{sum(off[k]['verdict'] == on[k]['verdict'] for k in keys)} of {len(keys)}"
            part["cert_same"] = f"{sum(off[k]['cert'] == on[k]['cert'] for k in keys)} of {len(keys)}"
            part["verdicts"] = {arm: {v: sum(d[k]["verdict"] == v for k in keys) for v in
                                      sorted({d[k]["verdict"] for k in keys})} for arm, d in (("off", off), ("on", on))}
        out[s] = part
    out["killed"] = any(out[s]["ungrounded_kept"] for s in ("a", "dev"))
    out["met"] = (not out["killed"] and not any(out[s]["check_differs"] for s in ("a", "dev"))
                  and out["a"]["verdict_same"].split()[0] == out["a"]["verdict_same"].split()[-1]
                  and all(out[s]["said_same"].split()[0] == out[s]["said_same"].split()[-1] for s in ("a", "dev")))
    (LOGS / f"monologue_0132_read_{day}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run", action="store_true")
    g.add_argument("--report", action="store_true")
    ap.add_argument("--arm", choices=("off", "on"))
    ap.add_argument("--first", type=int, default=0, help="a smoke run: the first N of each set")
    ap.add_argument("--day", default="")
    a = ap.parse_args()
    if a.run and not a.arm:
        ap.error("--run needs --arm off|on")
    (run if a.run else report)(a)


if __name__ == "__main__":
    main()
