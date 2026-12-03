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

``--arm base`` (step 1: today's code, every 0092 flag off) is the before; ``--arm off`` / ``--arm on`` (the flags)
come with steps 2 and 3. Rows: ``validation/logs/_exp_0092_<arm>.rows.jsonl`` (the question, its outcome, ``wall_s``,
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
import re
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
PRESET_ENV = {"CB_OPENER_VIEW": "1", "CB_TALK_LINES": "1", "CB_CUBBY_RECORD": "1", "CB_CHAT_NO_LOOP": "1",
              "CB_CHAT_ABILITIES": "1"}                  # cubby-stack's built-in "cubby" preset (stack.py)
FLAGS = ("CB_WD_PARALLEL", "CB_WARM_BOOT")
WHO = {"BORN_ON", "BORN_IN", "DIED_ON", "DIED_IN", "OCCUPATION", "SPOUSE_OF", "EDUCATED_AT", "POSITION_HELD",
       "FIELD_OF_WORK", "WORKS_FOR", "CHILD_OF", "PARENT_OF"}
WHERE = {"LOCATED_IN", "LOCATION_OF"}
SMALL = {"of", "the", "and", "in", "on", "at", "for", "de", "la", "du", "von", "van"}


def rows_file(arm: str) -> pathlib.Path:
    return LOGS / f"_exp_0092_{arm}.rows.jsonl"


def searched(cache: pathlib.Path) -> set[str]:
    """Every text the brain's Wikidata cache holds a search for (folded)."""
    out = set()
    for f in cache.glob("*.json") if cache.exists() else []:
        try:
            s = (json.loads(f.read_text(encoding="utf-8")).get("searchinfo") or {}).get("search")
        except (ValueError, OSError, AttributeError):
            continue
        if s:
            out.add(" ".join(s.lower().split()))
    return out


def fresh_rows(n: int, seed: int, seen: set[str]) -> list[dict]:
    """n questions about wiki-world names never searched (at most four words, no digits, three relations or more): who
    for a person, where for a place, what otherwise."""
    from cubbyllm.worlds import wikikg as wk
    rels: dict[str, set] = collections.defaultdict(set)
    for s, r, _o in wk.load_triples():
        rels[s].add(r)
    names = sorted(rels)
    random.Random(seed).shuffle(names)
    out = []
    for s in names:
        w = wk.decamel(s).split()
        name = " ".join([w[0]] + [x.lower() if x.lower() in SMALL else x for x in w[1:]]) if w else ""
        if (len(name) < 4 or len(w) > 4 or len(rels[s]) < 3 or re.search(r"\d", name)
                or not re.match(r"^[A-Z][\w .'-]+$", name) or name.lower() in seen):
            continue                                     # a named thing the world knows well, not a phrase
        kind = "Who" if rels[s] & WHO else "Where" if rels[s] & WHERE else "What"
        out.append({"q": f"{kind} is {name}?", "gold": None, "wording": kind.lower(), "name": name})
        if len(out) == n:
            break
    return out


def boot(a, cache: pathlib.Path):
    for k in FLAGS:
        os.environ.pop(k, None)
    os.environ.update(PRESET_ENV, CB_STAGE_TIMES="1")
    if a.arm == "on":
        os.environ.update({k: "1" for k in FLAGS})
    from cubbyllm.sources.wikidata import WikidataSource
    d = WikidataSource.__init__.__defaults__              # the source's cache folder: this run's own, empty
    WikidataSource.__init__.__defaults__ = (str(cache),) + d[1:]
    from cubby_serve import cli
    from cubbyllm.local_paths import expand
    models = expand("$CUBBY_MODELS")
    argv = ["--cubby450m", f"{models}/base450m_cont/grilly", "--emitter-adapter", f"{models}/emitter/cubby450m_v12e_w_step_cont",
            "--talk-adapter", f"{models}/base450m_cont/talk_v3a", "--ask", "--history", "", "--chat-store", "", "--no-board"]
    argv += ["--web", a.web] if a.web else []
    sap = cli.parser()
    t = time.perf_counter()
    brain = cli.boot(sap.parse_args(argv), sap)
    return brain, time.perf_counter() - t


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
    brain, boot_s = boot(a, cache)
    loop = brain.ask_loop
    web = getattr(loop, "web", None)
    head = {"arm": a.arm, "flags": {k: os.environ.get(k) for k in FLAGS}, "boot_s": round(boot_s, 2),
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


def report(out: str | None) -> None:
    rep = {"order": "0092", "arms": {}}
    for arm in ("base", "off", "on"):
        if not rows_file(arm).exists():
            continue
        lines = [json.loads(l) for l in rows_file(arm).open(encoding="utf-8")]
        head, rows = lines[0]["head"], lines[1:]
        rep["arms"][arm] = {"head": head, "first_ask_s": next((r["s"] for r in rows if r["first"]), None),
                            "all": summary(rows), "fresh": summary([r for r in rows if r["kind"] == "fresh"]),
                            "gen3": summary([r for r in rows if r["kind"] == "gen3"])}
    path = pathlib.Path(out or LOGS / f"exp_0092_serving_{datetime.date.today().isoformat()}.json")
    path.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("->", path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["base", "off", "on"])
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
    run_arm(a)


if __name__ == "__main__":
    main()
