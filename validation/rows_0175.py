"""validation/rows_0175.py -- order 0175, item 0: what moved 0162's two talk rows (`unseen_02_005`, `unseen_03_002`)
between 0171's read (2026-12-27 19:57) and 0172's (21:56).

For every read given (its ``.jsonl`` and the ``.meta.json`` beside it) that asks the two rows in the words of the
``--like`` read (0162's set; 0163's set reuses the ids for other questions; a read named twice counts once): when it started, its commit, whether
0171's talk flags were on (``CB_TALK_SEED``, ``CB_TALK_WHOLE``, from the meta's env), and each row's route, reply and
time. Sorted by start, with the cache write the order asks about (21:01:40 to 21:04:19) marked. The replies of the
reads where both rows went to talk are then grouped by (flags, before or after the write): the table shows which of
the two the replies follow.

    python validation/rows_0175.py --out <json> --like <read.jsonl> <read.jsonl> ...

Wired: STANDALONE (validation; reads logs only).
"""
from __future__ import annotations

import argparse
import json
import pathlib

__wiring__ = "STANDALONE"

ROWS = ("unseen_02_005", "unseen_03_002")
FLAGS = ("CB_TALK_SEED", "CB_TALK_WHOLE")
WRITE = "2026-12-27 21:01:40"          # the first of the 12 entries 0172's two-session reads wrote


def texts(path: pathlib.Path) -> dict:
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if any(f'"{r}"' in line for r in ROWS):
                r = json.loads(line)
                out[r.get("id")] = r.get("text")
    return out


def one(path: pathlib.Path, like: dict) -> dict | None:
    got = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if any(f'"{r}"' in line for r in ROWS):
                r = json.loads(line)
                if r.get("id") in ROWS and isinstance(r.get("rec"), dict) and r.get("text") == like.get(r["id"]):
                    route = (r["rec"].get("route") or {}).get("cortex")    # an older record has no route: its kind says
                    got[r["id"]] = {"reply": r["rec"].get("reply"),
                                    "route": route or ("talk" if r["rec"].get("kind") == "chat" else r["rec"].get("kind")),
                                    "t_s": r.get("t_s")}
    meta_p = path.with_name(path.name[:-len(".jsonl")] + ".meta.json")
    if len(got) < len(ROWS) or not meta_p.exists():
        return None
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    env = meta.get("env") or {}
    return {"read": path.name, "started": meta.get("started"), "commit": (meta.get("commit") or "")[:8],
            "talk_flags": {k: env.get(k) for k in FLAGS}, "after_write": str(meta.get("started")) > WRITE, "rows": got}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--like", required=True, help="the read whose two rows' words the others must ask")
    ap.add_argument("reads", nargs="+")
    a = ap.parse_args(argv)
    like = texts(pathlib.Path(a.like))
    reads = sorted((x for x in (one(pathlib.Path(p), like) for p in {pathlib.Path(q).name: q for q in a.reads}.values()) if x),
                   key=lambda x: str(x["started"]))
    by = {}
    for x in reads:
        if any(x["rows"][r]["route"] != "talk" for r in ROWS):
            continue
        on = all(x["talk_flags"].get(k) == "1" for k in FLAGS)
        key = f"flags {'on' if on else 'off'}, {'after' if x['after_write'] else 'before'} the write"
        by.setdefault(key, set()).add(tuple(x["rows"][r]["reply"] for r in ROWS))
    out = {"rows": {r: like.get(r) for r in ROWS}, "write": WRITE, "reads": reads,
           "replies_by_condition": {k: sorted(list(v)) for k, v in sorted(by.items())}}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for k, v in out["replies_by_condition"].items():
        print(k, "->", v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
