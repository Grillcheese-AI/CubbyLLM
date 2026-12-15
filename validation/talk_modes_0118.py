"""Order 0118's read: the three talk modes (unset, direct, chatty) on the served brain, turn by turn.

  draw      set A: 50 questions from each of 0054's benches asked through `/turn` (simpleqa, nq, webq, aa; CLUTRR's
            stories are not a turn), seed 118. Set B's 150 profile asks: entities of the served store (the wiki world)
            with two facts or more, 50 who (a person: a birth date, birthplace, occupation or spouse), 50 where (a
            location, not a person), 50 what (the rest), seed 118.
  prepare   set B's 50 dated asks. The served store holds no date at boot (its ``times`` map is empty), so they are
            drawn from the dates its profile asks fetched: the 150 asked once on a loop with no seat (the host reads a
            profile ask itself; the Wikidata cache fills), then the years the store then dates 1 to 12 facts in (an
            answer, not ``too_broad``), seed 118, in the forms ``ask_dated`` answers. Before any measured turn.
  run       the served brain (cubby-stack's ``cubby`` preset, its flags; ``--web off``: no key in a measurement) on the
            card, in short resumable chunks (``--chunk``). Each process first asks set B's profile questions once in
            direct (from the cache: the store as it was when the dated asks were drawn). Each question: one warm turn
            (unset, not kept: it fetches), then the three modes back to back, their order rotated by the question's
            place. A turn is `post._board_turn` with ``use_ask`` (the board's `/turn`), what is said read after
            ``for_user``. Per mode: the certified part's hash, what was said and whether it is the paraphrase, the
            paraphrase events and the talk seat's calls, the turn's time and the paraphrase's.

Records are written off the repo (``validation/logs/_talk_modes_0118/``: they hold the questions and hashes of what was
said); ``read_talk_modes_0118.py`` writes the counts and times.

  <grilly2's python> validation/talk_modes_0118.py draw | prepare | run --set a|b --chunk 25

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
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "validation"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

__wiring__ = "STANDALONE"

OUT = ROOT / "validation" / "logs" / "_talk_modes_0118"
SEED = 118
BENCHES = ("simpleqa", "nq", "webq", "aa")
MODES = ("unset", "direct", "chatty")
PRESET_ARGS = ["--cubby450m", "{models}/base450m_cont/grilly", "--emitter-adapter",
               "{models}/emitter/cubby450m_v12e_w_step_cont", "--talk-adapter", "{models}/base450m_cont/talk_v3a", "--ask"]
PRESET_ENV = {"CB_OPENER_VIEW": "1", "CB_TALK_LINES": "1", "CB_CUBBY_RECORD": "1", "CB_CHAT_NO_LOOP": "1",
              "CB_CHAT_ABILITIES": "1", "CB_TALK_CHECKED": "1", "CB_TALK_CAP": "1"}   # cubby-stack's stack.py, 2026-12-10
PERSON = {"birth date", "birthplace", "occupation", "spouse"}


def sha(x) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _label(name: str) -> bool:
    return 2 <= len(name) <= 60 and any(c.isalpha() for c in name) and len(name.split()) <= 6 and "?" not in name


def draw() -> dict:
    from system_eval import bench
    a = []
    for i, b in enumerate(BENCHES):
        a += [{"id": r["id"], "bench": b, "question": r["question"], "golds": r["golds"]}
              for r in random.Random(SEED + i).sample(bench.load(b), 50)]
    from cubbyllm.worlds import wikikg as wk
    wk.ensure_data(("triplets",))
    by = wk.wiki_world().index._by_subj
    groups: dict = {"who": [], "where": [], "what": []}
    for key in sorted(by):
        ts = [t for _f, t in by[key] if t is not None]
        if len(ts) < 2 or not _label(ts[0].subj):
            continue
        rels = {t.rel for t in ts}
        groups["who" if rels & PERSON else ("where" if "location" in rels else "what")].append(ts[0].subj)
    b = []
    for i, (kind, names) in enumerate(groups.items()):
        for n in random.Random(SEED + 10 + i).sample(names, 50):
            b.append({"id": f"profile:{kind}:{n}", "kind": kind, "question": f"{kind.capitalize()} is {n}?"})
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (("set_a", a), ("set_b_profile", b)):
        with open(OUT / f"{name}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    meta = {"set_a": {"n": len(a), "sha": sha(a)}, "set_b_profile": {"n": len(b), "sha": sha(b)},
            "candidates": {k: len(v) for k, v in groups.items()}}
    json.dump(meta, open(OUT / "draw.json", "w"), indent=1)
    return meta


def rows(name: str) -> list[dict]:
    return [json.loads(x) for x in open(OUT / f"{name}.jsonl", encoding="utf-8") if x.strip()]


def warm(loop, profile: list[dict]) -> float:
    """The store as the dated asks were drawn from: every profile ask once, in direct (no seat)."""
    from cubbyllm.speech import talk_mode
    t = time.perf_counter()
    with talk_mode.during(talk_mode.DIRECT):
        for r in profile:
            loop.ask(r["question"])
    return round(time.perf_counter() - t, 1)


def prepare() -> dict:
    from cubby_serve.sources.http import wikidata as wikidata_fetch
    from cubbyllm.local_paths import data_dir
    from cubbyllm.reasoning.ask import AskLoop
    from cubbyllm.reasoning.ask_forms import NEWS_CLARIFY_MIN
    from cubbyllm.sources.wikidata import WikidataSource
    from cubbyllm.worlds import wikikg as wk
    seat = types.SimpleNamespace(emit=lambda *a, **k: "no plan\n")      # a profile ask never calls the seat
    skills = str(data_dir("sleep", "skills.jsonl"))
    loop = AskLoop(seat, world=wk.wiki_world(), source=WikidataSource(offline=False, use_choices=True,
                   fetch=wikidata_fetch()), lexicon=True, skills=skills if os.path.exists(skills) else None)
    s = warm(loop, rows("set_b_profile"))
    years = sorted({int(v[:4]) for t in (loop.world.times or {}).values() for v in t.values()
                    if isinstance(v, str) and v[:4].isdigit() and int(v[:4]) >= 1000})
    ok = [y for y in years if 1 <= len(loop.dated_facts(str(y), limit=None)) <= NEWS_CLARIFY_MIN]
    pick = random.Random(SEED + 20).sample(ok, min(50, len(ok)))
    forms = ("What happened in {y}?", "Which events took place during {y}?")
    dated = [{"id": f"dated:{y}", "kind": "when", "question": forms[i % 2].format(y=y)} for i, y in enumerate(pick)]
    with open(OUT / "set_b_dated.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in dated)
    meta = {"warm_s": s, "dated_facts": len(loop.world.times or {}), "years": len(years), "answerable": len(ok),
            "drawn": len(dated), "sha": sha(dated)}
    json.dump(meta, open(OUT / "prepare.json", "w"), indent=1)
    return meta


def brain_served(harness: bool = False, extra: tuple = ()):
    """The served brain; ``harness`` (order 0130's harness line) boots it through the harness, bare (a dev config);
    ``extra``: more arguments (order 0132 step 1b: ``--history``, so the naps mount runs)."""
    from cubby_serve import cli
    from cubbyllm.local_paths import value
    models = value("CUBBY_MODELS")
    if not models:
        raise SystemExit("CUBBY_MODELS is not set (the environment or paths.local.json)")
    os.environ.update(PRESET_ENV)
    ap = cli.parser()
    args = ap.parse_args([a.replace("{models}", str(models)) for a in PRESET_ARGS] + ["--web", "off"]
                         + (["--harness"] if harness else []) + list(extra))
    return cli.boot(args, ap)


def instrument(brain) -> dict:
    """Per turn: the paraphrase's calls and time, the talk seat's calls (the loop's emitter, role talk)."""
    loop, n = brain.ask_loop, {"para": 0, "para_s": 0.0, "talk": 0}
    inner_para, em = loop.paraphrase, loop.emitter
    inner_emit = em.emit

    def para(*a, **k):
        t = time.perf_counter()
        try:
            return inner_para(*a, **k)
        finally:
            n["para"] += 1
            n["para_s"] += time.perf_counter() - t

    def emit(*a, **k):
        ctx = k.get("context")
        if isinstance(ctx, dict) and ctx.get("role") == "talk":
            n["talk"] += 1
        return inner_emit(*a, **k)
    loop.paraphrase, em.emit = para, emit
    return n


def certified(rec: dict):
    task = rec.get("task") or {}
    return [rec.get("verified"), rec.get("reason"), rec.get("answer"),
            [(l.get("relation"), l.get("value"), l.get("fact")) for l in rec.get("profile") or []],
            task.get("speak_ok"), task.get("vm_answer")]


def one_turn(brain, text: str, mode: str, n: dict) -> dict:
    from cubby_serve import post
    from cubbyllm.reasoning import events as ev
    from cubbyllm.speech.audience import for_user
    if mode == "unset":
        os.environ.pop("CB_TALK_MODE", None)
    else:
        os.environ["CB_TALK_MODE"] = mode
    brain.chat.talk_mode = None if mode == "unset" else mode
    n.update(para=0, para_s=0.0, talk=0)
    sink = ev.MemorySink()
    ev.add_sink(sink)
    t = time.perf_counter()
    try:
        rec = post._board_turn(types.SimpleNamespace(), brain, text, {"use_ask": True})
    finally:
        took = time.perf_counter() - t
        ev.remove_sink(sink)
    shown = for_user(json.loads(json.dumps(rec, default=str)))
    said = shown.get("reply") or shown.get("answer")
    prose, answer = rec.get("prose"), rec.get("answer")
    return {"t_s": round(took, 4), "kind": rec.get("kind"), "route": (rec.get("route") or {}).get("cortex"),
            "cert": sha(certified(rec)), "verified": bool(rec.get("verified")), "answer": answer, "reason": rec.get("reason"),
            "answered": answer is not None, "fact_turn": "prose" in rec,
            "said_sha": sha(said), "said_is": ("prose" if prose and said == prose else "answer" if said == answer else
                                              "reply" if said else None),
            "prose_kept": bool(prose), "para_events": sum(1 for e in sink if e.get("kind") == "paraphrase"),
            "para_calls": n["para"], "para_s": round(n["para_s"], 4), "talk_calls": n["talk"],
            "one_sentence": (_one(said) if rec.get("kind") == "chat" else None)}


def _one(said) -> bool | None:
    from cubbyllm.speech.talk_mode import first_sentence
    if not isinstance(said, str) or not said.strip():
        return None
    return (first_sentence(said) or said.strip()) == said.strip()


def run(which: str, chunk: int) -> None:
    qs = rows("set_a") if which == "a" else rows("set_b_profile") + rows("set_b_dated")
    path = OUT / f"turns_{which}.jsonl"
    done = {json.loads(x)["id"] for x in open(path, encoding="utf-8")} if path.exists() else set()
    todo = [(i, q) for i, q in enumerate(qs) if q["id"] not in done][:chunk]
    if not todo:
        print(f"set {which}: all {len(qs)} done", flush=True)
        return
    t0 = time.perf_counter()
    brain = brain_served()
    n = instrument(brain)
    w = warm(brain.ask_loop, rows("set_b_profile")) if which == "b" else 0.0
    print(f"set {which}: {len(done)} done, {len(todo)} now; booted in {time.perf_counter() - t0 - w:.0f}s, warm {w}s",
          flush=True)
    from system_eval.grade import verdict
    with open(path, "a", encoding="utf-8") as f:
        for i, q in todo:
            warm_turn = one_turn(brain, q["question"], "unset", n)
            order = MODES[i % 3:] + MODES[:i % 3]
            got = {m: one_turn(brain, q["question"], m, n) for m in order}
            if which == "a":
                for g in got.values():
                    g["verdict"] = verdict(g["verified"], g["answer"], q["golds"], q["bench"])
            for g in got.values():
                g.pop("answer"), g.pop("reason")
            f.write(json.dumps({"id": q["id"], "set": which, "kind": q.get("kind") or q.get("bench"), "order": order,
                                "warm_s": warm_turn["t_s"], "modes": got}) + "\n")
            f.flush()
    print(f"set {which}: chunk of {len(todo)} in {time.perf_counter() - t0:.0f}s", flush=True)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("draw", "prepare", "run"))
    ap.add_argument("--set", choices=("a", "b"), default="a")
    ap.add_argument("--chunk", type=int, default=25)
    a = ap.parse_args(argv)
    os.environ.setdefault("OMP_NUM_THREADS", "6")
    if a.step == "draw":
        print(json.dumps(draw()))
    elif a.step == "prepare":
        print(json.dumps(prepare()))
    else:
        run(a.set, a.chunk)


if __name__ == "__main__":
    main()
