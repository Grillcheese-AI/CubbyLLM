"""range_0105 -- order 0105, step 2: the talk seat's range, counted from the drafts (text only, at home).

    python validation/range_0105.py --drafts <drafts.jsonl> [more ...] [--pools <0104 pool.jsonl> ...]
        [--no-training] [--out validation/logs/range_0105_<date>.json]

A run is one file of ``range_draft_0105.py`` (one version, one shape) or one of 0104's served pools (its kept drafts,
after the cap's cut, as the card drew them). For each run, over its **finished** drafts (one full sentence at least
after the cut: ``talk_cap.cut_back``; the others are counted apart and left out of every measure):
- ``top10_opening_share``: the drafts whose opening (the first three words, folded) is one of the run's ten most
  common;
- ``openings_per_100``: different openings per 100 finished drafts;
- ``likeness``: per turn, the mean Jaccard overlap of the word 3-grams of each pair of its finished drafts; then the
  mean over turns with two or more;
- ``habits``: ends on a question; "I don't have" / "Je n'ai pas"; "what's on your mind"; each beside its rate in
  that version's training answers (talk_v3a: its own rows; Q, H, A: their curve files; A2: A's);
- ``label_word``: a draft holding the turn's ``They seem:`` word (the ``rows`` shape only).

The decision the order fixes before the read: **the training narrows the seat** when the base's openings per 100 on
the ``rows`` shape are at least 1.5 times A's (``talk_curve_A``). The log holds counts and rates only, no text.

Wired: STANDALONE (order 0105's count).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import itertools
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cubbyllm.speech.talk_cap import cut_back  # noqa: E402

__wiring__ = "STANDALONE"
LINE = 1.5
HABITS = {"ends_on_a_question": re.compile(r"\?[^\w.!?…]*$"),
          "i_dont_have": re.compile(r"\bI don['’]t have\b|\bje n['’]ai pas\b", re.I),
          "whats_on_your_mind": re.compile(r"\bwhat(?:['’]s| is) on your mind\b", re.I)}
TRAINING = {"talk_v3a": "talk_v3a.jsonl", "talk_curve_Q": "chat_0079_curve/curve_Q.jsonl",
            "talk_curve_H": "chat_0079_curve/curve_H.jsonl", "talk_curve_A": "chat_0079_curve/curve_A.jsonl",
            "talk_curve_A2": "chat_0079_curve/curve_A.jsonl"}
ORDER = ["base", "talk_v3a", "talk_curve_Q", "talk_curve_H", "talk_curve_A", "talk_curve_A2"]


def words(text: str) -> list[str]:
    return re.sub(r"[^\w\s']|_", " ", (text or "").lower().replace("’", "'")).split()


def opening(text: str) -> tuple:
    return tuple(words(text)[:3])


def finished(text) -> bool:
    return bool(text) and cut_back(text) is not None


def grams(text: str) -> set:
    w = words(text)
    return {tuple(w[i:i + 3]) for i in range(len(w) - 2)}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if (a or b) else 1.0


def habit_rates(texts) -> dict:
    texts = list(texts)
    n = max(1, len(texts))
    return {k: round(sum(bool(rx.search(t.strip())) for t in texts) / n, 4) for k, rx in HABITS.items()}


def holds_label(text: str, seems) -> bool:
    keys = {w for w in words(str(seems or "")) if len(w) >= 3}
    return bool(keys) and bool(keys & set(words(text)))


def measure(turns: list[dict]) -> dict:
    """``turns``: [{id, seems, drafts: [text or None]}] -> the run's measures (finished drafts only)."""
    fin, unfinished, likes, label, label_n = [], 0, [], 0, 0
    for t in turns:
        ok = [d for d in t["drafts"] if finished(d)]
        unfinished += len(t["drafts"]) - len(ok)
        fin += ok
        if len(ok) >= 2:
            likes.append(sum(jaccard(grams(a), grams(b)) for a, b in itertools.combinations(ok, 2))
                         / (len(ok) * (len(ok) - 1) / 2))
        if t.get("seems"):
            label_n += len(ok)
            label += sum(holds_label(d, t["seems"]) for d in ok)
    opens = collections.Counter(opening(d) for d in fin)
    top = {o for o, _ in opens.most_common(10)}
    n = max(1, len(fin))
    return {"turns": len(turns), "drafts": len(fin) + unfinished, "finished": len(fin), "unfinished": unfinished,
            "top10_opening_share": round(sum(opening(d) in top for d in fin) / n, 4),
            "openings_per_100": round(100 * len(opens) / n, 2),
            "likeness": round(sum(likes) / len(likes), 4) if likes else None, "likeness_turns": len(likes),
            "habits": habit_rates(fin),
            "label_word": round(label / label_n, 4) if label_n else None, "label_drafts": label_n,
            "top_openings_counts": [c for _, c in opens.most_common(10)]}


def read_drafts(path) -> tuple[str, str, list[dict]]:
    rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    version, shape = rows[0]["version"], rows[0]["shape"]
    assert all((r["version"], r["shape"]) == (version, shape) for r in rows), f"{path}: one version and shape a file"
    return version, shape, [{"id": r["id"], "seems": r.get("seems") if shape == "rows" else None,
                              "drafts": [d.get("cut") for d in r["drafts"]]} for r in rows]


def read_pool(path) -> list[dict]:
    out = []
    for line in open(path, encoding="utf-8"):
        if line.strip():
            conv = json.loads(line)
            for n, t in enumerate(conv["turns"], 1):
                out.append({"id": f"{conv['id']}:{n}", "seems": None, "drafts": [d["text"] for d in t["drafts"]]})
    return out


def training_rates(versions) -> dict:
    from cubbyllm.local_paths import data_dir
    out, done = {}, {}
    for v in versions:
        rel = TRAINING.get(v)
        if rel is None:
            continue
        if rel not in done:
            done[rel] = habit_rates(json.loads(l)["answer"] for l in open(data_dir(rel), encoding="utf-8")
                                    if l.strip())
        out[v] = done[rel]
    return out


def decide(runs: dict) -> dict:
    base, a = runs.get(("base", "rows")), runs.get(("talk_curve_A", "rows"))
    if not (base and a):
        return {"narrows": None, "why": "the base or A on the rows shape is missing"}
    ratio = base["openings_per_100"] / max(1e-9, a["openings_per_100"])
    return {"narrows": ratio >= LINE, "base_openings_per_100": base["openings_per_100"],
            "a_openings_per_100": a["openings_per_100"], "ratio": round(ratio, 3), "line": LINE,
            "step_3": "runs" if ratio >= LINE else "does not run (the base is narrow too)"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--drafts", nargs="*", default=[])
    ap.add_argument("--pools", nargs="*", default=[])
    ap.add_argument("--no-training", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "validation" / "logs" /
                                         f"range_0105_{datetime.date.today().isoformat()}.json"))
    a = ap.parse_args(argv)
    runs = {}
    for p in a.drafts:
        version, shape, turns = read_drafts(p)
        runs[(version, shape)] = measure(turns)
    pools = {pathlib.Path(p).stem: measure(read_pool(p)) for p in a.pools}
    rates = {} if a.no_training else training_rates({v for v, _ in runs} | {"talk_v3a", "talk_curve_A",
                                                                             "talk_curve_A2"})
    rep = {"order": "0105", "date": datetime.date.today().isoformat(),
           "runs": {f"{v}/{s}": {**m, "training_habits": rates.get(v)}
                    for (v, s), m in sorted(runs.items(), key=lambda x: (x[0][1], ORDER.index(x[0][0])
                                                                         if x[0][0] in ORDER else 99))},
           "pools_0104": pools, "training_habits": rates, "decision": decide(runs)}
    pathlib.Path(a.out).write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    for k, m in rep["runs"].items():
        print(f"{k:28s} fin {m['finished']:4d}/{m['drafts']:4d}  top10 {m['top10_opening_share']:.3f}  "
              f"open/100 {m['openings_per_100']:6.2f}  like {m['likeness']}  {m['habits']}")
    for k, m in pools.items():
        print(f"pool {k:23s} fin {m['finished']:4d}/{m['drafts']:4d}  top10 {m['top10_opening_share']:.3f}  "
              f"open/100 {m['openings_per_100']:6.2f}  like {m['likeness']}  {m['habits']}")
    print("decision:", rep["decision"], "->", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
