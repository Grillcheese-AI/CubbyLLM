"""Order 0104's served mode: a conversation played as Cubby serves it, every draft kept (validation only).

Each user turn goes through `CubbyChat.turn` (no VM: the VM speaks the first offered, as `mediate` does) under the
cubby preset's flags (cubby-stack's `stack.py`: `CB_TALK_CHECKED=1`, `CB_TALK_CAP=1`, the record, the opener view,
the talk lines, no loop, the abilities), at temperature 0.7, four drafts, fixed seeds (the chat's draw counter starts
at ``seed``), the conversation going on with the reply spoken. Under the curve's prompt (`player_0079.FLAGS`, the
rows' shape) for a curve arm; ``--prompt today`` for talk_v3a as served now. The facts of a turn come from the host's
ask loop as in the player (`chat_step_0079.resolve`), given to the turn as its Facts lines (`turn_facts`), the facts of
earlier turns kept (`facts_kept`).

For every turn the record holds: the drafts as drawn (before the cap's cut) and after it, each draft's verdict with
its reason (the host's guards, then the sheet's checks; None = passed), whether the repair made one, the chooser's
order with its scores, the pick, and whether the safe line was said.

Not the brain: a question of fact here is answered by the talk seat from its Facts lines, where the brain would send
it to the reasoning cortex (the VM's answer). 0104's development turns hold none; a blind set's do (said in reports).

  <grilly2's python> validation/sft/served_0104.py --set dev --adapter <arm dir> --out <jsonl> [--seed 0]
      [--prompt rows|today] [--host URL] [--ask-cache <jsonl>] [--first N]

Wired: STANDALONE (validation; nothing in `cubbyllm/` changes).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "validation")]

from validation.sft import player_0079 as P  # noqa: E402

__wiring__ = "STANDALONE"

PRESET = {"CB_OPENER_VIEW": "1", "CB_TALK_LINES": "1", "CB_CUBBY_RECORD": "1", "CB_CHAT_NO_LOOP": "1",
          "CB_CHAT_ABILITIES": "1", "CB_TALK_CHECKED": "1", "CB_TALK_CAP": "1"}
SETS = {**P.SETS, "dev": "chat_0079_dev/dev_set.jsonl", "short": "chat_0106_short/short_set.jsonl"}  # 0106: held


def flags(prompt: str) -> dict:
    """The environment of a served turn: the rows' prompt (or today's) with the preset's flags over it."""
    env = {k: v for k, v in P.FLAGS.items() if not (prompt == "today" and k in P.TODAY_OFF)}
    env.update(PRESET)
    env["CB_TALK_ONE_EMOJI"] = "0"                       # not in the preset
    return env


def conversations(which: str, path: pathlib.Path) -> list[dict]:
    if which not in ("dev", "short"):
        return P.conversations(which, path)
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    return [{"id": r["id"], "lang": r["lang"], "users": [t["text"] for t in sorted(r["turns"], key=lambda t: t["n"])],
             "tags": [t.get("tags", []) for t in sorted(r["turns"], key=lambda t: t["n"])]} for r in rows]


class Watch:
    """Hooks on the served path (installed once a process; they record into the current watch): the drafts as drawn
    and after the cap, and every verdict by reply text (the guard's first, then the sheet's)."""
    current = None

    def __init__(self, chat):
        self.drawn, self.kept, self.why = [], [], {}
        Watch.current = self
        real_guard = chat._guard

        def guard(reply, user_text, hit_limit=False):
            why = real_guard(reply, user_text, hit_limit)
            Watch.current.why.setdefault(reply, ("guard: " + why) if why else None)
            return why
        chat._guard = guard
        _install()

    def reset(self):
        self.drawn, self.kept, self.why = [], [], {}


def _install():
    from cubbyllm.speech import chat_draws, sheet_checks
    if getattr(chat_draws, "_watched_0104", False):
        return
    real_draw, real_cut, real_served = chat_draws._draw, chat_draws.cut, sheet_checks.served

    def draw(*a, **k):
        out = real_draw(*a, **k)
        Watch.current.drawn.extend(raw for raw, _ in out)
        return out

    def cut(pairs):
        out = real_cut(pairs)
        Watch.current.kept.extend(raw for raw, _ in out)
        return out

    def served(reply, user_text, earlier, scales, hit_limit=False):
        why = real_served(reply, user_text, earlier, scales, hit_limit)
        if Watch.current.why.get(reply) is None:
            Watch.current.why[reply] = ("sheet: " + why) if why else None
        return why
    chat_draws._draw, chat_draws.cut, sheet_checks.served = draw, cut, served
    chat_draws._watched_0104 = True


def play(emitter, conv: dict, resolve, seed: int = 0) -> dict:
    """One conversation as served -> {id, lang, seed, turns: [{user, facts, route, drawn, drafts: [{text, why}],
    offered, scores, pick, reply, spoke_safe, repaired, cap}]}."""
    from cubbyllm.affect.perception import ModelAppraiser
    from cubbyllm.emit.base import clean_reply
    from cubbyllm.reasoning import ask_commands
    from cubbyllm.reasoning.fact_words import say_all
    from cubbyllm.speech import chat
    from cubbyllm.speech.identity import load_facts
    facts = load_facts()
    c = chat.CubbyChat(emitter, facts)
    c.appraiser = ModelAppraiser(emitter, facts)
    c.history_turns = len(conv["users"])
    c._turns = int(seed) * 100_000                       # the draws' seeds: seed*100000 + 1, + 2, ...
    w = Watch(c)
    done, kept_facts = [], []
    for text in conv["users"]:
        w.reset()
        c.nudge(text)
        last = done[-1] if done else None
        kept = (ask_commands.pending(last["reply"], last["user"],
                                     last["route"] in ask_commands.LOOKUP_ROUTES and not last["facts"]) if last else None)
        got = resolve(text, kept)
        said = say_all(got["facts"], "1")
        c.turn_facts = list(said) or None
        c.facts_kept = list(kept_facts)
        rec = c.turn(text, mediate=False)
        c.turn_facts = None
        kept_facts += [f for f in said if f not in kept_facts]
        drafts = [{"text": clean_reply(r), "why": w.why.get(clean_reply(r), "not checked")} for r in w.kept]
        texts = {d["text"] for d in drafts}
        done.append({"user": text, "facts": got["facts"], "route": got["route"], "drawn": list(w.drawn),
                     "drafts": drafts, "offered": rec["offered"],
                     "scores": [{k: s[k] for k in ("text", "score", "safe")} for s in rec["choice"].get("scored", [])],
                     "pick": rec["reply"], "reply": rec["reply"], "spoke_safe": rec["spoke_safe"],
                     "repaired": [x["text"] for x in rec["choice"].get("scored", [])
                                  if not x["safe"] and x["text"] not in texts],
                     "cap": getattr(c, "last_draws", None)})
    return {"id": conv["id"], "lang": conv["lang"], "seed": seed, "turns": done}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", choices=sorted(SETS), default="dev")
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--out", required=True, help="the pools (off the repo); a run resumes on it")
    ap.add_argument("--seed", type=int, default=0, help="0: the first pool; 1: the second pool of other seeds")
    ap.add_argument("--prompt", choices=["rows", "today"], default="rows")
    ap.add_argument("--items", default="")
    ap.add_argument("--host", default="")
    ap.add_argument("--ask-cache", default="")
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--dump-contexts", action="store_true",
                    help="order 0105 step 2.1: replay --pool without drafting, write each turn's exact prompt")
    ap.add_argument("--pool", default="", help="with --dump-contexts: the pool to replay")
    ap.add_argument("--log", default="", help="with --dump-contexts: the counts (no text)")
    a = ap.parse_args(argv)
    os.environ.update(flags(a.prompt))
    for k in (P.TODAY_OFF if a.prompt == "today" else ()):
        os.environ.pop(k, None)
    if a.dump_contexts:
        from validation.sft import dump_0105
        return dump_0105.run(a, P.seat(a.adapter))
    from cubbyllm.local_paths import data_dir
    convs = conversations(a.set, pathlib.Path(a.items or data_dir(SETS[a.set])))[: a.first or None]
    out = pathlib.Path(a.out)
    have = {json.loads(l)["id"] for l in open(out, encoding="utf-8")} if out.exists() else set()
    S = P.cached_ask(pathlib.Path(a.ask_cache) if a.ask_cache else out.with_suffix(".ask_cache.jsonl"))
    host = a.host or os.environ.get("CUBBY_HOST")
    emitter = P.seat(a.adapter)
    t0, n = time.perf_counter(), 0
    for conv in convs:
        if conv["id"] in have:
            continue
        rec = play(emitter, conv, lambda text, kept: S.resolve(text, host, kept), a.seed)
        rec.update(adapter=os.path.basename(os.path.normpath(a.adapter)), set=a.set, prompt=a.prompt, mode="served",
                   pick=os.environ.get("CB_TALK_PICK") == "1", denial=os.environ.get("CB_TALK_DENIAL") == "1",
                   core_facts=os.environ.get("CB_CORE_FACTS") == "1",
                   full_record_ctx=os.environ.get("CB_FULL_RECORD_CTX") == "1",
                   no_question_bias=os.environ.get("CB_NO_QUESTION_BIAS") == "1",
                   date=datetime.date.today().isoformat())
        with open(out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
        print(f"{conv['id']}: {len(conv['users'])} turns, {time.perf_counter() - t0:.0f}s ({n} done)", flush=True)
    print(f"{n} conversations in {time.perf_counter() - t0:.0f}s -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
