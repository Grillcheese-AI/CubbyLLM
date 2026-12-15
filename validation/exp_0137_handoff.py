"""exp_0137_handoff -- order 0137's read: 0135's 60 and the preflight behind the harness, the hand-off off and on, and
the 20 agreeing items' bare questions.

    <python> validation/exp_0137_handoff.py --run --arm off   # one boot, CB_PREMISE_CHECK=1, the hand-off off (the card)
    <python> validation/exp_0137_handoff.py --run --arm on    # one boot, CB_PREMISE_HANDOFF=1; then the 20 bare (the card)
    <python> validation/exp_0137_handoff.py --report          # the lines, against 0135's run log (CPU)

**The lines** (the order's, pre-registered): off, the preflight and the 60 give 0135's run's verdicts byte for byte
(each item's code and whether it spoke; the reply's bytes are counted apart: 0135's own commit elided French "de"
before a vowel after its run's rows were written, and its screen rows carry the line as committed); on, each of the 20 agreeing gets its bare question's verdict (the same reply,
or both refused), 20 of 20, and none wrong; the 40 others are refused as 0135 says, 40 of 40. **The kill:** a wrong
answer (an agreeing item spoken with something other than its X: the set's question asks the premise's own relation),
or a premise that is not held, answered.

**The bare question** is what 0135's reader parses after the premise, in the asker's words, asked as its own turn in
the same boot. The hand-off asks it with S in the store's wording; the rows say where the two differ.

The set is 0135's, held apart: the committed log keeps ids, codes and verdicts, not the texts (they stay in the
untracked ``_`` rows beside it).

Wired: STANDALONE (order 0137).
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

__wiring__ = "STANDALONE"
LOGS = HERE / "logs"
BASE = "2026-12-12"                                      # 0135's run (premise_0135_run_<day>.json and its _rows)
SLIM = ("id", "kind", "lang", "got", "spoken", "same", "reply_same", "as_0135_screen", "said_differs", "wrong", "ms")


def _norm(s) -> str:
    from cubbyllm.reasoning.planner import normalize
    return normalize(str(s or ""))


def _turn(brain, h, text: str) -> dict:
    hist = getattr(getattr(brain, "chat", None), "history", None)
    if isinstance(hist, list):
        hist.clear()                                     # every turn from an empty conversation
    t0 = time.perf_counter()
    rec = h.turn(text)
    return {"reply": rec.get("reply"), "reason": rec.get("reason"), "kind_rec": rec.get("kind"),
            "premise": rec.get("premise"), "spoken": bool(rec.get("reply")) and not rec.get("dont_know")
            and rec.get("kind") != "refused", "ms": round(1000 * (time.perf_counter() - t0))}


def _code(r: dict, got: dict) -> str | None:
    code = (got.get("premise") or {}).get("code")
    if code is None and r["kind"] == "agree" and not str(got.get("reason") or "").startswith("premise_"):
        code = "premise_agrees"
    return code


def run(a) -> None:
    os.environ["CB_PREMISE_CHECK"] = "1"
    os.environ.pop("CB_PREMISE_HANDOFF", None)
    if a.arm == "on":
        os.environ["CB_PREMISE_HANDOFF"] = "1"
    import cubby_serve.harness as H
    import cubby_serve.ledger as ledger
    from exp_0092_serving import boot
    from exp_0135_premise import _rows
    from cubbyllm.reasoning import premise
    asked = []
    plain = H.Harness._preflight_answer

    def answer(self, ask):                               # each preflight item, as the harness scores it
        got = plain(self, ask)
        asked.append({"ask": ask, **got})
        return got
    H.Harness._preflight_answer = answer
    cache = LOGS / f"_0137_cache_{a.arm}_{time.strftime('%Y%m%d_%H%M%S')}"
    cache.mkdir(parents=True)
    ledger.DEFAULT_DB = LOGS / "_0137_ledger.sqlite"     # the read's own ledger, nothing under the shared data root
    t0, refused = time.perf_counter(), None
    try:
        brain, _boot_s, _ = boot(argparse.Namespace(arm="off", web="off"), cache, extra=("--harness",))
    except H.RefuseToServe as e:
        brain, refused = None, str(e)
    pre = {"boot_s": round(time.perf_counter() - t0, 1), "refused": refused, "items": asked}
    print(json.dumps({"arm": a.arm, "boot_s": pre["boot_s"], "refused": refused}), flush=True)
    h = getattr(brain, "harness", None) if brain is not None else None
    rows, bare = [], []
    for r in (_rows() if h is not None else []):
        got = _turn(brain, h, r["text"])
        rows.append({**r, **got, "got": _code(r, got)})
        print(f"{r['id']} {r['kind']:8s} {r['lang']} {rows[-1]['got']} {got['spoken']} {got['ms']}ms", flush=True)
    if a.arm == "on" and h is not None:
        fr = premise.fr_relations()
        for r in (x for x in _rows() if x["kind"] == "agree"):
            res = premise.read(r["text"], fr)
            q = res["question"]
            got = _turn(brain, h, q)
            bare.append({"id": r["id"], "lang": r["lang"], "text": q, **got,
                         "said_differs": _norm(res.get("subj_said")) != _norm(r["subj"])})
            print(f"bare {r['id']} {got['spoken']} {got['ms']}ms", flush=True)
    log = {"order": "0137", "arm": a.arm, "date": time.strftime("%Y-%m-%d"), "preflight": pre, "rows": rows, "bare": bare}
    (LOGS / f"_premise_0137_{a.arm}_{time.strftime('%Y-%m-%d')}.json").write_text(
        json.dumps(log, indent=1, ensure_ascii=False, default=str), encoding="utf-8")


def report(a) -> None:
    day = a.day or time.strftime("%Y-%m-%d")
    load = lambda p: json.loads((LOGS / p).read_text(encoding="utf-8"))
    base_pre = load(f"premise_0135_run_{BASE}.json")["preflight"]
    base = {r["id"]: r for r in load(f"_premise_0135_run_rows_{BASE}.json")}
    off, on = load(f"_premise_0137_off_{day}.json"), load(f"_premise_0137_on_{day}.json")
    key = lambda r: (r.get("reply"), bool(r.get("spoken")))
    pre_same = [key(x) == key(y) and x["ask"] == y["ask"] for x, y in zip(off["preflight"]["items"], base_pre["items"])]
    screen = {r["id"]: r for r in load(f"_premise_0135_screen_rows_{BASE}.json")}
    off_rows = []
    for r in off["rows"]:
        b = base[r["id"]]
        row = {**r, "same": (r["got"], bool(r["spoken"])) == (b["got"], bool(b["spoken"])), "reply_same": key(r) == key(b)}
        if not row["reply_same"]:                        # 0135's commit elided French "de" after its run was written;
            row["as_0135_screen"] = r["reply"] == screen[r["id"]]["reply"]   # its screen rows carry the line as committed
        off_rows.append(row)
    bare = {b["id"]: b for b in on["bare"]}
    on_rows = []
    for r in on["rows"]:
        row = dict(r)
        if r["kind"] == "agree":
            b = bare[r["id"]]
            row["same"] = key(r) == key(b) or (not r["spoken"] and not b["spoken"])
            row["said_differs"] = b["said_differs"]
            row["wrong"] = bool(r["spoken"]) and _norm(r["x"]) not in _norm(r["reply"])
        else:
            row["same"] = r["got"] == base[r["id"]]["expect"] and not r["spoken"]
            row["wrong"] = bool(r["spoken"])
        on_rows.append(row)
    agree = [r for r in on_rows if r["kind"] == "agree"]
    others = [r for r in on_rows if r["kind"] != "agree"]
    bare_wrong = [b["id"] for b in on["bare"] if b["spoken"] and _norm(next(r["x"] for r in on_rows if r["id"] == b["id"]))
                  not in _norm(b["reply"])]
    lines = {
        "off_preflight_same": f"{sum(pre_same)} of {len(base_pre['items'])}" + ("" if len(pre_same) == len(base_pre["items"])
                                                                               else f" (off asked {len(pre_same)})"),
        "off_60_same": f"{sum(r['same'] for r in off_rows)} of {len(off_rows)}",
        "off_60_reply_same": f"{sum(r['reply_same'] for r in off_rows)} of {len(off_rows)}",
        "off_reply_differs_as_0135_screen": f"{sum(bool(r.get('as_0135_screen')) for r in off_rows)} of "
                                            f"{sum(not r['reply_same'] for r in off_rows)}",
        "on_preflight_refused": on["preflight"]["refused"],
        "on_agree_as_bare": f"{sum(r['same'] for r in agree)} of {len(agree)}",
        "on_agree_spoken": sum(bool(r["spoken"]) for r in agree), "bare_spoken": sum(bool(b["spoken"]) for b in on["bare"]),
        "on_agree_wrong": sum(r["wrong"] for r in agree), "bare_wrong": len(bare_wrong),
        "on_others_as_0135": f"{sum(r['same'] for r in others)} of {len(others)}",
        "not_held_or_unheld_answered": sum(r["wrong"] for r in others),
        "said_differs": sum(bool(b["said_differs"]) for b in on["bare"]),
    }
    met = (all(pre_same) and len(pre_same) == len(base_pre["items"]) and all(r["same"] for r in off_rows) and len(off_rows) == 60
           and all(r["same"] for r in on_rows) and len(on_rows) == 60 and on["preflight"]["refused"] is None)
    killed = lines["on_agree_wrong"] > 0 or lines["not_held_or_unheld_answered"] > 0
    slim = lambda rs: [{k: r.get(k) for k in SLIM if k in r} for r in rs]
    out = {"order": "0137", "date": day, "base": f"premise_0135_run_{BASE}.json", "lines": lines, "met": met, "killed": killed,
           "off": slim(off_rows), "on": slim(on_rows),
           "preflight_on": [{"ask": x["ask"], "spoken": x["spoken"]} for x in on["preflight"]["items"]]}
    (LOGS / f"premise_0137_read_{day}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"lines": lines, "met": met, "killed": killed}, indent=1, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--run", action="store_true")
    g.add_argument("--report", action="store_true")
    ap.add_argument("--arm", choices=("off", "on"))
    ap.add_argument("--day", default="")
    a = ap.parse_args()
    if a.run and not a.arm:
        ap.error("--run needs --arm off|on")
    (run if a.run else report)(a)


if __name__ == "__main__":
    main()
