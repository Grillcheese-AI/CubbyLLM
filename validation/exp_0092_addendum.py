"""exp_0092_addendum -- order 0092's addendum reads (steps 5-9) on the served brain, timed (``CB_STAGE_TIMES=1``).

Every boot is ``exp_0092_serving.boot`` (the ``cubby`` preset, no history, no chat store, no board, the Wikidata cache
a run's own empty folder) with step 4's flags on (``CB_WD_PARALLEL``, ``CB_WARM_BOOT``). The kept wiki world
(``CB_WORLD_CACHE``) goes to ``validation/logs/_0092_world/`` (never beside the shared data).

- ``--arm boot [--keep off]``: one boot, its seconds and its steps (``brain.boot_steps``), whether the kept world was
  there before. Run with ``--keep off`` (built), then twice with it on (built and kept; read back).
- ``--arm budget``: step 4's 60 questions (its rows, the "on" setting) on one boot with the kept world, two loops each
  with its own empty cache and world: ``kept`` (no budget) and ``budget`` (``CB_ASK_BUDGET=6``), which first
  alternating; each row keeps the record's ``budget`` (the deadline passed, the web held); the web's calls counted.
- ``--arm chat``: 10 conversations of 3 user turns from Topical-Chat's held pool (0079's held conversations' source;
  seeded: a hello, then two of about-you / question / claim / reaction / bye), each run twice on one boot: ``served``
  (the preset: one draw) and ``checked`` (``CB_TALK_CHECKED=1``: 0079's item 5, four draws in one batched decode),
  which first alternating, the conversation started afresh each time; through the server's board turn
  (``cubby_serve.post._board_turn``); then ``exp_0092_profile`` (steps 6 and 7) on the talk seat.

Rows: ``validation/logs/_exp_0092_<arm>.rows.jsonl`` (the turns' text stays there, untracked). ``--report`` ->
``validation/logs/exp_0092_addendum_<date>.json``: numbers only.

Wired: STANDALONE (order 0092's bench).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import random
import sys
import time
from types import SimpleNamespace

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
from exp_0092_serving import LOGS, boot, differ, pct, rows_file, second_loop, summary  # noqa: E402
from exp_0092_rows import Counted  # noqa: E402

WORLD = LOGS / "_0092_world"
CHAT_KINDS = ("about_you", "question", "know_claim", "reaction")


def _boot(a, cache: pathlib.Path, keep: bool = True):
    if keep:
        os.environ["CB_WORLD_CACHE"] = str(WORLD)
    else:
        os.environ.pop("CB_WORLD_CACHE", None)
    return boot(SimpleNamespace(arm="on", web=a.web), cache)


def _cache(arm: str) -> pathlib.Path:
    c = LOGS / f"_0092_cache_{arm}_{time.strftime('%Y%m%d_%H%M%S')}"
    c.mkdir(parents=True)
    return c


def _append(arm: str, row: dict) -> None:
    with rows_file(arm).open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_boot(a) -> None:
    keep = a.keep != "off"
    before = sorted(p.name for p in WORLD.glob("_world_wiki_*.pkl")) if keep else None
    brain, boot_s, _ = _boot(a, _cache("boot"), keep)
    row = {"keep": keep, "kept_before": before, "boot_s": round(boot_s, 2), "steps": getattr(brain, "boot_steps", None),
           "warm": getattr(brain, "warm", None), "date": datetime.date.today().isoformat()}
    _append("boot", row)
    print(json.dumps(row), flush=True)


def run_budget(a) -> None:
    step4 = [json.loads(l) for l in rows_file("pair").open(encoding="utf-8")]
    qs = sorted((r for r in step4 if r.get("setting") == "on"), key=lambda r: r["i"])
    caches = {s: _cache(f"budget_{s}") for s in ("kept", "budget")}
    brain, boot_s, args = _boot(a, caches["kept"])
    loops = {"kept": brain.ask_loop, "budget": second_loop(brain, args, caches["budget"])}
    counted = {s: Counted(lp.source.fetch) for s, lp in loops.items()}
    for s, lp in loops.items():
        lp.source.fetch = counted[s]
    web = {s: 0 for s in loops}
    for s, lp in loops.items():                           # the web behind Wikidata, counted per loop (off: none)
        lp.fallbacks = [_counting(w, web, s) for w in lp.fallbacks]
    head = {"arm": "budget", "boot_s": round(boot_s, 2), "steps": getattr(brain, "boot_steps", None),
            "web": "off" if brain.ask_loop.web is None else "on", "date": datetime.date.today().isoformat()}
    rows_file("budget").write_text(json.dumps({"head": head}) + "\n", encoding="utf-8")
    print(json.dumps(head), flush=True)
    for n, r in enumerate(qs):
        for s in (("budget", "kept") if n % 2 == 0 else ("kept", "budget")):
            if s == "budget":
                os.environ["CB_ASK_BUDGET"] = "6"
            else:
                os.environ.pop("CB_ASK_BUDGET", None)
            t = time.perf_counter()
            rec = loops[s].ask(r["q"])
            row = {"i": r["i"], "kind": r["kind"], "setting": s, "q": r["q"], "gold": r["gold"],
                   "verified": bool(rec.get("verified")), "answer": rec.get("answer"), "reason": rec.get("reason"),
                   "wall_s": rec.get("wall_s"), "s": round(time.perf_counter() - t, 3), "times": rec.get("times"),
                   "budget": rec.get("budget"), "match": None, "first": n == 0,
                   "step4": [r["verified"], r["answer"], (r["reason"] or "").split(":")[0]]}
            _append("budget", row)
            print(f"{r['i']:2d} {s:6s} {row['s']:6.2f}s {row['verified']!s:5s} {r['q'][:50]}", flush=True)
    os.environ.pop("CB_ASK_BUDGET", None)
    _append("budget", {"tail": {s: {"calls": c.calls, "raised": c.raised, "web": web[s]} for s, c in counted.items()}})


def _counting(w, web: dict, s: str):
    class Web:
        def __getattr__(self, k):
            return getattr(w, k)

        def facts(self, *a, **k):
            web[s] += 1
            return w.facts(*a, **k)
    return Web()


def conversations(n: int, seed: int) -> list[list[str]]:
    from cubbyllm.local_paths import data_dir
    held: dict = {}
    for l in (pathlib.Path(data_dir("talk_lines")) / "user_lines_topical_chat.jsonl").open(encoding="utf-8"):
        r = json.loads(l)
        if r.get("pool") == "held" and not r.get("sensitive") and r.get("standalone", True):
            held.setdefault(r["kind"], []).append(r["text"])
    rng = random.Random(seed)
    for k in held:
        held[k].sort()
    out = []
    for _ in range(n):
        later = [rng.choice(held[rng.choice(CHAT_KINDS)]), rng.choice(held[rng.choice(CHAT_KINDS + ("bye",))])]
        out.append([rng.choice(held["hello"])] + later)
    return out


def run_chat(a) -> None:
    from cubby_serve import post, warm
    from cubbyllm.emit.talk import talk_prompt
    import exp_0092_profile as prof
    convs = conversations(a.convs, a.seed)
    brain, boot_s, _ = _boot(a, _cache("chat"))
    head = {"arm": "chat", "boot_s": round(boot_s, 2), "convs": len(convs), "date": datetime.date.today().isoformat()}
    rows_file("chat").write_text(json.dumps({"head": head}) + "\n", encoding="utf-8")
    print(json.dumps(head), flush=True)
    for c, turns in enumerate(convs):
        for s in (("checked", "served") if c % 2 == 0 else ("served", "checked")):
            if s == "checked":
                os.environ["CB_TALK_CHECKED"] = "1"
            else:
                os.environ.pop("CB_TALK_CHECKED", None)
            brain.chat.history, brain.lookup_offer = [], None      # a conversation started afresh
            for j, text in enumerate(turns):
                t = time.perf_counter()
                rec = post._board_turn(None, brain, text, {})
                row = {"conv": c, "turn": j, "setting": s, "user": text, "reply": rec.get("reply") or rec.get("answer"),
                       "cortex": (rec.get("route") or {}).get("cortex"), "kind": rec.get("kind"),
                       "s": round(time.perf_counter() - t, 3), "times": rec.get("times")}
                _append("chat", row)
                print(f"{c:2d}.{j} {s:7s} {row['cortex'] or '?':9s} {row['s']:6.2f}s", flush=True)
    os.environ.pop("CB_TALK_CHECKED", None)
    trunk = brain.emitter.adapters["talk"].trunk
    ids = trunk.tokenizer.encode(talk_prompt(warm.TALK_PROMPT, dict(warm.TALK_CONTEXT))).ids
    tail = {"same rows": prof.same_rows(trunk, ids), "batch": prof.batch_steps(trunk, ids),
            "profile": prof.profile(trunk, ids)}
    _append("chat", {"tail": tail})
    print(json.dumps(tail, indent=1), flush=True)


def _rows(arm: str) -> tuple[list, list]:
    if not rows_file(arm).exists():
        return [], []
    lines = [json.loads(l) for l in rows_file(arm).open(encoding="utf-8")]
    return lines, [l for l in lines if "head" not in l and "tail" not in l]


def chat_summary(rows: list[dict]) -> dict:
    talk = [r for r in rows if r["cortex"] == "talk"]
    T = lambda r, k, c="s": ((r["times"] or {}).get(k) or {}).get(c) or 0
    stages = sorted({k for r in talk for k in (r["times"] or {})})
    dec = [r for r in talk if T(r, "decode:talk", "steps")]
    return {"turns": len(rows), "talk": len(talk), "to the loop": len(rows) - len(talk),
            "talk_median_s": pct([r["s"] for r in talk], 0.5), "talk_p90_s": pct([r["s"] for r in talk], 0.9),
            "loop_median_s": pct([r["s"] for r in rows if r["cortex"] != "talk"], 0.5),
            "first_token_median_s": pct([T(r, "first token:talk") for r in dec], 0.5),
            "decode_ms_per_step": round(1000 * sum(T(r, "decode:talk") for r in dec)
                                        / max(1, sum(T(r, "decode:talk", "steps") for r in dec)), 1),
            "rows_per_decode": round(sum(T(r, "decode:talk", "rows") for r in dec)
                                     / max(1, sum(T(r, "decode:talk", "n") for r in dec)), 2),
            "stages_median_s": {k: pct([T(r, k) for r in talk], 0.5) for k in stages}}


def report(out: str | None) -> None:
    rep = {"order": "0092", "addendum": True}
    _, boots = _rows("boot")
    rep["boot"] = boots
    lines, rows = _rows("budget")
    if rows:
        rep["budget"] = {"head": lines[0]["head"], "tail": next((l["tail"] for l in lines if "tail" in l), None),
                         "differ (kept vs budget)": [{k: d[k] for k in ("i", "off", "on")} for d in
                                                     differ([dict(r, setting="off" if r["setting"] == "kept" else "on")
                                                             for r in rows])],
                         "kept differs from step 4": [r["i"] for r in rows if r["setting"] == "kept" and
                                                      [r["verified"], r["answer"], (r["reason"] or "").split(":")[0]] != r["step4"]],
                         "deadline passed": [r["i"] for r in rows if (r["budget"] or {}).get("over")],
                         "web held": sum(bool((r["budget"] or {}).get("web_held")) for r in rows)}
        for s in ("kept", "budget"):
            rep["budget"][s] = summary([r for r in rows if r["setting"] == s])
    lines, rows = _rows("chat")
    if rows:
        rep["chat"] = {"head": lines[0]["head"], "tail": next((l["tail"] for l in lines if "tail" in l), None)}
        for s in ("served", "checked"):
            rep["chat"][s] = chat_summary([r for r in rows if r["setting"] == s])
    path = pathlib.Path(out or LOGS / f"exp_0092_addendum_{datetime.date.today().isoformat()}.json")
    path.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("->", path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["boot", "budget", "chat"])
    ap.add_argument("--keep", default="on", choices=["on", "off"])
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--web", default=None)
    ap.add_argument("--convs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.report:
        return report(a.out)
    if not a.arm:
        ap.error("--arm or --report")
    {"boot": run_boot, "budget": run_budget, "chat": run_chat}[a.arm](a)


if __name__ == "__main__":
    main()
