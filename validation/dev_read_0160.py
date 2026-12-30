"""validation/dev_read_0160.py -- order 0160's development reads (ruling 8; Cowork 13:03: "that note is what I set the
floors on"), both arms, on the 150 spent rows (`builders/dev_0160.py`):

- each class by outcome and reason (`score_0160.score`);
- every row that changed against the earlier read of the same rows: the 320's rows (`a59_`) against 0159's one read
  (`fr0159_stage`: the stage, without `CB_EVENT_WORDINGS`), the probe's (`p59_`) against the probe's read
  (`probe0159_noun`: no flag on). The served arm has no earlier read in its own arm: it is set against the same two;
- every answer that is not the store's (outcome other than right, with values), with its row and the store's value;
- each refusal with its path (the plans, the walks, a fetch, what the turn learned), from the read's history.

Read beside each row: `first` (no earlier turn of this read asked of the same person) -- a fact learned live on an
earlier turn is in the store for a later one.

    python validation/dev_read_0160.py --dir <the worktree's validation/logs> --out validation/logs/dev0160_<date>.json

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "builders"))
import fr_0159_score as F  # noqa: E402
import score_0160 as S  # noqa: E402

__wiring__ = "STANDALONE"

T = "2026-12-25"
SET = "$CUBBY_DATASETS/benches/event_0160/dev/set.jsonl"
EARLIER = {"a59_": f"fr0159_stage_{T}", "p59_": f"probe0159_noun_{T}"}


def history(path: pathlib.Path) -> dict:
    """question -> the read's turns of it, in order (a question asked twice keeps both)."""
    out = collections.defaultdict(list)
    for x in map(json.loads, path.open(encoding="utf-8")):
        out[x["question"]].append(x)
    return out


def path_of(turn: dict) -> list:
    nodes = (turn.get("graph") or {}).get("nodes") or []
    return [f"{n.get('kind')}: {n.get('label')}" for n in nodes if n.get("kind") in ("plan", "walk", "fetch", "answer")]


def earlier(logs: pathlib.Path) -> dict:
    out = {}
    for tag, name in EARLIER.items():
        for d in map(json.loads, (logs / f"{name}.jsonl").open(encoding="utf-8")):
            out[tag + d["id"]] = (name, d["rec"])
    return out


def arm(d: pathlib.Path, logs: pathlib.Path, a: str, qs: list, names, before: dict) -> dict:
    read = d / f"dev0160_{a}_{T}.jsonl"
    rows = {r["id"]: r for r in map(json.loads, read.open(encoding="utf-8"))}
    hist = history(read.with_name(read.name.replace(".jsonl", ".history.jsonl")))
    sc = S.score(qs, {i: {"rec": r["rec"]} for i, r in rows.items()}, names, a)
    seen, changed, not_store, refused = set(), [], [], []
    for q in qs:
        r, s = rows[q["id"]], sc["rows"][q["id"]]
        first = q["qid"] not in seen
        seen.add(q["qid"])
        name, b = before[q["id"]]
        was = F.score_row(q, b, names)["outcome"] if q.get("truth") else S.score_row(q, b, names)["outcome"]
        if (b.get("answer"), b.get("reason")) != (r["rec"].get("answer"), r["rec"].get("reason")):
            changed.append({"id": q["id"], "text": r["text"], "first": first, "against": name,
                            "was": [b.get("answer"), b.get("reason"), was],
                            "now": [r["rec"].get("answer"), r["rec"].get("reason"), s["outcome"]]})
        if s["values"] and s["outcome"] != "right":
            not_store.append({"id": q["id"], "text": r["text"], "said": s["values"], "outcome": s["outcome"],
                              "verified": r["rec"].get("verified"), "store": q.get("truth"), "first": first})
        if not s["values"]:
            turns = hist.get(r["text"]) or [{}]
            t = turns[0] if first or len(turns) == 1 else turns[-1]
            refused.append({"id": q["id"], "text": r["text"], "reason": r["rec"].get("reason"), "first": first,
                            "path": path_of(t), "learned": [x.get("fact") for x in t.get("learned") or []][:3]})
    return {"classes": sc["classes"], "kills": sc["kills"], "changed": changed, "not the store's": not_store,
            "refused": refused}


def main(argv=None) -> int:
    from cubbyllm.local_paths import expand
    from loop_wrongs_0150 import Store
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="the worktree's validation/logs")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    logs, d = pathlib.Path(__file__).resolve().parent / "logs", pathlib.Path(a.dir)
    qs = [json.loads(x) for x in open(expand(SET), encoding="utf-8")]
    names, before = Store().names, earlier(logs)
    out = {x: arm(d, logs, x, qs, names, before) for x in ("served", "stage")}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for x, v in out.items():
        print(f"== {x}: kills {len(v['kills'])}, changed {len(v['changed'])}, not the store's "
              f"{len(v['not the store' + chr(39) + 's'])}, refused {len(v['refused'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
