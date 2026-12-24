"""exp_0092_serving -- order 0092's read: the served brain's asks, timed stage by stage (``CB_STAGE_TIMES=1``).

The stack is the served one: ``cubby_serve.cli.boot`` with cubby-stack's built-in ``cubby`` preset (its arguments and
its five env flags), ``--history ""`` and ``--chat-store ""`` (the brain's ask history and chat store are never written) and ``--no-board``; the web as the
preset serves it (``--web`` not passed: auto) unless ``--web off``. The Wikidata source gets its own empty cache
folder per run (``validation/logs/_0092_cache_<arm>_<time>/``): the brain's cache is never read for answers, emptied
or written.

Questions, asked once each, in a seeded order:
- fresh: 30 "who / what / where is X?" about the wiki world's names the brain's Wikidata cache has never searched
  (drawn by seed; each checked against the searches its cache holds before the draw is fixed);
- gen3: 30 rows of the gen-3 held split (seed 7, r17's rows).

``--arm base`` (step 1: today's code, every 0092 flag off) is the before. ``--arm pair`` (step 4): one boot with the
warm-up (``CB_WARM_BOOT=1``), two loops -- ``CB_WD_PARALLEL`` off and on -- each with its own empty cache and its own
wiki world, every question to both, which one first alternating question by question (network drift falls on both);
each source's fetch counts its calls and the ones that raised (``tail``). ``--arm off`` / ``on``: one loop a boot. Rows: ``validation/logs/_exp_0092_<arm>.rows.jsonl`` (the question, its outcome, ``wall_s``,
``times``); the head: the boot's seconds, the web, the card. ``--report`` -> ``validation/logs/exp_0092_serving_<date>.json``:
per arm the ask's time (the bench's own clock, ``s``; and the record's ``wall_s``, which stops before the namesake
pick and the checks) median and p90, the first ask, each stage's median and share, the calls per question, the
Wikidata pause, the ms a token per seat, the paraphrase kept.

  <grilly2's python> validation/exp_0092_serving.py --arm base [--web off]
  <grilly2's python> validation/exp_0092_serving.py --report

Wired: STANDALONE (order 0092's bench).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import pathlib
import random
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
# the served preset's arguments and flags: read from cubby-stack at each boot (served_preset, order 0151)
FLAGS = ("CB_WD_PARALLEL", "CB_WARM_BOOT")
from exp_0092_rows import Counted, fresh_rows, searched  # noqa: E402 -- the questions; the fetch's count


def rows_file(arm: str) -> pathlib.Path:
    return LOGS / f"_exp_0092_{arm}.rows.jsonl"


def boot(a, cache: pathlib.Path, extra: tuple = (), log=None):
    import served_preset
    for k in FLAGS:
        os.environ.pop(k, None)
    served_preset.check_data_root()
    before = served_preset.booted(log) if log else []
    preset_args, flags, rec = served_preset.preset(before[0]["sha"] if before else None)
    os.environ.update(flags, CB_STAGE_TIMES="1")
    if a.arm == "on":
        os.environ.update({k: "1" for k in FLAGS})
    if a.arm == "pair":                                  # the warm-up is a boot's: on for the one boot both loops share
        os.environ["CB_WARM_BOOT"] = "1"
    from cubbyllm.sources.wikidata import WikidataSource
    d = WikidataSource.__init__.__defaults__              # the source's cache folder: this run's own, empty
    WikidataSource.__init__.__defaults__ = (str(cache),) + d[1:]
    from cubby_serve import cli
    argv = preset_args + ["--history", "", "--chat-store", "", "--no-board"]
    argv += (["--web", a.web] if a.web else []) + list(extra)   # extra: another read's arguments (0094: --world events)
    sap = cli.parser()
    t = time.perf_counter()
    args = sap.parse_args(argv)
    brain = cli.boot(args, sap)
    brain.preset_record = rec
    if log:
        with open(served_preset.sidecar(log), "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), **rec}) + "\n")
    return brain, time.perf_counter() - t, args


def run_pair(a) -> None:
    """Order 0092 step 4: one boot (warmed), two loops -- flags off and on -- each with its own empty cache and its
    own wiki world, the same question to both, which goes first alternating question by question."""
    from cubbyllm.local_paths import data_dir
    from cubbyllm.ops.grilly_seats import device_name
    from exp_0083_repeat import gen3_rows
    stamp = time.strftime("%Y%m%d_%H%M%S")
    caches = {s: LOGS / f"_0092_cache_{s}_{stamp}" for s in ("off", "on")}
    for c in caches.values():
        c.mkdir(parents=True)
    seen = searched(pathlib.Path(data_dir("wikidata_cache")))
    order = [("fresh", r) for r in fresh_rows(a.fresh, a.seed, seen)] + [("gen3", r) for r in gen3_rows(a.gen3, a.seed)]
    random.Random(a.seed).shuffle(order)
    brain, boot_s, args = boot(a, caches["off"])
    off = brain.ask_loop
    loops = {"off": off, "on": second_loop(brain, args, caches["on"])}
    counted = {s: Counted(lp.source.fetch) for s, lp in loops.items()}   # read from here: a wrapper around the
    for s, lp in loops.items():                          # fetch (the stage times') copies its attributes once
        lp.source.fetch = counted[s]
    head = {"arm": "pair", "booted": brain.preset_record, "boot_s": round(boot_s, 2), "warm": getattr(brain, "warm", None), "card": device_name(),
            "web": "off" if off.web is None else off.web.backend.name, "fresh_drawn_against": len(seen),
            "date": datetime.date.today().isoformat()}
    print(json.dumps(head), flush=True)
    with rows_file("pair").open("w", encoding="utf-8") as f:
        f.write(json.dumps({"head": head}) + "\n")
        for i, (kind, r) in enumerate(order):
            for j, s in enumerate(("on", "off") if i % 2 == 0 else ("off", "on")):
                if s == "on":
                    os.environ["CB_WD_PARALLEL"] = "1"
                else:
                    os.environ.pop("CB_WD_PARALLEL", None)
                t = time.perf_counter()
                rec = loops[s].ask(r["q"])
                row = {"i": i, "kind": kind, "setting": s, "q": r["q"], "gold": r["gold"], "verified": bool(rec.get("verified")),
                       "answer": rec.get("answer"), "reason": rec.get("reason"), "wall_s": rec.get("wall_s"),
                       "s": round(time.perf_counter() - t, 3), "times": rec.get("times"), "first": i == 0 and j == 0,
                       "match": None}
                f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
                print(f"{i:2d} {s:3s} {kind:5s} {row['s']:6.2f}s {row['verified']!s:5s} {r['q'][:50]}", flush=True)
        tail = {s: {"calls": c.calls, "raised": c.raised} for s, c in counted.items()}
        f.write(json.dumps({"tail": tail}) + "\n")
    print(json.dumps(tail), "->", rows_file("pair"), flush=True)


def second_loop(brain, args, cache: pathlib.Path):
    """Another ask loop on the booted brain's seats, as the boot builds its own: its own wiki world, its own Wikidata
    source over ``cache`` (empty), the same web, no history."""
    from cubbyllm.reasoning.ask import AskLoop
    from cubbyllm.sources.wikidata import WikidataSource
    from cubbyllm.worlds.wikikg import wiki_world
    from cubby_serve.cli import news_source
    from cubby_serve.sources.http import wikidata as wd_fetch
    return AskLoop(brain.emitter, world=wiki_world(), source=WikidataSource(cache_dir=cache, offline=False,
                   use_choices=True, fetch=wd_fetch()), lexicon=True, max_new=args.ask_max_new, news=news_source(args),
                   history_path=None, web=brain.ask_loop.web, skills=args.skills or None, books=args.books,
                   tense=False if args.no_tense else None, loci=args.loci)


def run_arm(a) -> None:
    from cubbyllm.local_paths import data_dir
    from cubbyllm.ops.grilly_seats import device_name
    from exp_0083_repeat import gen3_rows
    from exp_r11_search_learn import match
    from cubbyllm.reasoning.planner import normalize
    stamp = time.strftime("%Y%m%d_%H%M%S")
    cache = LOGS / f"_0092_cache_{a.arm}_{stamp}"
    cache.mkdir(parents=True)
    seen = searched(pathlib.Path(data_dir("wikidata_cache")))
    fresh = fresh_rows(a.fresh, a.seed, seen)
    gen3 = gen3_rows(a.gen3, a.seed)
    brain, boot_s, _args = boot(a, cache)
    loop = brain.ask_loop
    web = getattr(loop, "web", None)
    head = {"arm": a.arm, "booted": brain.preset_record, "flags": {k: os.environ.get(k) for k in FLAGS}, "boot_s": round(boot_s, 2),
            "web": getattr(getattr(web, "backend", None), "name", None) if web else "off", "card": device_name(),
            "fresh_drawn_against": len(seen), "date": datetime.date.today().isoformat()}
    print(json.dumps(head), flush=True)
    order = [("fresh", r) for r in fresh] + [("gen3", r) for r in gen3]
    random.Random(a.seed).shuffle(order)
    with rows_file(a.arm).open("w", encoding="utf-8") as f:
        f.write(json.dumps({"head": head}) + "\n")
        for i, (kind, r) in enumerate(order):
            t = time.perf_counter()
            rec = loop.ask(r["q"])
            s = time.perf_counter() - t
            row = {"i": i, "kind": kind, "q": r["q"], "gold": r["gold"], "verified": bool(rec.get("verified")),
                   "answer": rec.get("answer"), "reason": rec.get("reason"), "wall_s": rec.get("wall_s"),
                   "s": round(s, 3), "times": rec.get("times"), "first": i == 0,
                   "match": match(rec["answer"], r["gold"], normalize) if rec.get("answer") and r["gold"] else None}
            f.write(json.dumps(row, ensure_ascii=False) + "\n"); f.flush()
            print(f"{i:2d} {kind:5s} {s:6.2f}s {row['verified']!s:5s} {r['q'][:60]}", flush=True)
    print("->", rows_file(a.arm), flush=True)


def pct(xs: list, q: float):
    xs = sorted(x for x in xs if x is not None)
    return None if not xs else round(xs[min(len(xs) - 1, int(q * len(xs)))], 3)


def summary(rows: list[dict]) -> dict:
    walls = [r["s"] for r in rows]
    stages = sorted({k for r in rows for k in (r["times"] or {})})
    per = {}
    for k in stages:
        xs = [(r["times"] or {}).get(k, {}).get("s", 0.0) for r in rows]
        per[k] = {"median_s": pct(xs, 0.5), "p90_s": pct(xs, 0.9), "share": round(sum(xs) / max(sum(walls), 1e-9), 3),
                  "asks_with": sum(k in (r["times"] or {}) for r in rows)}
        for c in ("tokens", "fetched", "kept", "n"):
            vals = [(r["times"] or {}).get(k, {}).get(c) for r in rows if k in (r["times"] or {})]
            if any(v is not None for v in vals):
                per[k][f"{c}_per_ask"] = round(sum(v or 0 for v in vals) / len(rows), 2)
    T = lambda r, k, c="s": ((r["times"] or {}).get(k) or {}).get(c) or 0
    out_calls = sum(T(r, "wikidata", "fetched") for r in rows)
    rest = sum(T(r, "wikidata") - T(r, "wikidata net") for r in rows)
    return {"n": len(rows), "median_s": pct(walls, 0.5), "p75_s": pct(walls, 0.75), "p90_s": pct(walls, 0.9),
            "max_s": max(walls, default=None), "wall_s_median": pct([r["wall_s"] for r in rows], 0.5),
            "wall_s_p90": pct([r["wall_s"] for r in rows], 0.9), "total_s": round(sum(walls), 2),
            "wikidata_out": out_calls, "wikidata_pause_disk_s": round(rest, 2),
            "wikidata_pause_disk_per_call_s": round(rest / out_calls, 3) if out_calls else None,
            "ms_per_token": {k[7:]: round(1000 * sum(T(r, k) for r in rows) / max(1, sum(T(r, k, "tokens") for r in rows)), 1)
                             for k in ("decode:programs", "decode:talk")},
            "verified": sum(r["verified"] for r in rows),
            "correct": sum(r["match"] == "correct" for r in rows), "WRONG": sum(r["match"] == "WRONG" for r in rows),
            "refused": dict(collections.Counter((r["reason"] or "?").split(":")[0] for r in rows if not r["answer"])),
            "stages": per}


def differ(rows: list[dict]) -> list[dict]:
    """The questions whose outcome is not the same off and on: the verified answer, or the refusal's reason."""
    by = collections.defaultdict(dict)
    for r in rows:
        by[r["i"]][r["setting"]] = r
    out = lambda r: (r["verified"], r["answer"], (r["reason"] or "").split(":")[0])
    return [{"i": i, "q": d["off"]["q"], "off": out(d["off"]), "on": out(d["on"])}
            for i, d in sorted(by.items()) if "off" in d and "on" in d and out(d["off"]) != out(d["on"])]


def report(out: str | None) -> None:
    rep = {"order": "0092", "arms": {}}
    for arm in ("base", "off", "on"):
        if not rows_file(arm).exists():
            continue
        lines = [json.loads(l) for l in rows_file(arm).open(encoding="utf-8")]
        head, rows = lines[0]["head"], [l for l in lines[1:] if "head" not in l and "tail" not in l]
        rep["arms"][arm] = {"head": head, "first_ask_s": next((r["s"] for r in rows if r["first"]), None),
                            "all": summary(rows), "fresh": summary([r for r in rows if r["kind"] == "fresh"]),
                            "gen3": summary([r for r in rows if r["kind"] == "gen3"])}
    if rows_file("pair").exists():
        lines = [json.loads(l) for l in rows_file("pair").open(encoding="utf-8")]
        rows = [l for l in lines if "i" in l]
        rep["pair"] = {"head": lines[0]["head"], "wikidata": next((l["tail"] for l in lines if "tail" in l), None),
                       "differ": differ(rows)}
        for s in ("off", "on"):
            rs = [r for r in rows if r["setting"] == s]
            rep["pair"][s] = {"first_ask_s": next((r["s"] for r in rs if r["i"] == 0), None), "all": summary(rs),
                              "fresh": summary([r for r in rs if r["kind"] == "fresh"]),
                              "gen3": summary([r for r in rs if r["kind"] == "gen3"])}
    path = pathlib.Path(out or LOGS / f"exp_0092_serving_{datetime.date.today().isoformat()}.json")
    path.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("->", path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["base", "off", "on", "pair"])
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--web", default=None, help="off: no web; unset: as the preset serves (auto)")
    ap.add_argument("--fresh", type=int, default=30)
    ap.add_argument("--gen3", type=int, default=30)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.report:
        return report(a.out)
    if not a.arm:
        ap.error("--arm or --report")
    run_pair(a) if a.arm == "pair" else run_arm(a)


if __name__ == "__main__":
    main()
