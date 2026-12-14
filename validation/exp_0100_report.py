"""exp_0100_report -- order 0100's table, its H-E24 read and one plot a measure, from the scorer's rows.

Reads ``validation/logs/_exp_0100_<set>_<label>[_authors].rows.jsonl`` (``exp_0100_run.py``; BLiMP also 0095's
``_exp_0095_blimp_<label>.rows.jsonl``), ``_exp_0100_gen_<label>.jsonl`` and ``exp_0100_contam_<date>.json``.

Judging (``exp_0100_stats``): a pair is right when the keyed sentence's summed log p is strictly the higher; XNLI
by the highest sum (the harness's ``acc``); the book by the sum and by the sum over the option's bytes; QFrBLiMP's
``authors`` rows by the mean per token; bits a byte = total -log2 p over total bytes (beside it, a check and not the
gate: over the pieces the contamination scan found nothing of). Intervals: 2,000 bootstrap
draws (seed 100) over items (Wikipedia: over articles), percentile 95%. "Level" = overlapping intervals.

H-E24, English, at equal tokens (the order's Acceptance): the gate, the base at least level with Pythia-410M step
4,000 on BLiMP and on bits a byte; the kill, the base below step 3,000 on both with the intervals apart; the factor,
for each measure, the first Pythia step at least as good as the base, its tokens over the base's 7.57B.

  <python> validation/exp_0100_report.py [--plots]   -> validation/logs/exp_0100_<date>.json (+ .png a measure)

Wired: STANDALONE (order 0100's read).
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
LOGS = ROOT / "validation" / "logs"
PYTHIA_STEP_TOKENS = 2_097_152          # 1,024 sequences of 2,048 tokens (the Pythia paper)
STEPS = (1000, 2000, 3000, 4000, 8000, 16000, 32000, 64000, 143000)
BASE_TOKENS = 7.57e9                     # H-E5: 2.77B + 4.80B
MODELS = {"base": {"name": "Cubby base (base450m_cont)", "tokens": BASE_TOKENS, "fr_tokens": 0.58e9,
                   "params": 576_000_000, "source": "H-E5 (tokens); 0100 step 0 (French 7.7%); 0095 (parameters)"}}
MODELS |= {f"pythia410m_step{s}": {"name": f"Pythia-410M step {s:,}", "tokens": s * PYTHIA_STEP_TOKENS,
                                   "source": "the Pile; 2,097,152 tokens a step (the Pythia paper)"} for s in STEPS}
MODELS |= {"smollm2_360m": {"name": "SmolLM2-360M", "tokens": 4e12, "source": "its card: 4T"},
           "qwen25_05b": {"name": "Qwen2.5-0.5B", "tokens": 18e12,
                          "source": "the Qwen2.5 report (arXiv 2412.15115): 18T; the card gives none"},
           "croissant": {"name": "CroissantLLMBase (1.3B)", "tokens": 3e12, "fr_tokens": 1.5e12,
                         "source": "its card: 3T English and French, 1:1"},
           "lfm25_26b": {"name": "LFM2.5-2.6B", "tokens": 34e12, "source": "its card: ~34T"}}
MEASURES = ("blimp", "wiki_en", "wiki_fr", "qfrblimp", "multiblimp_fr", "xnli_en", "xnli_fr", "book")
PUBLISHED = {"qfrblimp": "85.97% for a 125M model trained on 92.47M French words (arXiv 2609.17435), not run here",
             "xnli_en": "chance 33.3%", "xnli_fr": "chance 33.3%"}


def rows_of(set_name: str, label: str, authors: bool = False) -> tuple[dict, list[dict]] | None:
    p = LOGS / f"_exp_0100_{set_name}_{label}{'_authors' if authors else ''}.rows.jsonl"
    if not p.exists() and set_name == "blimp":
        p = LOGS / f"_exp_0095_blimp_{label}.rows.jsonl"
    if not p.exists():
        return None
    lines = [json.loads(l) for l in open(p, encoding="utf-8")]
    return lines[0]["head"], lines[1:]


def score(set_name: str, label: str) -> dict | None:
    from exp_0100_stats import accuracy, bits_a_byte, overlap_ids
    got = rows_of(set_name, label)
    if got is None:
        return None
    head, rows = got
    if set_name.startswith("wiki_"):
        out = bits_a_byte(rows)
        seen = overlap_ids(set_name)       # beside the pre-registered read: the pieces the scan found nothing of
        if seen is not None:
            out["no_overlap"] = bits_a_byte([r for r in rows if str(r["id"]) not in seen])
    elif set_name == "book":
        out = accuracy(rows, "sum") | {"by_bytes": accuracy(rows, "byte")}
    else:
        out = accuracy(rows, "argmax" if set_name.startswith("xnli") else "sum")
    a = rows_of(set_name, label, authors=True)
    if a is not None:
        out["authors_way"] = accuracy(a[1], "token")
    return out | {"seconds": head.get("score_s"), "device": head.get("device"),
                  "parameters": (head.get("model") or {}).get("parameters")}


def level(a: dict, b: dict) -> bool:
    return a["ci95"][0] <= b["ci95"][1] and b["ci95"][0] <= a["ci95"][1]


def at_least(base: dict, other: dict, lower_better: bool) -> bool:
    """Is ``other`` at least as good as the base, by its point value?"""
    return other["value"] <= base["value"] if lower_better else other["value"] >= base["value"]


def he24(table: dict) -> dict:
    out = {}
    for m, lower in (("blimp", False), ("wiki_en", True)):
        b = table["base"].get(m)
        p3, p4 = (table.get(f"pythia410m_step{s}", {}).get(m) for s in (3000, 4000))
        if not (b and p3 and p4):
            out[m] = {"read": "not all rows yet"}
            continue
        better = (lambda x, y: x["ci95"][1] < y["ci95"][0]) if lower else (lambda x, y: x["ci95"][0] > y["ci95"][1])
        gate = level(b, p4) or better(b, p4)
        below3 = better(p3, b)
        first = next((s for s in STEPS if table.get(f"pythia410m_step{s}", {}).get(m)
                      and at_least(b, table[f"pythia410m_step{s}"][m], lower)), None)
        out[m] = {"base": b["value"], "step3000": p3["value"], "step4000": p4["value"], "gate_met": gate,
                  "below_step3000_apart": below3, "first_step_at_least_base": first,
                  "factor": round(first * PYTHIA_STEP_TOKENS / BASE_TOKENS, 3) if first else None}
        if "no_overlap" in b and "no_overlap" in p3 and "no_overlap" in p4:     # a check, not the gate
            b2, p32, p42 = b["no_overlap"], p3["no_overlap"], p4["no_overlap"]
            out[m]["no_overlap"] = {"base": b2["value"], "step3000": p32["value"], "step4000": p42["value"],
                                    "gate_met": level(b2, p42) or better(b2, p42), "below_step3000_apart": better(p32, b2)}
    both = [out[m].get("gate_met") for m in out]
    kill = [out[m].get("below_step3000_apart") for m in out]
    out["read"] = ("gate met on both" if all(both) else "killed: below step 3,000 on both, intervals apart"
                   if all(kill) else "mixed: measure by measure" if any(x is not None for x in both) else "pending")
    return out


def plot(table: dict, measure: str, path: pathlib.Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    xs = [(MODELS[f"pythia410m_step{s}"]["tokens"], table[f"pythia410m_step{s}"][measure])
          for s in STEPS if table.get(f"pythia410m_step{s}", {}).get(measure)]
    if xs:
        ax.plot([x for x, _ in xs], [v["value"] for _, v in xs], "-o", color="#888888", label="Pythia-410M steps")
    for k, row in table.items():
        if k.startswith("pythia") or not row.get(measure):
            continue
        v = row[measure]
        ax.errorbar([MODELS[k]["tokens"]], [v["value"]], yerr=[[v["value"] - v["ci95"][0]], [v["ci95"][1] - v["value"]]],
                    fmt="o", label=MODELS[k]["name"])
    ax.set_xscale("log")
    ax.set_xlabel("tokens read (log)")
    ax.set_ylabel("bits a byte (lower is better)" if measure.startswith("wiki") else "accuracy")
    ax.set_title(f"0100: {measure}")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plots", action="store_true")
    a = ap.parse_args(argv)
    table = {k: {m: s for m in MEASURES if (s := score(m, k))} for k in MODELS}
    table = {k: v for k, v in table.items() if v}
    date = time.strftime("%Y-%m-%d")
    from exp_0100_stats import crows_check, contamination, generation
    out = {"order": "0100", "date": date, "models": {k: MODELS[k] for k in table}, "table": table,
           "he24": he24(table), "scorer_check": crows_check(), "contamination": contamination(),
           "generation": generation(list(table)), "published_beside": PUBLISHED,
           "always": ["The base is one training run: there is no run-to-run spread.",
                      "The models' parameters differ.", "The other models' corpora were not scanned."]}
    p = LOGS / f"exp_0100_{date}.json"
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if a.plots:
        for m in MEASURES:
            if any(m in r for r in table.values()):
                plot(table, m, LOGS / f"exp_0100_{m}_{date}.png")
    print(json.dumps(out["he24"], indent=1))
    print("->", p.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
