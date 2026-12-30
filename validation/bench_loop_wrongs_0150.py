"""validation/bench_loop_wrongs_0150.py -- order 0150's read: the loop's two known wrongs, measured once.

The set (`validation/builders/loop_wrongs_0150.py`, pinned below by sha256) goes through the board's path as 0017's
bench (`post._board_turn`, ``use_ask``): the served preset (cubby-stack's `cubby`, below), its own empty
chat store and ask history, under the card's lock, run with the brain's Python (grilly2: the seat plans the seed);
resumable (a rerun skips the questions already in ``--out``) and stopped between turns by ``PAUSE-CARD`` at master's
root (found from the worktree's ``.git``), at ``CUBBY_DATA`` or in this checkout. Run it from a clean worktree at a
commit. Nothing in the loop, the store or the preset is changed.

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
KEEP = ("kind", "answer", "verified", "reason", "tier", "seed", "plan", "refused", "reply", "clarify", "chose",
        "placed_relation", "id_read",                    # 0154: the relation placed, when on; 0157: the read by id
        "branches")                                      # 0155 2d: each value said together, certified as its branch



def check_set(path: str) -> list:
    raw = pathlib.Path(path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if SET_SHA and got != SET_SHA:
        raise SystemExit(f"the set is not the registered one: {got} != {SET_SHA}")
    return [json.loads(x) for x in raw.decode("utf-8").splitlines() if x.strip()]


def main_root(root: pathlib.Path = ROOT) -> pathlib.Path | None:
    """The main checkout's root, where Nick drops PAUSE-CARD: a worktree's ``.git`` file names
    ``<main>/.git/worktrees/<name>``. (Before 2026-12-24 only ``CUBBY_DATA`` was looked at, which is master's
    ``standin/data/out``, not its root: a worktree's read never saw master's PAUSE-CARD.)"""
    g = root / ".git"
    if g.is_dir():
        return root
    try:
        line = g.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    d = pathlib.Path(line[len("gitdir:"):].strip()) if line.startswith("gitdir:") else None
    return d.parents[2] if d is not None and d.parent.name == "worktrees" else None


def pause_files() -> list:
    from cubbyllm.local_paths import value
    main = main_root()
    return [p for p in (ROOT / "PAUSE-CARD", main / "PAUSE-CARD" if main else None,
                        pathlib.Path(value("CUBBY_DATA") or ROOT) / "PAUSE-CARD") if p is not None]


# The served preset is read from cubby-stack through the stack's own code (order 0151, `served_preset`), never copied
# here. 0150's two rows booted the same preset from a copy checked against the stack's file; their meta files hold it.
NET = {"calls": 0, "failed": 0, "refused": 0}


def net_now() -> dict:
    """The network count now: every GET (`NET`), plus the API errors the source read at HTTP 200 (`wikidata.ERRORS`,
    master's fix of 2026-12-24: Cowork asked every bench to count them, so a read says when the source erred)."""
    from cubbyllm.sources import wikidata
    return {**NET, "errors": sum(wikidata.ERRORS.values())}


def boot_served(extra: tuple, log=None):
    """The brain as the stack serves it: the `cubby` preset, booted by `served_preset` (its first boot pins it)."""
    import served_preset
    return served_preset.boot(extra, log=log)[0]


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


def placement_trace(place_subject, p0: dict) -> dict:
    """This turn's placement: its record and cost (order 0153), or, where no placement ran on the turn, its cost alone
    (order 0155): ``LAST`` then still holds an earlier turn's record (the everyday restate runs none)."""
    turn = {f"turn_{k}": round(place_subject.TOTAL[k] - p0[k], 1) for k in p0}
    return {**place_subject.LAST, **turn} if turn.get("turn_placements") else turn


def run(set_path: str, out: str, row: str, before_row=None, meta_extra: dict | None = None,
        holder: str | None = None) -> None:
    """`before_row(r, brain)`, if given, runs before each row's turn; what it returns goes on the row as `before`
    (order 0162's first-ask undo). `meta_extra` goes into the read's meta. `holder`: the card lock's label (order
    0164: a later bench names its own read; default 0150's). None given: the read as it was."""
    import types
    import talk_modes_0118 as T
    from off_0140 import MIN_FREE_GB, free_gb, fresh_store
    from cubbyllm.card_lock import hold
    from cubby_serve import post
    from cubbyllm.reasoning import place_subject      # order 0153: the placement, recorded per turn when on
    if row == "store":                                   # the order's row: the Wikidata store mounted
        os.environ["CB_WD_STORE"] = "1"
    else:                                                # the served preset as mounted: no store, live Wikidata
        os.environ.pop("CB_WD_STORE", None)
    rows = check_set(set_path)
    from cubbyllm.local_paths import data_dir           # Cowork, 2026-12-23: a data root without the cache is the wrong
    if not data_dir("wikidata_cache").is_dir():          # one (master's root, not its data root): stop before boot
        raise SystemExit(f"CUBBY_DATA holds no wikidata_cache ({data_dir()}): point it at master's data root")
    import subprocess
    status = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    meta = {"row": row, "preset": __import__("served_preset").record(), "python": os.path.basename(os.path.dirname(os.path.dirname(sys.executable))), "version": sys.version, "set_sha256": SET_SHA,
            "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
            "dirty": bool(status), "dirty_files": status,     # Cowork 20:07: which files, an earlier read's logs or code
            "flags": {k: v for k, v in sorted(os.environ.items()) if k.startswith("CB_")}, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
            **(meta_extra or {})}
    from cubbyllm.sources import cache_pin               # order 0175 item 3: the snapshot's manifest, by its hash
    pin = cache_pin.current()
    if pin is not None:
        meta["cache_pin"] = pin.summary()
    pathlib.Path(out).with_suffix(".meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    done = {json.loads(x)["id"] for x in open(out, encoding="utf-8")} if os.path.exists(out) else set()
    todo = [r for r in rows if r["id"] not in done]
    print(f"{len(rows)} questions, {len(done)} done, {len(todo)} to go", flush=True)
    if not todo:
        return
    hist = pathlib.Path(out).with_suffix(".history.jsonl")
    with hold(holder or f"code-c: 0150 loop wrongs ({row})"):
        t0 = time.perf_counter()
        brain = boot_served(fresh_store(out) + ("--history", str(hist)), log=out)
        T.instrument(brain)
        count_network()
        print(f"booted in {time.perf_counter() - t0:.0f}s", flush=True)
        try:
            _rows(out, todo, brain, before_row)
        finally:                                         # 0175 item 3: what the read opened off its manifest
            if pin is not None:
                meta["cache_pin_end"] = pin.summary()
                pathlib.Path(out).with_suffix(".meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


def _rows(out, todo, brain, before_row) -> None:
    """The read's rows, one turn each, appended to `out` (split out of `run`, order 0175)."""
    import types

    from off_0140 import MIN_FREE_GB, free_gb
    from cubby_serve import post
    from cubbyllm.reasoning import place_subject
    from cubbyllm.sources import cache_pin
    pin = cache_pin.current()                            # 0175 item 3: each row's live fetches, when pinned
    with open(out, "a", encoding="utf-8") as f:
        for r in todo:
            if any(p.exists() for p in pause_files()):
                print("PAUSE-CARD: stopped; rerun the same line to resume", flush=True)
                return
            if free_gb() < MIN_FREE_GB:
                print(f"free memory {free_gb():.1f} GB: stopped; rerun the same line to resume", flush=True)
                return
            pre = before_row(r, brain) if before_row is not None else None
            if pin is not None:
                pin.take()
            t, net, tries = time.perf_counter(), net_now(), 0
            while True:                              # a turn the network failed: retried once, then "no answer"
                before = net_now()
                p0 = dict(place_subject.TOTAL)
                rec = post._board_turn(types.SimpleNamespace(), brain, r["text"], {"use_ask": True})
                tries += 1
                now = net_now()                      # an API error counts as a failed call (retried once)
                failed = (now["failed"] > before["failed"] or now["errors"] > before["errors"]) and rec.get("answer") is None
                if NET["refused"] > before["refused"] or not failed or tries == 2:
                    break
                time.sleep(10)
            got = {k: rec.get(k) for k in KEEP if k in rec}
            got["fetched"] = fetched(rec)
            if place_subject.on():                   # order 0153: what the host placed, and what it cost
                got["placed"] = placement_trace(place_subject, p0)
            now = net_now()
            d = {k: now[k] - net[k] for k in now}
            f.write(json.dumps({"id": r["id"], "text": r["text"], "rec": got, "keys": sorted(rec), "net": d,
                                "tries": tries, "network": "no_answer" if failed else None,
                                "t_s": round(time.perf_counter() - t, 2),
                                **({"pin_fetched": pin.take()} if pin is not None else {}),
                                **({"before": pre} if pre is not None else {})}, ensure_ascii=False, default=str) + "\n")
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
