"""validation/bench_loop_wrongs_0150.py -- order 0150's read: the loop's two known wrongs, measured once.

The set (`validation/builders/loop_wrongs_0150.py`, pinned below by sha256) goes through the board's path as 0017's
bench (`post._board_turn`, ``use_ask``): the served preset (cubby-stack's `cubby`, below), its own empty
chat store and ask history, under the card's lock, run with the brain's Python (grilly2: the seat plans the seed); resumable (a rerun skips the questions already in ``--out``) and
stopped between turns by ``PAUSE-CARD`` at master's root (``CUBBY_DATA``) or this checkout's. Run it from a clean
worktree at a commit. Nothing in the loop, the store or the preset is changed.

Scored (pre-registered, order 0150; truth from the store only):
- **A, the subject:** the item right (the loop's seed is a label or alias of the asked item), wrong (it is not), or
  asked back (no answer, the loop's ``clarify``); no seed when the loop planned none; the answer right, wrong or refused against the store's value (an item by
  any of its EN / FR / mul labels and aliases; a date by its day). A certified wrong is a wrong said as verified.
- **B, the tier:** the subject's item read from the trace as in A; the tier table is over the questions placed on
  the right item (the rest counted beside, never a tier result). Plain, "as of", "at one point", or refused; the value
  right or wrong. B2 in two strata, each its own row (`b_ended_statements`, `b_ended_state`). It matches the store on B1
  (current) when the current value is said plain or "as of"; on B2 (ended) when an ended value is said "at one
  point", or nothing is said ("as of", "at one point" and refused counted apart).
- **Row 1** (``--row served``, the order's subject): no store, live Wikidata through the source's cache. A value
  that matches what the loop fetched live and not the store's is a changed fact, counted apart. A turn the network
  failed is retried once, then counted "no answer (network)". A 403 or 429 from the API stops the read.
  **Row 2** (``--row store``): the store mounted. A wrong: a value that is not the store's; on B2, an ended value said plain.

    <brain python> validation/bench_loop_wrongs_0150.py --set <set.jsonl> --row store|served --out validation/logs/loop_wrongs_0150_<row>_<date>.jsonl
    python validation/bench_loop_wrongs_0150.py --read <that .jsonl>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
__wiring__ = "STANDALONE"

from loop_wrongs_0150_score import (day_of, live, norm, score, score_one, tier_of,  # noqa: E402,F401
                                    value_right)

SET_SHA_PINNED = "f492a2d686ca33391923435b24217ad5a44afe9ba2570c6687052137becd54b5"   # registered 2026-12-23, before the read (order 0150, as amended)
SET_SHA = None if os.environ.get("CB_0150_DRY") == "1" else SET_SHA_PINNED
KEEP = ("kind", "answer", "verified", "reason", "tier", "seed", "plan", "refused", "reply", "clarify", "chose")



def check_set(path: str) -> list:
    raw = pathlib.Path(path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if SET_SHA and got != SET_SHA:
        raise SystemExit(f"the set is not the registered one: {got} != {SET_SHA}")
    return [json.loads(x) for x in raw.decode("utf-8").splitlines() if x.strip()]


def pause_files() -> list:
    from cubbyllm.local_paths import value
    return [p for p in (ROOT / "PAUSE-CARD", pathlib.Path(value("CUBBY_DATA") or ROOT) / "PAUSE-CARD")]


# cubby-stack's built-in `cubby` preset (`cubbystack/stack.py`, read 2026-12-23): the seat served today. The harness's
# copy (`talk_modes_0118.PRESET_ARGS`, of 2026-12-10) boots base450m_cont with v12e, a seat no longer served. With
# CUBBY_STACK_PY set (the stack's stack.py), the run checks every argument and flag below is still in it.
SERVED_ARGS = ["--cubby450m", "{models}/base450m_entity_0109", "--emitter-adapter", "{models}/emitter/cubby450m_s0_entity",
               "--talk-adapter", "{models}/emitter/cubby450m_s0_entity", "--ask"]
SERVED_ENV = {"CB_OPENER_VIEW": "1", "CB_TALK_LINES": "1", "CB_CUBBY_RECORD": "1", "CB_CHAT_NO_LOOP": "1",
              "CB_CHAT_ABILITIES": "1", "CB_TALK_CHECKED": "1", "CB_TALK_CAP": "1", "CB_PREMISE_CHECK": "1",
              "CB_NAP_WARMUP": "1"}
NET = {"calls": 0, "failed": 0, "refused": 0}


def boot_served(extra: tuple):
    """The brain as the stack serves it: the `cubby` preset's arguments and flags, the board's own boot (`cli`)."""
    from cubby_serve import cli
    from cubbyllm.local_paths import value
    src = os.environ.get("CUBBY_STACK_PY")
    if src:
        text = pathlib.Path(src).read_text(encoding="utf-8")
        missing = [a for a in SERVED_ARGS + [f'"{k}": "{v}"' for k, v in SERVED_ENV.items()] if f'"{a}"' not in text
                   and a not in text]
        if missing:
            raise SystemExit(f"the stack's cubby preset has changed: {missing}")
    os.environ.update(SERVED_ENV)
    ap = cli.parser()
    args = ap.parse_args([a.replace("{models}", value("CUBBY_MODELS")) for a in SERVED_ARGS] + ["--web", "off"] + list(extra))
    return cli.boot(args, ap)


def count_network() -> None:
    """Every Wikidata GET counted (a cache hit makes none); a 403 or 429 is the API refusing (order 0150: stop)."""
    import urllib.error
    from cubby_serve.sources import http
    if getattr(http.get, "_counted", False):
        return
    orig = http.get

    def counted(url, *a, **k):
        NET["calls"] += 1
        try:
            return orig(url, *a, **k)
        except urllib.error.HTTPError as e:
            NET["failed"] += 1
            NET["refused"] += e.code in (403, 429)
            raise
        except Exception:
            NET["failed"] += 1
            raise
    counted._counted = True
    http.get = counted


def fetched(rec: dict) -> list:
    """The facts the loop learned on the asked relation, with their source (the live value, for a changed fact)."""
    plan = set(rec.get("plan") or [])
    return [[x.get("fact"), x.get("source")] for x in rec.get("learned") or [] if x.get("rel") in plan]


def run(set_path: str, out: str, row: str) -> None:
    import types
    import talk_modes_0118 as T
    from off_0140 import MIN_FREE_GB, free_gb, fresh_store
    from cubbyllm.card_lock import hold
    from cubby_serve import post
    if row == "store":                                   # the order's row: the Wikidata store mounted
        os.environ["CB_WD_STORE"] = "1"
    else:                                                # the served preset as mounted: no store, live Wikidata
        os.environ.pop("CB_WD_STORE", None)
    rows = check_set(set_path)
    from cubbyllm.local_paths import data_dir           # Cowork, 2026-12-23: a data root without the cache is the wrong
    if not data_dir("wikidata_cache").is_dir():          # one (master's root, not its data root): stop before boot
        raise SystemExit(f"CUBBY_DATA holds no wikidata_cache ({data_dir()}): point it at master's data root")
    import subprocess
    meta = {"row": row, "preset": {"args": SERVED_ARGS, "env": SERVED_ENV}, "python": os.path.basename(os.path.dirname(os.path.dirname(sys.executable))),   # the venv by name, no local path "version": sys.version, "set_sha256": SET_SHA,
            "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
            "dirty": bool(subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip()),
            "flags": {k: v for k, v in sorted(os.environ.items()) if k.startswith("CB_")}, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    pathlib.Path(out).with_suffix(".meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    done = {json.loads(x)["id"] for x in open(out, encoding="utf-8")} if os.path.exists(out) else set()
    todo = [r for r in rows if r["id"] not in done]
    print(f"{len(rows)} questions, {len(done)} done, {len(todo)} to go", flush=True)
    if not todo:
        return
    hist = pathlib.Path(out).with_suffix(".history.jsonl")
    with hold(f"code-c: 0150 loop wrongs ({row})"):
        t0 = time.perf_counter()
        brain = boot_served(fresh_store(out) + ("--history", str(hist)))
        T.instrument(brain)
        count_network()
        print(f"booted in {time.perf_counter() - t0:.0f}s", flush=True)
        with open(out, "a", encoding="utf-8") as f:
            for r in todo:
                if any(p.exists() for p in pause_files()):
                    print("PAUSE-CARD: stopped; rerun the same line to resume", flush=True)
                    return
                if free_gb() < MIN_FREE_GB:
                    print(f"free memory {free_gb():.1f} GB: stopped; rerun the same line to resume", flush=True)
                    return
                t, net, tries = time.perf_counter(), dict(NET), 0
                while True:                              # a turn the network failed: retried once, then "no answer"
                    before = dict(NET)
                    rec = post._board_turn(types.SimpleNamespace(), brain, r["text"], {"use_ask": True})
                    tries += 1
                    failed = NET["failed"] > before["failed"] and rec.get("answer") is None
                    if NET["refused"] > before["refused"] or not failed or tries == 2:
                        break
                    time.sleep(10)
                got = {k: rec.get(k) for k in KEEP if k in rec}
                got["fetched"] = fetched(rec)
                d = {k: NET[k] - net[k] for k in NET}
                f.write(json.dumps({"id": r["id"], "text": r["text"], "rec": got, "keys": sorted(rec), "net": d,
                                    "tries": tries, "network": "no_answer" if failed else None,
                                    "t_s": round(time.perf_counter() - t, 2)}, ensure_ascii=False, default=str) + "\n")
                f.flush()
                if d["refused"]:
                    print(f"the Wikidata API refused ({d['refused']}): stopped, as the order says", flush=True)
                    return


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out")
    ap.add_argument("--read")
    ap.add_argument("--row", choices=("served", "store"), default="store",
                    help="store: CB_WD_STORE=1 (the order as written); served: the preset as mounted (live Wikidata)")
    a = ap.parse_args(argv)
    if a.read:
        rep = score(check_set(a.set), a.read, SET_SHA)
        pathlib.Path(a.read).with_suffix(".score.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                                   encoding="utf-8")
        print(json.dumps(rep["classes"], ensure_ascii=False))
        return 0
    run(a.set, a.out, a.row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
