"""validation/regression_0179.py -- order 0179's regression, row by row: each set read like ``reg0177_<set>`` with
``CB_GROUND_WHOLE=1`` added (`bench_0179`), against ``reg0177_<set>``.

The kill (0179's Acceptance), each line by row:
- **a right certified answer lost** and **a new certified wrong**: `regression_0166.bench`, as 0177's regression
  counted them (placed by cause by `regression_0170.annotate`);
- **a spoken reply that changes when its old wording held only whole tokens.** Every reply whose words changed is
  listed with its old and new wording and one of:
  - *the old wording held a token only inside a longer word*: `chat_check` on the old wording, with the record at
    the old read's commit, its turn and the last four talk exchanges of the old read, passes with the substring test
    and refuses with ``CB_GROUND_WHOLE=1``; the tokens, and the word and line that held each;
  - *an earlier reply in the window changed*: the old wording held only whole tokens, but one of the four talk
    exchanges before it changed, so the drafts were made from another conversation;
  - *the old wording held only whole tokens*: the kill line. A row that is not a talk row (an ask's words) is listed
    here too, with its kind: the flag reaches only `grounded_prose`.

    python validation/regression_0179.py --pair <new> <old> --set <set.jsonl> [...] --out <json>

Wired: STANDALONE (validation; reads logs only).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation"), str(ROOT / "validation" / "builders")]
import count_0179 as K  # noqa: E402
import regression_0166 as G  # noqa: E402
import regression_0170 as V  # noqa: E402

__wiring__ = "STANDALONE"

WINDOW = 4


def _meta(path: str) -> dict:
    p = pathlib.Path(path[:-len(".jsonl")] + ".meta.json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def old_wording(reply: str, turn: str, ctx: list, env: dict, record: dict | None) -> dict:
    """What `chat_check` made of the old wording: held by the substring test, and what whole-word holding refuses."""
    from cubbyllm.reasoning.ask_words import grounded_prose
    from cubbyllm.reasoning.opener_view import opener_view
    with K.setting(env, record, grounded_prose) as R:
        ok_sub, why_sub = R.chat_check(reply, turn, ctx)
        facts = R.lines() + [turn] + ctx
        os.environ["CB_GROUND_WHOLE"] = "1"
        try:
            ok_whole, why_whole = R.chat_check(reply, turn, ctx)
            _, bad = grounded_prose(opener_view(reply), facts, R.load()["name"])
        finally:
            os.environ.pop("CB_GROUND_WHOLE", None)
    held = []
    for tok in (bad if not ok_whole else []):
        cls, line, word = K.kind_of(tok, facts)
        held.append({"token": tok, "class": cls, "held inside": word, "the line": line[:200]})
    return {"held before": ok_sub, "why before": why_sub, "held whole": ok_whole, "why whole": why_whole, "tokens": held}


def words(new: str, old: str) -> list:
    """Every row whose shown words changed, placed as the module says."""
    env = {**((_meta(old).get("preset") or {}).get("env") or {}), **(_meta(old).get("flags") or {})}
    record = K.record_at(_meta(old).get("commit"), {})
    before = {r["id"]: r for r in G._rows(old)}
    hist, changed_turns, out = [], set(), []
    for r in G._rows(new):
        b = before.get(r["id"])
        if b is None or b.get("text") != r.get("text"):
            continue
        rn, ro = r.get("rec") or {}, b.get("rec") or {}
        wn, wo = G.L.board_said(rn)[0], G.L.board_said(ro)[0]
        talk = ro.get("kind") == "chat"
        window = hist[-WINDOW:]
        if talk:
            hist.append((r["id"], r.get("text") or "", ro.get("reply") or ""))
        if wn == wo:
            continue
        changed_turns.add(r["id"])
        row = {"id": r["id"], "text": r.get("text"), "kind before": ro.get("kind"), "kind now": rn.get("kind"),
               "said before": wo, "said now": wn, "dropped now": rn.get("talk_dropped")}
        if talk and ro.get("reply"):
            ctx = [s for _, u, rp in window for s in (u, rp) if s]
            w = old_wording(ro["reply"], r.get("text") or "", ctx, env, record)
            row.update(w)
            if w["held before"] and not w["held whole"]:
                row["class"] = "the old wording held a token only inside a longer word"
            elif any(i in changed_turns for i, _, _ in window):
                row["class"] = "an earlier reply in the window changed"
            else:
                row["class"] = "the old wording held only whole tokens"
        else:
            row["class"] = "the old wording held only whole tokens"
        out.append(row)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, action="append", required=True, metavar=("NEW", "OLD"))
    ap.add_argument("--set", action="append", default=[], help="each pair's set, in order")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    out, total = {}, collections.Counter()
    for i, (new, old) in enumerate(a.pair):
        s = a.set[i] if i < len(a.set) else None
        res = V.annotate(G.bench(new, old, s), new, s)
        res["changed words"] = words(new, old)
        res["changed words by class"] = dict(collections.Counter(w["class"] for w in res["changed words"]))
        out[f"{pathlib.Path(new).name} vs {pathlib.Path(old).name}"] = res
        total["rows"] += res["rows"]
        total["right lost"] += res["right lost"]
        total["new wrong"] += res["new wrong"]
        total["changed words"] += len(res["changed words"])
        total["held only whole tokens (the kill)"] += res["changed words by class"].get("the old wording held only whole tokens", 0)
    out = {"total": dict(total), **out}
    pathlib.Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out["total"], ensure_ascii=False))
    for k, v in out.items():
        if k != "total":
            print(k, {x: v.get(x) for x in ("rows", "the same", "moved", "words only", "right lost", "new wrong",
                                             "changed words by class")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
