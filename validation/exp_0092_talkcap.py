"""exp_0092_talkcap -- order 0092, addendum 2's read: the talk decode's cap follows the sheet (step 10, ``CB_TALK_CAP``)
and the batch stops when there is a choice (step 11, ``CB_TALK_EARLY``).

The chat read's 10 held conversations (``exp_0092_addendum.conversations``, the same seed: 30 user turns) on one boot
(``exp_0092_addendum._boot``), through the server's board turn, each conversation in four settings, the order rotating
conversation by conversation, each started afresh with the same draw seeds:
- ``today``: ``CB_TALK_CHECKED=1`` (0079's item 5: four drafts in one batched decode, capped at 200), the chat gate's
  arm (4.65 s at the median);
- ``cap``: today with step 10; ``early``: today with steps 10 and 11;
- ``one``: one draft with step 10 (no ``CB_TALK_CHECKED``), the p90 with one row for reference.
Each talk row keeps the reply, its tokens, its time and stage times (the decode's steps), whether the larger cap was drawn, and
the reply's checks: the guards' and the sheet's (``sheet_checks.served``), 0079's length check (``too_long``, 30
words, 90 for an explanation) and whether it ends mid-sentence (``talk_cap.cut_back`` changes it).

  <grilly2's python> validation/exp_0092_talkcap.py --run
  <grilly2's python> validation/exp_0092_talkcap.py --report
  <grilly2's python> validation/exp_0092_talkcap.py --steps   (the step at 1 to 4 rows: Cowork's read after the Report)

Rows: ``validation/logs/_exp_0092_talkcap.rows.jsonl`` (the turns' text, untracked). ``--report`` ->
``validation/logs/exp_0092_talkcap_<date>.json``: numbers only.

Wired: STANDALONE (order 0092, addendum 2).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import sys
import time

__wiring__ = "STANDALONE"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]
from exp_0092_addendum import _boot, _cache, chat_summary, conversations  # noqa: E402
from exp_0092_serving import LOGS, pct, rows_file  # noqa: E402

SETTINGS = {"today": {"CB_TALK_CHECKED": "1"}, "cap": {"CB_TALK_CHECKED": "1", "CB_TALK_CAP": "1"},
            "early": {"CB_TALK_CHECKED": "1", "CB_TALK_CAP": "1", "CB_TALK_EARLY": "1"}, "one": {"CB_TALK_CAP": "1"}}
FLAGS = ("CB_TALK_CHECKED", "CB_TALK_CAP", "CB_TALK_EARLY")


def _set(setting: str) -> None:
    for k in FLAGS:
        os.environ.pop(k, None)
    os.environ.update(SETTINGS[setting])


def checks(reply: str, user: str, earlier: list[str], scales: dict | None) -> dict:
    """The reply's checks: the sheet's (its first failure, or None), 0079's length check, and an end mid-sentence."""
    from cubbyllm.speech import sheet_checks, talk_cap
    from validation.sft.chat_held_0079 import too_long, words
    r = (reply or "").strip()
    return {"words": words(r), "sheet": sheet_checks.served(r, user, earlier, scales or {}) if r else "empty",
            "too_long": too_long(r, user, 30, 90), "mid_sentence": bool(r) and talk_cap.cut_back(r) != r}


def run(a) -> None:
    from cubby_serve import post
    from cubbyllm.affect import mood
    convs = conversations(a.convs, a.seed)
    brain, boot_s, _ = _boot(a, _cache("talkcap"))
    head = {"arm": "talkcap", "boot_s": round(boot_s, 2), "convs": len(convs), "settings": list(SETTINGS),
            "date": datetime.date.today().isoformat()}
    rows_file("talkcap").write_text(json.dumps({"head": head}) + "\n", encoding="utf-8")
    print(json.dumps(head), flush=True)
    names, tk = list(SETTINGS), brain.emitter.adapters["talk"].trunk.tokenizer
    for c, turns in enumerate(convs):
        for s in names[c % 4:] + names[:c % 4]:
            _set(s)
            brain.chat.history, brain.lookup_offer, brain.chat._turns = [], None, 1000 * c   # afresh, the same seeds
            for j, text in enumerate(turns):
                brain.chat.last_draws = None
                t = time.perf_counter()
                rec = post._board_turn(None, brain, text, {})
                reply = rec.get("reply") or rec.get("answer")
                row = {"conv": c, "turn": j, "setting": s, "user": text, "reply": reply,
                       "cortex": (rec.get("route") or {}).get("cortex"), "kind": rec.get("kind"),
                       "s": round(time.perf_counter() - t, 3), "times": rec.get("times"),
                       "draws": getattr(brain.chat, "last_draws", None),
                       "tokens": len(tk.encode(reply or "").ids),
                       "checks": checks(reply, text, turns[:j], mood.scales(brain.chat.chem))}
                with rows_file("talkcap").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                print(f"{c:2d}.{j} {s:6s} {row['cortex'] or '?':9s} {row['s']:6.2f}s", flush=True)
    for k in FLAGS:
        os.environ.pop(k, None)


def steps(a) -> dict:
    """Cowork's read after addendum 2: the decode step with 1, 2, 3 and 4 rows on the same prompt, for the warm prompt
    and for a served one (the talk seat's last prompt after one conversation at the ``cap`` setting: a longer read)."""
    from cubby_serve import post, warm
    from cubbyllm.emit.talk import talk_prompt
    import exp_0092_profile as prof
    brain, boot_s, _ = _boot(a, _cache("talksteps"))
    _set("cap")
    for text in conversations(1, a.seed)[0]:
        post._board_turn(None, brain, text, {})
    talk = brain.emitter.adapters["talk"]
    trunk = talk.trunk
    prompts = {"warm": trunk.tokenizer.encode(talk_prompt(warm.TALK_PROMPT, dict(warm.TALK_CONTEXT))).ids,
               "served": trunk.tokenizer.encode(talk.last["prompt"]).ids[-talk.max_ctx:]}
    rep = {"order": "0092", "addendum": 2, "read": "steps", "date": datetime.date.today().isoformat(),
           "boot_s": round(boot_s, 2), "prompt_tokens": {k: len(v) for k, v in prompts.items()}}
    for k, ids in prompts.items():
        rep[k] = prof.batch_steps(trunk, ids, n_new=64, reps=7, sizes=(1, 2, 3, 4))
        print(k, json.dumps(rep[k]), flush=True)
    for k in FLAGS:
        os.environ.pop(k, None)
    path = LOGS / f"exp_0092_talksteps_{rep['date']}.json"
    path.write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print("->", path)
    return rep


def _passes(r: dict) -> bool:
    ch = r["checks"]
    return ch["sheet"] is None and ch["too_long"] is None and not ch["mid_sentence"]


def report(out: str | None) -> dict:
    lines = [json.loads(x) for x in rows_file("talkcap").open(encoding="utf-8")]
    head, rows = lines[0]["head"], [x for x in lines[1:] if "setting" in x]
    by = {s: [r for r in rows if r["setting"] == s] for s in SETTINGS}
    today = {(r["conv"], r["turn"]): r for r in by["today"]}
    rep = {"order": "0092", "addendum": 2, "head": head}
    for s, rs in by.items():
        talk = [r for r in rs if r["cortex"] == "talk"]
        steps = [((r["times"] or {}).get("decode:talk") or {}).get("steps") for r in talk]
        rep[s] = {**chat_summary(rs), "steps_median": pct([x for x in steps if x], 0.5),
                  "words_median": pct([r["checks"]["words"] for r in talk], 0.5),
                  "pass_all_checks": sum(_passes(r) for r in talk), "sheet_fails": sum(r["checks"]["sheet"] is not None for r in talk),
                  "too_long": sum(r["checks"]["too_long"] is not None for r in talk),
                  "mid_sentence": sum(r["checks"]["mid_sentence"] for r in talk),
                  "larger_cap": sum(bool((r.get("draws") or {}).get("larger")) for r in talk),
                  "same_reply_as_today": sum(r["reply"] == today.get((r["conv"], r["turn"]), {}).get("reply") for r in talk)}
    e, t = rep["early"], rep["today"]
    tt = [r for r in by["today"] if r["cortex"] == "talk" and r.get("tokens")]
    tpw = round(sum(r["tokens"] for r in tt) / max(1, sum(r["checks"]["words"] for r in tt)), 3)
    rep["tokens_a_word"] = {"today": tpw, "30 words in tokens": round(30 * tpw, 1), "fits_64": 30 * tpw <= 64,
                            "90 words in tokens": round(90 * tpw, 1), "fits_160": 90 * tpw <= 160}
    rep["gate"] = {"talk_median_s<=1.5": (e["talk_median_s"] or 99) <= 1.5, "talk_p90_s<=3": (e["talk_p90_s"] or 99) <= 3.0,
                   "passes_at_most_1_fewer": e["pass_all_checks"] >= t["pass_all_checks"] - 1,
                   "no_mid_sentence": e["mid_sentence"] == 0,
                   "kill": e["mid_sentence"] > 0 or e["pass_all_checks"] <= t["pass_all_checks"] - 3}
    path = pathlib.Path(out or LOGS / f"exp_0092_talkcap_{head['date']}.json")
    path.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rep["gate"]), "\n->", path)
    return rep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--web", default=None)
    ap.add_argument("--convs", type=int, default=10)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=None)
    ap.add_argument("--steps", action="store_true")
    a = ap.parse_args()
    if a.steps:
        steps(a)
    elif a.report:
        report(a.out)
    elif a.run:
        run(a)
    else:
        ap.error("--run or --report")


if __name__ == "__main__":
    main()
