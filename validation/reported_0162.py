"""validation/reported_0162.py -- order 0162's "reported, no line" on the two acceptance reads, beside `score_0162`'s
files (which hold the lines, the kills, the classes, the unseen by wording and the refusals by reason):

- **changed facts by id** (the scorer's "changed": a value the loop fetched live that is not the store's);
- **the source's errors**: the reads' network counts summed, the rows retried, the rows with no answer for the network;
- **the times**: the turns', the undo's before each first-ask row, the mark's;
- **answers from the wiki world**: a verified answer whose trace is a wiki-world fact ("X is the birthplace of Y", the
  nouns the world loads BORN_IN, BORN_ON and DIED_ON as; DIED_IN's "place of death" is P20's own label, left out);
- **the chat route**: rows the board sent to talk (`kind` "chat": no ask, so no refusal reason), by wording, and
  whether a reply holds a year or the truth's name;
- **the elision rows** (Cowork, 01:25): the French unseen rows whose "de" stands before a vowel or "h", beside the
  same wordings' other rows;
- **the diagnostic turn** (Cowork, 01:49; never scored): one row read flag off, its path beside the flag-on one.

    python validation/reported_0162.py <set.jsonl> --logs validation/logs --diag <diag read.jsonl> --row <id> --out <json>

Wired: STANDALONE (validation).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import statistics
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parent / "builders")]

__wiring__ = "STANDALONE"

T = "2026-12-26"
WIKI = re.compile(r" is the (birthplace|birth date|death date) of ")
ELIDED = re.compile(r"\bde [AEIOUYÉÈÂÎÔaeiouyéèâîôHh]")
FRENCH = ("unseen_04", "unseen_05", "unseen_06", "unseen_07")
PATH = ("plan", "aliased", "seed", "answer", "verified", "reason", "trace", "learned")


def jsonl(p: pathlib.Path) -> list:
    return [json.loads(x) for x in p.open(encoding="utf-8") if x.strip()]


def history(read: pathlib.Path) -> dict:
    h = read.with_name(read.name.replace(".jsonl", ".history.jsonl"))
    return {d.get("question"): d for d in jsonl(h)} if h.exists() else {}


def names_of(q: dict) -> list:
    t = q.get("truth")
    return [n for n in (t.get("names") or [])] if isinstance(t, dict) else [str(t)]


def arm(qs: dict, rows: list, hist: dict, outcome) -> dict:
    out = {r["id"]: outcome(qs[r["id"]], r["rec"]) for r in rows}
    net = collections.Counter()
    for r in rows:
        net.update(r["net"])
    t = [r["t_s"] for r in rows]
    undo = [r["before"]["undo_s"] for r in rows if "undo_s" in (r.get("before") or {})]
    wiki = [{"id": r["id"], "answer": r["rec"].get("answer"), "outcome": out[r["id"]]} for r in rows
            if r["rec"].get("verified") and any(WIKI.search(x) for x in (hist.get(r["text"]) or {}).get("trace") or [])]
    chat = collections.Counter(qs[r["id"]].get("wording") or r["id"].rsplit("_", 1)[0] for r in rows
                               if r["rec"].get("kind") == "chat")
    said = [r["id"] for r in rows if r["rec"].get("kind") == "chat" and (
        re.search(r"\b1[0-9]{3}\b|\b20[0-9]{2}\b", r["rec"].get("reply") or "") or
        any(n and n.lower() in (r["rec"].get("reply") or "").lower() for n in names_of(qs[r["id"]])))]
    el = {i for i in out if i.startswith(FRENCH) and ELIDED.search(qs[i]["text"])}
    return {
        "rows": len(rows),
        "changed": sorted(i for i, o in out.items() if o == "changed"),
        "source": {**dict(net), "rows_retried": sum(r["tries"] > 1 for r in rows),
                   "no_answer_for_the_network": sum(r.get("network") == "no_answer" for r in rows)},
        "times": {"turns_min": round(sum(t) / 60, 1), "turn_mean_s": round(statistics.mean(t), 2), "turn_max_s": max(t),
                  "undo": {"n": len(undo), "mean_s": round(statistics.mean(undo), 2) if undo else None,
                           "max_s": max(undo) if undo else None},
                  "mark_s": [r["before"]["mark_s"] for r in rows if "mark_s" in (r.get("before") or {})]},
        "wiki_world_answers": wiki,
        "chat_route": {"rows": dict(chat), "a value in the reply": said},
        "elision": {"rows": len(el), "outcomes": dict(collections.Counter(out[i] for i in el)),
                    "the same wordings' other rows": dict(collections.Counter(
                        o for i, o in out.items() if i.startswith(FRENCH) and i not in el))},
    }


def main(argv=None) -> int:
    import score_0162 as S
    from loop_wrongs_0150 import Store
    ap = argparse.ArgumentParser()
    ap.add_argument("set")
    ap.add_argument("--logs", required=True)
    ap.add_argument("--diag", required=True, help="the diagnostic read (one row, flag off)")
    ap.add_argument("--row", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    names = Store().names
    qs = {q["id"]: q for q in jsonl(pathlib.Path(a.set))}
    outcome = lambda q, rec: S.score_row(q, rec, names)["outcome"]  # noqa: E731
    logs, res = pathlib.Path(a.logs), {}
    for name in ("served", "stage"):
        read = logs / f"acc0162_{name}_{T}.jsonl"
        res[name] = arm(qs, jsonl(read), history(read), outcome)
    diag, on = pathlib.Path(a.diag), logs / f"acc0162_served_{T}.jsonl"
    d_row = next(r for r in jsonl(diag) if r["id"] == a.row)
    o_row = next(r for r in jsonl(on) if r["id"] == a.row)
    text = qs[a.row]["text"]
    res["diagnostic turn"] = {
        "row": a.row, "text": text, "never scored": True,
        "flag off": {"net": d_row["net"], **{k: (history(diag).get(text) or {}).get(k) for k in PATH}},
        "flag on (the served read)": {"net": o_row["net"], **{k: (history(on).get(text) or {}).get(k) for k in PATH}},
    }
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=1, ensure_ascii=False)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
