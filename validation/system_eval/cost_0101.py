"""validation/system_eval/cost_0101.py -- order 0101 step 5: what the refusals cost, from measured numbers and published
prices only. No model is called.

The inputs, each stated beside the number it makes:
  the records    an arm's records (``run_c.py``), a set at a time: spoken, refused, the verdict after the read
                 (``read_0101``: a wrong or debatable spoken answer), and each question's measured wall time
  --seat-s       the programs seat's seconds a call, measured elsewhere and cited (the replay seat costs nothing, so
                 a replayed run's wall time leaves the 450M out); added once per question the seat was handed
  --watts        the machine's draw while answering, in watts (measured, or a rating said to be one), and
  --rate         the electricity rate a kWh, in the prices' currency, with its source: the local cost of a question
                 is its seconds x watts x rate. Hardware written off over a time is not folded in (``--note`` says so)
  --prices       a JSON list [{model, in_per_mtok, out_per_mtok, source, read_on}]: the list prices of the models
                 0054's F arm names, read from their price pages on the day (Cowork reads them and cites them)
The frontier's price for a question: its tokens in and an answer of the gold's length out. Tokens are counted with
Cubby's own tokenizer (the 128k byte-level BPE) as a stand-in for each model's own, which none of them ships with
this machine; characters / 4 is printed beside it. No system prompt is counted for either side.

Per set and model, with c the local cost over the frontier's, r the share refused and w the share spoken wrong:
  answered     the advantage on the questions Cubby answers itself: the frontier's price for them over the local
               cost of them plus the frontier's price again for each wrong one (a wrong answer is a cost, never a
               saving), printed with the answered share
  blended      1 / (c + r + w): every question costs its local time; each refusal and each wrong answer is paid at
               the frontier's price
  the curve    the blended advantage against the refusal rate at today's c and w, with today's point, and the
               refusal rate that 10 times and 100 times need (none, when c + w alone is past it)
  at most      1 / (r + w), printed without prices: whatever the local side costs (c >= 0), the blended advantage
               is no higher

    python validation/system_eval/cost_0101.py --records <c_*.jsonl> ... --reads <read json> --prices P --watts W
        --rate R --seat-s S [--out <json>]

Wired: STANDALONE (order 0101's harness).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VAL = os.path.dirname(HERE)
for _p in (VAL, os.path.dirname(VAL)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__wiring__ = "STANDALONE"

CURVE = (0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 0.99, 1.0)


def tokenizer():
    from tokenizers import Tokenizer
    from cubbyllm.local_paths import value
    return Tokenizer.from_file(os.path.join(value("CUBBY_MODELS"), "base450m", "grilly", "tokenizer.json"))


def tokens(tok, text: str) -> tuple[int, int]:
    """(Cubby's BPE count, characters / 4) of a text."""
    text = str(text or "")
    return len(tok.encode(text).ids), max(1, round(len(text) / 4))


def needed(c: float, w: float, times: float) -> float | None:
    """The refusal rate at which 1 / (c + r + w) reaches ``times``; None when c + w alone is past it."""
    r = 1.0 / times - c - w
    return round(r, 4) if r >= 0 else None


def one_set(recs: list[dict], wrong_ids: set, tok, prices: list[dict], watts: float, rate: float, seat_s: float,
            asked_back: set = frozenset()) -> dict:
    n = len(recs)
    spoken = [r for r in recs if r.get("spoken") and r["id"] not in asked_back]     # a namesake asked back: refused
    wrong = [r for r in spoken if r["id"] in wrong_ids]
    secs = [float(r.get("wall_s") or 0.0) + (seat_s if r.get("prompt") else 0.0) for r in recs]
    local = [s * watts * rate / 3_600_000.0 for s in secs]                    # seconds x W x rate per kWh
    toks = {r["id"]: (tokens(tok, r["question"]), tokens(tok, (r.get("golds") or [""])[0])) for r in recs}
    out = {"n": n, "spoken": len(spoken), "wrong": len(wrong), "refused_share": round((n - len(spoken)) / max(1, n), 4),
           "answered_share": round(len(spoken) / max(1, n), 4), "wrong_share": round(len(wrong) / max(1, n), 4),
           "blended_at_most": round(n / max(1, n - len(spoken) + len(wrong)), 3),      # 1 / (r + w): any price, c >= 0
           "seconds": {"mean": round(sum(secs) / max(1, n), 3), "walk_mean": round(sum(float(r.get("wall_s") or 0) for r in recs) / max(1, n), 3),
                       "seat_calls": sum(1 for r in recs if r.get("prompt"))},
           "local_cost_mean": sum(local) / max(1, n),
           "tokens_mean": {"in_bpe": round(sum(t[0][0] for t in toks.values()) / max(1, n), 1),
                           "in_chars4": round(sum(t[0][1] for t in toks.values()) / max(1, n), 1),
                           "out_bpe": round(sum(t[1][0] for t in toks.values()) / max(1, n), 1),
                           "out_chars4": round(sum(t[1][1] for t in toks.values()) / max(1, n), 1)}, "models": {}}
    by_id = {r["id"]: (r, l) for r, l in zip(recs, local)}
    for p in prices:
        f = {i: (t[0][0] * p["in_per_mtok"] + t[1][0] * p["out_per_mtok"]) / 1e6 for i, t in toks.items()}
        F = sum(f.values()) / max(1, n)
        L = out["local_cost_mean"]
        c = L / F if F else None
        cost_answered = sum(by_id[r["id"]][1] for r in spoken) + sum(f[r["id"]] for r in wrong)
        r_share, w_share = out["refused_share"], out["wrong_share"]
        m = {"frontier_mean": F, "c": c,
             "answered": round(sum(f[r["id"]] for r in spoken) / cost_answered, 1) if spoken and cost_answered else None,
             "blended": round(1.0 / (c + r_share + w_share), 3) if c is not None else None}
        if c is not None:
            m["curve"] = {str(x): round(1.0 / (c + x + w_share), 3) for x in CURVE}
            m["refusals_for_10x"], m["refusals_for_100x"] = needed(c, w_share, 10), needed(c, w_share, 100)
        out["models"][p["model"]] = m
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", action="append", required=True, help="an arm's c_*.jsonl (one a set)")
    ap.add_argument("--wrong", default=None, help="read_0101's json: its wrong and debatable spoken ids count as wrong, "
                    "its asked-back ids as refused (today's arm only: the then_* keys are left out)")
    ap.add_argument("--prices", required=True)
    ap.add_argument("--watts", type=float, required=True)
    ap.add_argument("--rate", type=float, required=True, help="the price of a kWh, in the prices' currency")
    ap.add_argument("--seat-s", type=float, required=True, help="the programs seat's seconds a call (cited)")
    ap.add_argument("--note", default="", help="the sources of watts, rate and seat-s, stated in the output")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    prices = json.load(open(a.prices, encoding="utf-8"))
    wrong_ids, asked_back = set(), set()
    if a.wrong:
        d = json.load(open(a.wrong, encoding="utf-8"))
        wrong_ids = {i for k, v in d.get("wrong_ids", {}).items() if not k.startswith("then_") for i in v}
        asked_back = {i for k, v in d.get("asked_back_ids", {}).items() if not k.startswith("then_") for i in v}
    tok = tokenizer()
    res = {"inputs": {"watts": a.watts, "rate": a.rate, "seat_s": a.seat_s, "note": a.note, "prices": prices,
                      "tokens": "Cubby's 128k byte-level BPE as a stand-in for each model's tokenizer; chars/4 beside it"},
           "sets": {}}
    for path in a.records:
        recs = [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
        res["sets"][recs[0]["bench"] if recs else os.path.basename(path)] = one_set(recs, wrong_ids, tok, prices, a.watts,
                                                                                    a.rate, a.seat_s, asked_back)
    text = json.dumps(res, indent=1, ensure_ascii=False)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main()
