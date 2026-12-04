"""exp_0095_reference -- order 0095's addendum: the base against Pythia-410M (after as much text, and at its last
step) and SmolLM2-360M, on the book and on BLiMP, from the rows ``exp_0095_b2.py --run --arm hf`` wrote.

    python validation/exp_0095_reference.py --items <_b2_test/items.jsonl>

For each model and set: the score with its 95% bootstrap interval (``exp_0095_stats``), the per-token score beside
it, BLiMP by field; the repository, revision, commit, weights' SHA-256, parameters and tokens read. The verdicts are
the addendum's, pre-registered: "level" is overlapping intervals; above or below only when they do not overlap.
Writes ``validation/logs/exp_0095_reference_<date>.json`` (counts and scores only).

Wired: STANDALONE (order 0095's addendum).
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "validation")]

from exp_0095_b2 import rows_path  # noqa: E402
from exp_0095_stats import LOGS, blimp_parts, boot, read, summary  # noqa: E402

__wiring__ = "STANDALONE"

BASE_PARAMS, BASE_TOKENS = 576_000_000, 7.57e9          # the order: the 450M's total parameters; H-E5's two runs
MODELS = {                                               # label -> tokens read (the addendum, from the model cards)
    "pythia410m_step4000": 4_000 * 2_097_152,
    "pythia410m_step143000": 299.9e9,
    "smollm2_360m": 4e12,
}
CAVEATS = [
    "BLiMP is learned from little text: the BabyLM models, trained on 100M words, report about 85% (masked models, "
    "scored another way).",
    "The models' parameters differ.",
    "A summed log-probability is compared inside one model only, never across models.",
]


def part(rows: list[dict], blimp: bool) -> dict:
    out = dict(summary(rows), ci95=boot([r["right"] for r in rows]))
    if blimp:
        out["by_field"] = blimp_parts(rows)["by_field"]
    return out


def side(base: dict, ref: dict) -> str:
    """'above', 'below' or 'level' (the 95% intervals overlap)."""
    if base["ci95"][0] > ref["ci95"][1]:
        return "above"
    if base["ci95"][1] < ref["ci95"][0]:
        return "below"
    return "level"


def verdict(label: str, sides: dict) -> str:
    worst = "below" if "below" in sides.values() else "level" if "level" in sides.values() else "above"
    if label == "pythia410m_step4000":
        return ("after the same amount of text, Cubby's grammar is at least Pythia-410M's" if worst != "below" else
                "Cubby is not more token-efficient than Pythia-410M on this test")
    times = round(MODELS[label] / BASE_TOKENS)
    return (f"the same score on {times} times less text" if worst != "below" else
            "below: the gap, in points, is what the extra text buys here")


def build(items: str) -> dict:
    rep = {"order": "0095 addendum", "date": datetime.date.today().isoformat(), "caveats": CAVEATS,
           "base": {"parameters": BASE_PARAMS, "tokens_read": BASE_TOKENS}, "sets": {}, "models": {}, "verdicts": {}}
    for which in ("b2", "blimp"):
        got = read(rows_path(which, items, "base"))
        if got is None:
            continue
        base_rows = got[1]
        ids = {r["id"] for r in base_rows}
        rep["sets"][which] = {"base": part(base_rows, which == "blimp")}
        talk = read(rows_path(which, items, "talk"))
        if talk:
            rep["sets"][which]["talk"] = part(talk[1], which == "blimp")
        for label in MODELS:
            ref = read(rows_path(which, items, label))
            if ref is None:
                continue
            head, rows = ref
            assert {r["id"] for r in rows} <= ids, f"{label}/{which}: items the base did not read"
            same = [r for r in base_rows if r["id"] in {x["id"] for x in rows}]
            entry = part(rows, which == "blimp")
            if len(same) < len(base_rows):                   # a sample: the base on the same ids beside it
                entry["base_same_ids"] = part(same, which == "blimp")
            rep["sets"][which][label] = entry
            m = head.get("model", {})
            rep["models"][label] = {k: m.get(k) for k in ("repo", "revision", "commit", "sha256", "parameters")} | {
                "tokens_read": MODELS[label], "tokens_vs_base": round(MODELS[label] / BASE_TOKENS, 1)}
    for label in MODELS:
        sides = {}
        for which, arms in rep["sets"].items():
            if label in arms:
                sides[which] = side(arms[label].get("base_same_ids", arms["base"]), arms[label])
        if len(sides) == 2:
            rep["verdicts"][label] = {"sides": sides, "says": verdict(label, sides)}
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--items", required=True, help="the book's items.jsonl (its rows sit beside it)")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    rep = build(a.items)
    path = pathlib.Path(a.out or LOGS / f"exp_0095_reference_{rep['date']}.json")
    path.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    for which, arms in rep["sets"].items():
        for arm, v in arms.items():
            print(f"{which:6s} {arm:24s} {v['acc']:.4f} [{v['ci95'][0]:.4f}, {v['ci95'][1]:.4f}]  n {v['n']}")
    for label, v in rep["verdicts"].items():
        print(f"{label}: {v['sides']} -> {v['says']}")
    for c in CAVEATS:
        print("note:", c)
    print("->", path)


if __name__ == "__main__":
    main()
