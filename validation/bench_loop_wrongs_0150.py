"""validation/bench_loop_wrongs_0150.py -- order 0150's read: the loop's two known wrongs, measured once.

The set (`validation/builders/loop_wrongs_0150.py`, pinned below by sha256) goes through the board's path as 0017's
bench (`post._board_turn`, ``use_ask``): the served preset with the Wikidata store (``CB_WD_STORE=1``), its own empty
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
  point", or nothing is said ("as of", "at one point" and refused counted apart). A wrong: a value that is not the store's; on B2, an ended value said plain.

    <brain python> validation/bench_loop_wrongs_0150.py --set <set.jsonl> --row store|served --out validation/logs/loop_wrongs_0150_<row>_<date>.jsonl
    python validation/bench_loop_wrongs_0150.py --read <that .jsonl>
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import pathlib
import re
import sys
import time
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
__wiring__ = "STANDALONE"

SET_SHA = "f492a2d686ca33391923435b24217ad5a44afe9ba2570c6687052137becd54b5"   # registered 2026-12-23, before the read (order 0150, as amended)
KEEP = ("kind", "answer", "verified", "reason", "tier", "seed", "plan", "refused", "reply", "clarify", "chose")
MONTHS = {m: i + 1 for i, m in enumerate(("january february march april may june july august september october "
                                          "november december").split())}
MONTHS.update({m: i + 1 for i, m in enumerate("janvier fevrier mars avril mai juin juillet aout septembre octobre "
                                              "novembre decembre".split())})


def norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def day_of(text) -> tuple | None:
    """(year, month, day) of a date said ISO ("1635-04-16", "-0086-09-19") or "16 April 1635" / "16 avril 1635"."""
    t = str(text or "")
    m = re.search(r"(-?\d{1,4})-(\d{2})-(\d{2})", t)
    if m:
        return int(m.group(1)), int(m.group(2)), int(m.group(3))
    m = re.search(r"(\d{1,2})(?:er)? ([A-Za-zéûÉÛ]+) (-?\d{1,4})", t)
    if m and norm(m.group(2)) in MONTHS:
        return int(m.group(3)), MONTHS[norm(m.group(2))], int(m.group(1))
    return None


def value_right(answer, truth: dict) -> bool:
    if answer is None:
        return False
    if "date" in truth:
        y, mo, d = truth["date"].split("-")[-3:]
        neg = truth["date"].startswith("-")
        return day_of(answer) == ((-1 if neg else 1) * int(y), int(mo), int(d))
    return norm(answer) in {norm(n) for n in truth.get("names", [])}


def check_set(path: str) -> list:
    raw = pathlib.Path(path).read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if SET_SHA and got != SET_SHA:
        raise SystemExit(f"the set is not the registered one: {got} != {SET_SHA}")
    return [json.loads(x) for x in raw.decode("utf-8").splitlines() if x.strip()]


def pause_files() -> list:
    from cubbyllm.local_paths import value
    return [p for p in (ROOT / "PAUSE-CARD", pathlib.Path(value("CUBBY_DATA") or ROOT) / "PAUSE-CARD")]


def run(set_path: str, out: str, row: str) -> None:
    import types
    import talk_modes_0118 as T
    from off_0140 import MIN_FREE_GB, boot, free_gb, fresh_store
    from cubbyllm.card_lock import hold
    from cubby_serve import post
    if row == "store":                                   # the order's row: the Wikidata store mounted
        os.environ["CB_WD_STORE"] = "1"
    else:                                                # the served preset as mounted: no store, live Wikidata
        os.environ.pop("CB_WD_STORE", None)
    rows = check_set(set_path)
    import subprocess
    meta = {"row": row, "python": sys.executable, "version": sys.version, "set_sha256": SET_SHA,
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
        brain = boot(None, fresh_store(out) + ("--history", str(hist)))
        T.instrument(brain)
        print(f"booted in {time.perf_counter() - t0:.0f}s", flush=True)
        with open(out, "a", encoding="utf-8") as f:
            for r in todo:
                if any(p.exists() for p in pause_files()):
                    print("PAUSE-CARD: stopped; rerun the same line to resume", flush=True)
                    return
                if free_gb() < MIN_FREE_GB:
                    print(f"free memory {free_gb():.1f} GB: stopped; rerun the same line to resume", flush=True)
                    return
                t = time.perf_counter()
                rec = post._board_turn(types.SimpleNamespace(), brain, r["text"], {"use_ask": True})
                got = {k: rec.get(k) for k in KEEP if k in rec}
                f.write(json.dumps({"id": r["id"], "text": r["text"], "rec": got, "keys": sorted(rec),
                                    "t_s": round(time.perf_counter() - t, 2)}, ensure_ascii=False, default=str) + "\n")
                f.flush()


def tier_of(rec: dict) -> str:
    if rec.get("answer") is None:
        return "refused"
    return {"as_of": "as_of", "at_one_point": "at_one_point"}.get(rec.get("tier"), "plain")


def score_one(q: dict, rec: dict, subject_names) -> dict:
    t, ans = q["truth"], rec.get("answer")
    if q["part"] == "A":
        seed = rec.get("seed")
        if ans is None and rec.get("clarify"):          # the loop asked which one (its namesake ask)
            item = "asked_back"
        elif not seed:
            item = "no_seed"
        else:
            item = "right" if norm(seed) in {norm(n) for n in subject_names(q["qid"])} else "wrong"
        a = "refused" if ans is None else "right" if value_right(ans, t) else "wrong"
        return {"item": item, "answer": a, "certified_wrong": a == "wrong" and bool(rec.get("verified"))}
    seed = rec.get("seed")
    item = "asked_back" if ans is None and rec.get("clarify") else "no_seed" if not seed else \
        "right" if norm(seed) in {norm(n) for n in subject_names(q["qid"])} else "wrong"
    tier = tier_of(rec)
    if q["cls"] == "b_current":
        val = None if ans is None else value_right(ans, t)
        match = bool(val) and tier in ("plain", "as_of")
    else:
        val = None if ans is None else any(value_right(ans, v) for v in t["ended"])
        match = tier == "refused" or (bool(val) and tier == "at_one_point")
    wrong = (val is False) or (q["cls"] != "b_current" and bool(val) and tier == "plain")
    return {"item": item, "tier": tier, "value": val, "matches": match, "wrong": wrong,
            "certified_wrong": wrong and bool(rec.get("verified"))}


def tally(c: collections.Counter, q: dict, s: dict) -> None:
    c["n"] += 1
    for k, v in s.items():
        c[f"{k}:{v}"] += 1
    if q["part"] == "A":
        c[f"trap_last:{q['trap_last']}:answer:{s['answer']}"] += 1
    else:
        c[f"lang:{q['lang']}:tier:{s['tier']}"] += 1
        c[f"{q['pid']}:tier:{s['tier']}"] += 1
        if q.get("ended_also"):
            c[f"ended_also:tier:{s['tier']}:value:{s['value']}"] += 1


def score(set_path: str, read: str) -> dict:
    from loop_wrongs_0150 import Store
    qs = {q["id"]: q for q in check_set(set_path)}
    st = Store()
    out, ex = collections.defaultdict(collections.Counter), collections.defaultdict(list)
    for line in open(read, encoding="utf-8"):
        d = json.loads(line)
        q = qs[d["id"]]
        s = score_one(q, d["rec"], st.names)
        rows_of = [q["cls"]]
        if q.get("title_is_name") is False:             # the title class without the labels marked by eye
            rows_of.append("title_without_marked")
        if q["part"] == "B" and s["item"] != "right":   # placed elsewhere: counted beside, never a tier result
            rows_of = [q["cls"] + ":subject_not_placed"]
        for row in rows_of:
            tally(out[row], q, s)
        if q["part"] == "B" and s["item"] == "right":
            out[q["cls"]]["placed"] += 1
        bad = s.get("answer") == "wrong" or s.get("item") == "wrong" or s.get("wrong") or \
            (q["cls"] == "b_current" and s.get("tier") == "at_one_point")
        if bad and len(ex[q["cls"]]) < 5:
            ex[q["cls"]].append({"text": q["text"], "seed": d["rec"].get("seed"), "answer": d["rec"].get("answer"),
                                 "verified": d["rec"].get("verified"), "tier": d["rec"].get("tier"), **s})
        elif not bad and len(ex[q["cls"] + ":ok"]) < 5:
            ex[q["cls"] + ":ok"].append({"text": q["text"], "answer": d["rec"].get("answer"), **s})
    return {"set_sha256": SET_SHA, "classes": {k: dict(v) for k, v in out.items()}, "examples": dict(ex)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", required=True)
    ap.add_argument("--out")
    ap.add_argument("--read")
    ap.add_argument("--row", choices=("served", "store"), default="store",
                    help="store: CB_WD_STORE=1 (the order as written); served: the preset as mounted (live Wikidata)")
    a = ap.parse_args(argv)
    if a.read:
        rep = score(a.set, a.read)
        pathlib.Path(a.read).with_suffix(".score.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n",
                                                                   encoding="utf-8")
        print(json.dumps(rep["classes"], ensure_ascii=False))
        return 0
    run(a.set, a.out, a.row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
